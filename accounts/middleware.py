"""Only accept traffic from the proxy, and keep pages out of caches."""
from hmac import compare_digest

from django.conf import settings
from django.http import HttpResponseForbidden
from django.utils.cache import add_never_cache_headers


class Gate:
    """Check the proxy secret before anything else runs."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        secret = settings.ORIGIN_SECRET
        sent = request.META.get("HTTP_X_ORIGIN_SECRET", "")
        if secret and not compare_digest(sent.encode(), secret.encode()):
            return HttpResponseForbidden("Use the official FoCVote address.")
        response = self.get_response(request)
        add_never_cache_headers(response)
        return response
