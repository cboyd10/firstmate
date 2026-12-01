"""review_html: the small text helpers the guide, the index, and a connector's
facts module share, so a chip a facts module writes reads like the rest of
the page.

As a module only.
"""

import datetime
import html
import re


def esc(text):
    return html.escape(str(text), quote=True)


def plural(n, one, many=None):
    return one if n == 1 else (many or one + "s")


def display_name(name):
    """'Last, First M (Dept)' -> 'First Last', as the guide shows names."""
    name = re.sub(r"\s*\(.*?\)", "", name or "").strip()
    if "," in name:
        last, first = [s.strip() for s in name.split(",", 1)]
        return f"{first.split()[0]} {last}" if first else last
    return name


def initials(name):
    parts = re.sub(r"\(.*?\)", "", name).replace(",", " ").split()
    if "," in name and len(parts) >= 2:
        return (parts[1][0] + parts[0][0]).upper()
    return "".join(p[0] for p in parts[:2]).upper() or "?"


def _moment(value):
    if isinstance(value, (int, float)):
        return datetime.datetime.fromtimestamp(value / 1000)
    return datetime.datetime.fromisoformat(value)


def when(value):
    """A time as the guide shows it: 'Nov 22, 21:13'. Milliseconds or ISO text."""
    if not value:
        return ""
    try:
        moment = _moment(value)
    except ValueError:
        return esc(value)
    return moment.strftime("%b %-d, %-H:%M")


def when_long(value, with_time=True):
    """A time as the index shows it: 'Wed Nov 25, 9:00 AM'."""
    if not value:
        return ""
    try:
        moment = _moment(value)
    except ValueError:
        return value
    return moment.strftime("%a %b %-d, %-I:%M %p" if with_time else "%a %b %-d")


def day(value):
    return (value or "")[:10]
