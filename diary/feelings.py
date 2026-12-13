import json
import unicodedata
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError

WARSAW = ZoneInfo("Europe/Warsaw")

# Append only. The family and word index form the permanent encrypted entry code.
GROUPS = {
    "surprise": [
        "Zaskoczenie",
        "Zdziwienie",
        "Oszołomienie",
        "Ciekawość",
        "Zdumienie",
        "Niedowierzanie",
        "Dezorientacja",
        "Zaintrygowanie",
        "Osłupienie",
        "Konsternacja",
        "Miłe zaskoczenie",
    ],
    "anger": [
        "Złość",
        "Irytacja",
        "Frustracja",
        "Gniew",
        "Zniecierpliwienie",
        "Oburzenie",
        "Uraza",
        "Rozdrażnienie",
        "Rozgoryczenie",
        "Zazdrość",
        "Zawiść",
        "Poczucie niesprawiedliwości",
        "Wściekłość",
        "Furia",
    ],
    "disgust": [
        "Wstręt",
        "Niechęć",
        "Odraza",
        "Obrzydzenie",
        "Niesmak",
        "Awersja",
        "Pogarda",
        "Wstręt do siebie",
        "Odraza moralna",
    ],
    "shame": [
        "Wstyd",
        "Zakłopotanie",
        "Zażenowanie",
        "Zawstydzenie",
        "Skrępowanie",
        "Upokorzenie",
        "Poczucie winy",
        "Onieśmielenie",
        "Wyrzuty sumienia",
        "Poczucie niższości",
        "Wstyd za kogoś",
        "Poczucie nieadekwatności",
    ],
    "sadness": [
        "Smutek",
        "Żal",
        "Tęsknota",
        "Przygnębienie",
        "Samotność",
        "Rozczarowanie",
        "Bezradność",
        "Przykrość",
        "Zranienie",
        "Poczucie straty",
        "Poczucie odrzucenia",
        "Pustka",
        "Melancholia",
        "Nostalgia",
        "Przytłoczenie",
        "Rozpacz",
    ],
    "fear": [
        "Lęk",
        "Niepokój",
        "Obawa",
        "Panika",
        "Napięcie",
        "Niepewność",
        "Strach",
        "Stres",
        "Zdenerwowanie",
        "Trema",
        "Zmartwienie",
        "Poczucie zagrożenia",
        "Bezsilność",
        "Przerażenie",
        "Trwoga",
    ],
    "calm": [
        "Spokój",
        "Ulga",
        "Odprężenie",
        "Zadowolenie",
        "Ukojenie",
        "Swoboda",
        "Poczucie bezpieczeństwa",
        "Ufność",
        "Błogość",
        "Wyciszenie",
        "Lekkość",
        "Akceptacja",
    ],
    "joy": [
        "Radość",
        "Zachwyt",
        "Duma",
        "Wdzięczność",
        "Entuzjazm",
        "Nadzieja",
        "Ekscytacja",
        "Rozbawienie",
        "Satysfakcja",
        "Czułość",
        "Miłość",
        "Szczęście",
        "Wzruszenie",
        "Poczucie bliskości",
        "Euforia",
    ],
}
LABELS = {
    f"{family}-{n}": word
    for family, words in GROUPS.items()
    for n, word in enumerate(words)
}
LABELS["unknown"] = "Trudno powiedzieć"
PROMPTS = {
    "situation": "Co się wydarzyło?",
    "thought": "Co przychodzi mi do głowy w tej sytuacji?",
    "for_thought": "Jakie fakty przemawiają za tą myślą?",
    "against": "Jakie fakty jej przeczą?",
    "alternative": "Jak jeszcze mogę spojrzeć na tę sytuację?",
}


def normalized(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", text.casefold().replace("ł", "l"))
        if not unicodedata.combining(c)
    )


def feelings(raw, after=False):
    items = json.loads(raw)
    if not isinstance(items, list) or len(items) > 32 or not (items or after):
        raise ValidationError("Wybierz emocję i określ jej siłę.")
    result = []
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError
        code = item["code"]
        score = item["score"]
        if type(score) is not int or not (0 if after else 1) <= score <= 10:
            raise ValidationError("Określ siłę każdej emocji.")
        label = item.get("label", "").strip() if code == "other" else LABELS[code]
        if not label or len(label) > 60 or normalized(label) in seen:
            raise ValidationError("Podaj różne nazwy emocji, każda do 60 znaków.")
        seen.add(normalized(label))
        result.append({"code": code, "label": label, "score": score})
    return result


def occurrence(day, clock, fold):
    wall = datetime.strptime(day + " " + clock, "%Y-%m-%d %H:%M")
    choices = {}
    for n in (0, 1):
        instant = wall.replace(tzinfo=WARSAW, fold=n).astimezone(UTC)
        if instant.astimezone(WARSAW).replace(tzinfo=None) == wall:
            choices[n] = instant
    if not choices:
        raise ValidationError(
            "Ta godzina nie istnieje przy zmianie czasu. Wybierz inną."
        )
    if len(set(choices.values())) > 1 and fold not in ("0", "1"):
        raise ValidationError(
            "Ta godzina występuje dwa razy. Wybierz czas letni lub zimowy."
        )
    return choices.get(int(fold or 0), choices[0])


def payload(form):
    when = occurrence(form["day"], form["clock"], form.get("fold", ""))
    values = {name: form.get(name, "").strip() for name in ("note", *PROMPTS)}
    if any(len(s) > 6000 for s in values.values()):
        raise ValidationError("W każdym polu można wpisać do 6000 znaków.")
    return {
        "when": when.isoformat(),
        "zone": WARSAW.key,
        "offset": when.astimezone(WARSAW).strftime("%z"),
        "vocabulary": 1,
        "feelings": feelings(form["feelings"]),
        "after": feelings(form.get("after", "[]"), True),
        "flag": form.get("flag") == "on",
        **values,
    }


def count_label(n):
    suffix = (
        "wpis"
        if n == 1
        else ("wpisy" if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else "wpisów")
    )
    return f"{n} {suffix}"
