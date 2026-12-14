"""Draw a form control with the attributes a screen reader needs.

``{{ field|control }}`` is ``{{ field }}`` plus ``aria-invalid`` when the field
has an error and ``aria-describedby`` pointing at the help and error lines that
``templates/settings/_field.html`` draws under it. Done as a filter rather than
in each form's ``__init__`` so a form does not have to know how it is laid out.
"""

from django import template

register = template.Library()


@register.filter
def control(field, css=""):
    """The field's widget, marked invalid and described by its help and error."""
    attrs = {}
    described_by = []
    if field.help_text:
        described_by.append(f"{field.auto_id}_help")
    if field.errors:
        attrs["aria-invalid"] = "true"
        described_by.append(f"{field.auto_id}_error")
    if described_by:
        attrs["aria-describedby"] = " ".join(described_by)
    if css:
        attrs["class"] = css
    return field.as_widget(attrs=attrs)
