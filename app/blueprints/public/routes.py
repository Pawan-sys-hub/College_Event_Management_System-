"""
Public pages: anyone can open them (home, events, event detail, calendar file, style guide).

TEMPORARY: these routes still read the mock data in app/mock_data.py.
They are switched to the database step by step.
"""
from datetime import date, datetime, timedelta

from flask import Blueprint, Response, abort, redirect, render_template, request, url_for

from app.mock_data import *  # noqa: F401,F403  (temporary, removed when the database is used)
from app.template_helpers import current_role

bp = Blueprint("public", __name__)


@bp.route("/")
def home():
    # Only events that are still open or about to happen (not completed)
    upcoming = sorted((e for e in EVENTS if e["status"] != "completed"),
                      key=lambda e: e["date"])
    next_event = next(e for e in upcoming if e["status"] == "upcoming")
    return render_template("public/home.html", upcoming=upcoming[:6],
                           next_event=next_event, categories=category_list())


def matches_when(event_date, when):
    """True if the event date fits the date filter (week / month / later)."""
    today = date.today()
    if when == "week":
        return today <= event_date <= today + timedelta(days=7)
    if when == "month":
        return (event_date.year, event_date.month) == (today.year, today.month)
    if when == "later":
        return (event_date.year, event_date.month) > (today.year, today.month)
    return True


@bp.route("/events")
def events():
    # Read the filters from the URL, e.g. /events?q=fest&category=Technology
    current = {
        "q": request.args.get("q", "").strip(),
        "category": request.args.get("category", ""),
        "department": request.args.get("department", ""),
        "when": request.args.get("when", ""),
    }

    results = []
    for e in sorted(EVENTS, key=lambda e: e["date"]):
        if e["status"] == "completed":
            continue
        if current["q"] and current["q"].lower() not in (e["title"] + " " + e["venue"]).lower():
            continue
        if current["category"] and e["category"] != current["category"]:
            continue
        # An event for "All" departments shows under every department filter
        if current["department"] and e["department"] not in (current["department"], "All"):
            continue
        if not matches_when(e["date"], current["when"]):
            continue
        results.append(e)

    def filter_link(key, value):
        """URL for a filter pill: change one filter, keep the others."""
        params = {k: v for k, v in current.items() if v}
        if value:
            params[key] = value
        else:
            params.pop(key, None)
        return url_for("public.events", **params)

    # Pill rows shown above the grid: (url key, label, [(value, text, icon), ...])
    filter_groups = [
        ("category", "Category", [(c, c, i) for c, i in CATEGORY_ICONS.items()]),
        ("department", "Department", [(d, d, "") for d in DEPARTMENTS]),
        ("when", "Date", [(k, v, "") for k, v in WHEN_FILTERS.items()]),
    ]
    return render_template("public/events.html", events=results, current=current,
                           filter_groups=filter_groups, filter_link=filter_link)


@bp.route("/events/<int:event_id>")
def event_detail(event_id):
    event = find_event(event_id)
    return render_template("public/event_detail.html", event=event)


@bp.route("/events/<int:event_id>/calendar.ics")
def event_calendar(event_id):
    """'Add to calendar': a small .ics file that phone/desktop calendars can open."""
    e = find_event(event_id)
    start = datetime.combine(e["date"], datetime.strptime(e["time"], "%I:%M %p").time())
    end = start + timedelta(hours=2)
    ics = "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CEMS//EN",
        "BEGIN:VEVENT",
        f"UID:cems-event-{e['id']}@college.edu.np",
        f"DTSTAMP:{datetime.now():%Y%m%dT%H%M%S}",
        f"DTSTART:{start:%Y%m%dT%H%M%S}",
        f"DTEND:{end:%Y%m%dT%H%M%S}",
        f"SUMMARY:{e['title']}",
        f"LOCATION:{e['venue']}",
        f"DESCRIPTION:{e['description']}",
        "END:VEVENT", "END:VCALENDAR", "",
    ])
    return Response(ics, mimetype="text/calendar",
                    headers={"Content-Disposition": f"attachment; filename=cems-event-{e['id']}.ics"})


@bp.route("/style-guide")
def style_guide():
    """Shows every design-system piece on one page, for checking the look."""
    colors = [
        ("--sky", "#1A8FD6", "Icon tiles, active sidebar, rings, logo"),
        ("--sky-light", "#CDEBFC", "Highlight cards, dropdown menus"),
        ("--ice", "#E3F3FD", "Outer page background"),
        ("--mist", "#F2F9FE", "App container, soft cards"),
        ("--white", "#FFFFFF", "Main panels"),
        ("--orange", "#FF8A1F", "Action buttons, selected pills"),
        ("--ink", "#0F2A3D", "Main text"),
        ("--muted", "#5A6B7A", "Secondary text on white"),
        ("--muted-card", "#3F5E74", "Secondary text on sky-light"),
        ("--border", "#D9ECF8", "Input / button borders"),
        ("--divider", "#EAF5FC", "List row dividers"),
        ("--peek", "#B9DFF7", "Shape behind stacked cards"),
        ("--track", "#D6EEFC", "Empty part of rings"),
        ("--sky-dark", "#0E6FAB", "Sky behind small white text"),
        ("--mist-hover", "#EAF5FD", "Hover on soft cards"),
        ("--orange-soft", "#FFEBD6", "Ongoing / warning background"),
        ("--success", "#1E8A4F", "Checked in (with icon/label)"),
        ("--success-soft", "#DDF4E6", "Checked-in background"),
        ("--danger", "#C62828", "Delete, wrong ticket (with icon/label)"),
        ("--danger-soft", "#FDECEC", "Missed / delete background"),
        ("--danger-text", "#B71C1C", "Error messages"),
    ]
    icons = sorted(set(CATEGORY_ICONS.values()))
    return render_template("style_guide.html", colors=colors, icons=icons,
                           events=EVENTS, tickets=TICKETS)
