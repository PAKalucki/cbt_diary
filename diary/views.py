from datetime import date, datetime
from uuid import UUID, uuid4

from django.conf import settings
from django.contrib.auth import (
    authenticate,
    get_user_model,
    login,
    logout,
    password_validation,
)
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .feelings import GROUPS, PROMPTS, count_label, normalized, payload
from .models import Entry, LoginLimit
from .vault import seal, unseal, verify


def error(request, exception=None, status=500):
    return render(request, "error.html", {"status": status}, status=status)


def csrf_failure(request, reason=""):
    return error(request, status=403)


@require_GET
def health(request):
    verify()
    return HttpResponse("ok", content_type="text/plain")


def first_run(request):
    return (
        settings.LOCAL
        and request.get_host().split(":")[0] in ("127.0.0.1", "localhost")
        and not get_user_model().objects.exists()
        and not Entry.objects.exists()
    )


@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def unlock(request):
    if request.user.is_authenticated:
        return redirect("home")
    setup = first_run(request)
    message = ""
    status = 200
    if request.method == "POST":
        password = request.POST.get("password", "")
        with transaction.atomic():
            if setup and first_run(request) and request.POST.get("setup") == "yes":
                try:
                    if password != request.POST.get("again"):
                        raise ValidationError("Hasła się różnią.")
                    password_validation.validate_password(password)
                    verify()
                    user = get_user_model().objects.create_user(
                        "owner", password=password
                    )
                    login(request, user)
                    return redirect("home")
                except ValidationError as exc:
                    message = " ".join(exc.messages)
                    status = 400
            else:
                limit, _ = LoginLimit.objects.get_or_create(pk=1)
                now = timezone.now()
                elapsed = (now - limit.last).total_seconds() if limit.last else 900
                if elapsed >= 900:
                    limit.failures = 0
                if limit.failures >= 5 and elapsed < min(
                    60, 2 ** min(6, limit.failures - 4)
                ):
                    status = 429
                    message = "Zbyt wiele prób. Odczekaj chwilę i spróbuj ponownie."
                else:
                    user = authenticate(request, username="owner", password=password)
                    if user and not request.POST.get("setup"):
                        verify()
                        login(request, user)
                        limit.delete()
                        return redirect("home")
                    limit.failures += 1
                    limit.last = now
                    limit.save()
                    status = 401
                    message = "Nie udało się odblokować dziennika."
    return render(
        request, "unlock.html", {"setup": setup, "error": message}, status=status
    )


@require_POST
def lock(request):
    logout(request)
    return redirect("unlock")


@require_POST
def alive(request):
    return HttpResponse(status=204 if request.user.is_authenticated else 401)


def read_entries(start=None, end=None, search="", flag=False):
    _, aes = verify()
    items = []
    for row in Entry.objects.iterator():
        item = unseal(row, aes)
        when = timezone.localtime(datetime.fromisoformat(item["when"]))
        if (
            (start and when.date() < start)
            or (end and when.date() > end)
            or (flag and not item["flag"])
        ):
            continue
        if search and not any(
            search in normalized(f["label"])
            or search in normalized(GROUPS.get(f["code"].split("-")[0], [""])[0])
            for f in item["feelings"]
        ):
            continue
        items.append(
            {
                "id": row.pk,
                "at": when,
                "feelings": [
                    {**feeling, "family": feeling["code"].split("-")[0]}
                    for feeling in item["feelings"]
                ],
                "flag": item["flag"],
                "has_cbt": any(item[k] for k in PROMPTS) or bool(item["after"]),
                "sort": (item["when"], item["created"]),
            }
        )
    return sorted(items, key=lambda i: i["sort"], reverse=True)


@login_required
@require_GET
def editor(request, pk=None):
    now = timezone.localtime()
    initial = {"feelings": [], "after": []}
    entry = None
    when = now
    today = []
    if pk:
        entry = get_object_or_404(Entry, pk=pk)
        initial = unseal(entry, verify()[1])
        when = timezone.localtime(datetime.fromisoformat(initial["when"]))
    else:
        today = read_entries(now.date(), now.date())
    return render(
        request,
        "editor.html",
        {
            "entry": entry,
            "form_id": pk or uuid4(),
            "initial": initial,
            "when": when,
            "groups": GROUPS,
            "prompts": [
                (name, label, initial.get(name, "")) for name, label in PROMPTS.items()
            ],
            "reflection": any(initial.get(k) for k in PROMPTS) or initial["after"],
            "today": today,
            "count": count_label(len(today)),
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def history(request, flag=False):
    filters = request.POST
    message = ""
    try:
        start = date.fromisoformat(filters["start"]) if filters.get("start") else None
        end = date.fromisoformat(filters["end"]) if filters.get("end") else None
        if start and end and start > end:
            raise ValueError
        items = read_entries(
            start, end, normalized(filters.get("search", "").strip()), flag
        )
    except ValueError:
        message = "Sprawdź zakres dat."
        items = []
    page = Paginator(items, 30).get_page(filters.get("page"))
    return render(
        request,
        "history.html",
        {
            "page": page,
            "flag": flag,
            "filters": filters,
            "count": count_label(len(items)),
            "error": message,
        },
    )


def problem(text, status=400):
    return JsonResponse({"error": text}, status=status)


CONFLICT = (
    "Wpis został zmieniony lub usunięty. Otwórz aktualną wersję przed ponowną edycją."
)


@sensitive_post_parameters()
@require_POST
def save(request):
    if not request.user.is_authenticated:
        return problem("Sesja wygasła.", 401)
    try:
        pk = UUID(request.POST["id"])
        revision = int(request.POST["revision"])
        data = payload(request.POST)
    except ValidationError as exc:
        return problem(exc.messages[0])
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return problem("Sprawdź datę, godzinę i wybrane emocje.")
    with transaction.atomic():
        number, aes = verify()
        row = Entry.objects.filter(pk=pk).first()
        current = unseal(row, aes) if row else None
        if (row and revision != row.revision) or (not row and revision):
            if (
                current
                and row.revision == revision + 1
                and all(current[k] == v for k, v in data.items())
            ):
                return JsonResponse({"saved": True})
            return problem(CONFLICT, 409)
        stamp = timezone.now().isoformat()
        data["created"] = current["created"] if current else stamp
        data["updated"] = stamp
        if not row:
            row = Entry(pk=pk)
        else:
            row.revision += 1
        seal(row, data, number, aes)
        row.save(force_insert=not current)
    return JsonResponse({"saved": True})


@require_POST
def delete(request, pk):
    if not request.user.is_authenticated:
        return problem("Sesja wygasła.", 401)
    with transaction.atomic():
        row = Entry.objects.filter(pk=pk).first()
        if (
            not row
            or str(row.revision) != request.POST.get("revision")
            or request.POST.get("confirm") != "yes"
        ):
            return problem(CONFLICT, 409)
        unseal(row, verify()[1])
        row.delete()
    return JsonResponse({"deleted": True})
