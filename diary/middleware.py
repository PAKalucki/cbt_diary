from django.conf import settings
from django.http import HttpResponseBadRequest


class Privacy:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not (settings.LOCAL or settings.TESTING):
            # Only the HTTPS reverse proxy may reach this listener. Ignore
            # forwarding headers supplied by clients.
            request.META["wsgi.url_scheme"] = "https"
        if request.content_type == "multipart/form-data":
            return HttpResponseBadRequest("Nieobsługiwany format.")
        response = self.get_response(request)
        if not request.path.startswith("/static/"):
            response["Cache-Control"] = "no-store, private"
        response["Content-Security-Policy"] = (
            "default-src 'none'; script-src 'self'; style-src 'self'; "
            "img-src 'self'; connect-src 'self'; form-action 'self'; "
            "frame-ancestors 'none'; base-uri 'none'"
        )
        response["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response
