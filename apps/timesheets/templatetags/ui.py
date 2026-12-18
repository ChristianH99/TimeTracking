"""``{% icon "name" %}``: one interface icon from ``static/icons/ui.svg``.

A builtin (see ``TEMPLATES`` in ``config/settings.py``), so no template has to
``{% load %}`` it. The sprite is one cached request however many icons a page
draws, and every symbol is a Lucide line icon in ``currentColor``, so an icon
takes the colour of the text around it.

An icon is **decorative by default** (``aria-hidden``): it sits beside a visible
word, or inside a control whose ``aria-label`` names it. Pass ``label="…"``
only for an icon that stands alone and is not inside a labelled control; it is
then announced as an image with that name. ``docs/design.md`` says when an icon
may stand without a visible word at all.

The same markup is built in the browser by ``window.ttIcon`` in
``static/js/shell.js``, for cells a script redraws after a save. The two must
agree, which is why both are a single line.
"""

from django import template
from django.templatetags.static import static
from django.utils.html import format_html

register = template.Library()


@register.simple_tag
def icon(name, label="", cls=""):
    classes = "icon" + (f" {cls}" if cls else "")
    href = f"{static('icons/ui.svg')}#i-{name}"
    if label:
        return format_html(
            '<svg class="{}" role="img" aria-label="{}" focusable="false"><use href="{}"></use></svg>',
            classes, label, href,
        )
    return format_html(
        '<svg class="{}" aria-hidden="true" focusable="false"><use href="{}"></use></svg>',
        classes, href,
    )


@register.simple_tag
def icon_sprite():
    """The sprite's URL, for ``data-icons`` on ``<body>``, where ``ttIcon`` reads it."""
    return static("icons/ui.svg")
