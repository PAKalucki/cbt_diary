from django.conf import settings
from django.http import HttpResponseBadRequest


class Privacy:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not (settings.LOCAL or settings.TESTING):
            # Never trust a client-supplied forwarding header. This listener
            # is private to the HTTPS Serve proxy (loopback only on the Pi).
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
