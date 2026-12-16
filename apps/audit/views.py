"""Reading the trail back.

Three pages and one query builder, because "show me everything" and "show me
what happened to my timesheet" are the same list with a filter on it — and two
implementations is how a manager and an employee end up being shown different
histories of one Tuesday.

**Who may see what is three answers, not one.**

* ``log`` is **staff**: the whole table, sign-ins included. This is the software
  administrator's page and the one an IDW PS 880 auditor is shown.
* ``employee_log`` is **own-or-manager**: everything that ever touched one
  person's records. A manager opening it is itself a read, recorded by the same
  door that allowed it.
* ``mine`` is the same page pointed at yourself, under its own route so the
  sidebar marks "My time" rather than "Team" — the duplication
  ``apps/timesheets/urls.py`` explains, for the same reason.

**An employee can see their own.** That is a decision and not an oversight. It
is their data (Art. 15 DSGVO), and more to the point it is the half of this
feature that is worth anything to the person being recorded: an audit trail only
the employer can read is a trail that protects only the employer. Somebody who
opens their month and finds a figure they did not type can now see who typed it.

**No filter can widen what the door allowed.** The employee pages filter on the
employee *before* the request's own parameters are read, so a ``?employee=``
smuggled onto the URL changes nothing. The alternative — one view that reads the
employee from the query string and then checks — is the shape where somebody
adds a second parameter next year and forgets it is inside the perimeter.
"""

import datetime as dt

from django.apps import apps as django_apps
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import models
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.text import capfirst
from django.utils.translation import gettext as _

from apps.accounts.permissions import staff_required
from apps.audit.models import AuditAction, AuditEntry
from apps.employees.models import Employee
from apps.employees.permissions import own_or_manager

# One page of the log. Large enough that a day's work is usually one page and
# small enough that the page renders — the trail is the one table in the app
# with no upper bound on its size.
PER_PAGE = 100


def _date(raw):
    try:
        return dt.date.fromisoformat(raw)
    except (TypeError, ValueError):
        return None


def _filtered(request, entries):
    """The query parameters every version of the page understands.

    Applied to whatever queryset it is handed, so the employee pages can narrow
    first and let these narrow further — and no parameter here can undo that.
    """
    action = request.GET.get("action") or ""
    if action in AuditAction.values:
        entries = entries.filter(action=action)

    since = _date(request.GET.get("from"))
    until = _date(request.GET.get("to"))
    if since:
        entries = entries.filter(at__date__gte=since)
    if until:
        entries = entries.filter(at__date__lte=until)

    return entries, {"action": action, "date_from": since, "date_to": until}


def _page(request, entries):
    paginator = Paginator(entries, PER_PAGE)
    page = paginator.get_page(request.GET.get("page"))
    # Evaluated once so the readable forms set below are on the very objects the
    # template walks.
    page.object_list = [_present(entry) for entry in page.object_list]
    return page


