"""The help page: every section of the help the signed-in person needs, in one place.

Each page's Help panel (base.html) includes one partial from
``templates/help/``; this page includes the same partials, so every sentence of
the help exists exactly once and the panel and the page cannot disagree.

**Only what the reader's role needs.** An employee is not shown how to lock a
month, staff are shown the settings, and only a superuser is shown single
sign-on. Which sections that is comes from the same three facts the sidebar is
drawn from, so the help never explains a page somebody cannot open.

Behind a login like everything else (apps/accounts/pages.py), and it reads
nobody's records: it is the same page for everybody with the same role.
"""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def help_page(request):
    return render(request, "help/index.html")
