"""The page for a refused form post (CSRF).

Django's own 403 for this is a bare technical page that says "CSRF verification
failed" and nothing a kindergarten teacher can act on. The cause is nearly always
ordinary: a page left open long enough that its token went stale, or a browser
that blocks the cookie. So the page says that and offers the way back.

It is **standalone** (it extends no shell template) and rendered without a
request context: it runs inside ``CsrfViewMiddleware``, before authentication
and the context processors have had their say, and a page that explains a
failure must not itself be able to fail on the same machinery.

The status stays 403, as Django's default view answers.
"""

from django.http import HttpResponseForbidden
from django.template.loader import render_to_string
from django.utils.http import url_has_allowed_host_and_scheme


def csrf_failure(request, reason=""):
    referer = request.META.get("HTTP_REFERER", "")
    if referer and not url_has_allowed_host_and_scheme(
        referer, allowed_hosts={request.get_host()}, require_https=request.is_secure(),
    ):
        # Back to somewhere else is not a way back to this app.
        referer = ""
    html = render_to_string("csrf_failure.html", {"referer": referer})
    return HttpResponseForbidden(html)