def _readable(field, text):
    """One stored value as a person reads it, by what kind of field it was.

    Values are stored as text written at the time (``value_as_text``), in English
    and in ISO dates. That stays: the record must not depend on this code. What
    changes here is only how the page shows it: yes and no in the reader's
    language, dates the way the rest of the app writes them. Only a field known
    to be a boolean or a date is touched, so a text that happens to say "yes"
    stays as it was written.
    """
    if text in ("", None) or field is None:
        return text
    # A stored choice ("manual", "roster", "approved") is shown by its label in
    # the reader's language, the way every other page shows it. The stored code
    # is unchanged; a code the field no longer offers stays as it was written.
    choices = dict(getattr(field, "flatchoices", None) or ())
    if choices and text in choices:
        return str(choices[text])
    try:
        if isinstance(field, models.BooleanField) and text in ("yes", "no"):
            return _("yes") if text == "yes" else _("no")
        if isinstance(field, models.DateTimeField):
            # Stored in UTC: with " UTC" since that was written down, and
            # without it before, from the same UTC value. Shown on the clock
            # the entry's own time is shown in, or one line reads 22:48 and
            # the next 21:48 about the same moment. The stored text is unchanged.
            raw = text[:-4] if text.endswith(" UTC") else text
            moment = dt.datetime.strptime(raw, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
            return timezone.localtime(moment).strftime("%d.%m.%Y %H:%M")
        if isinstance(field, models.DateField):
            return dt.date.fromisoformat(text).strftime("%d.%m.%Y")
    except (TypeError, ValueError):
        pass
    return text


def _present(entry):
    """Sets ``record_label`` and ``rows`` on an entry for the page.

    ``record_label`` is the model's own name ("Time record") where the model can
    still be found, instead of ``timesheets.DayRecord``; ``rows`` are the
    changes as ``(field label, old, new)`` with the values made readable. Both
    fall back to what is stored when the model or field has since been renamed.
    """
    try:
        model = django_apps.get_model(entry.subject)
    except (LookupError, ValueError):
        model = None
    entry.record_label = capfirst(str(model._meta.verbose_name)) if model else entry.subject
    rows = []
    for name, pair in sorted(entry.changes.items()):
        field = None
        if model is not None:
            try:
                field = model._meta.get_field(name)
            except Exception:  # noqa: BLE001 — a renamed field
                field = None
        rows.append((
            capfirst(entry.label_for(name)),
            _readable(field, pair[0]),
            _readable(field, pair[1]),
        ))
    entry.rows = rows
    return entry


def _querystring(request):
    """The current filters, ready to have ``page=`` appended.

    Carried onto the paging links because a pager that drops the filters shows
    page two of something else — and on this page, "something else" is somebody
    else's records, which is the one mistake it must not make.
    """
    params = request.GET.copy()
    params.pop("page", None)
    encoded = params.urlencode()
    return f"{encoded}&" if encoded else ""


@login_required
@staff_required
def log(request):
    """Everything, for whoever administers the software.

    ``select_related`` on both keys: the table draws the actor and the employee
    on every row, and without it a hundred rows is two hundred queries — which
    is the one page in this app where that is not a theoretical concern, because
    it is the page that grows forever.
    """
    entries = AuditEntry.objects.select_related("actor", "employee")

    who = request.GET.get("employee") or ""
    if who.isdigit():
        entries = entries.filter(employee_id=int(who))

    entries, applied = _filtered(request, entries)
    return render(request, "audit/log.html", {
        "page": _page(request, entries),
        "people": Employee.objects.order_by("last_name", "first_name"),
        "employee_filter": who,
        "actions": AuditAction.choices,
        "is_whole_log": True,
        "is_filtered": bool(who.isdigit() or applied["action"] or applied["date_from"] or applied["date_to"]),
        "querystring": _querystring(request),
        **applied,
    })


def _employee_log(request, employee, own):
    entries = (
        AuditEntry.objects
        .select_related("actor", "employee")
        .filter(employee=employee)
    )
    entries, applied = _filtered(request, entries)
    return render(request, "audit/log.html", {
        "page": _page(request, entries),
        "subject": employee,
        "is_own": own,
        "actions": AuditAction.choices,
        "is_whole_log": False,
        "is_filtered": bool(applied["action"] or applied["date_from"] or applied["date_to"]),
        "querystring": _querystring(request),
        **applied,
    })


@login_required
def mine(request):
    """Your own history. Its own route so the sidebar marks "My time".

    **An account with no employee gets the same page the timesheet and Time off
    give it**, not a 404. The sidebar offers "My history" to everybody, as it
    does the other two, and an administrator who clicks it has not asked for
    something that does not exist — they have no records yet, which is a state.
    """
    employee = Employee.for_user(request.user)
    if employee is None:
        return render(request, "absences/no_contract.html")
    return _employee_log(request, employee, own=True)


@login_required
def employee_log(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    if not own_or_manager(request, employee):
        raise Http404
    own = employee.user_id is not None and employee.user_id == request.user.id
    return _employee_log(request, employee, own=own)
