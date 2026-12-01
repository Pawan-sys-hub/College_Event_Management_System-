"""
Public pages: anyone can open them (home, events list, event detail, calendar file, style guide).
"""
from datetime import datetime, timedelta

from flask import Blueprint, Response, render_template, request, url_for
from flask_login import current_user

from app.constants import DEPARTMENTS, EVENTS_PER_PAGE, WHEN_FILTERS
from app.extensions import db
from app.models import Category, Event, Registration

bp = Blueprint("public", __name__)


def visible_events():
    """Base query for public lists: not cancelled and not finished yet."""
    return (db.select(Event)
            .where(Event.is_cancelled.is_(False), Event.end_at >= datetime.now())
            .order_by(Event.start_at))


def all_categories():
    return db.session.scalars(db.select(Category).order_by(Category.name)).all()


def month_start(d, months_ahead=0):
    """First moment of the month `months_ahead` after d's month (0 = this month)."""
    month_index = d.month - 1 + months_ahead
    return datetime(d.year + month_index // 12, month_index % 12 + 1, 1)


@bp.route("/")
def home():
    upcoming = db.session.scalars(visible_events().limit(12)).all()
    # Highlight card: the next event that still has seats and has not started
    next_event = next((e for e in upcoming if e.status == "upcoming"), None)
    return render_template("public/home.html", upcoming=upcoming[:6],
                           next_event=next_event, categories=all_categories())


@bp.route("/events")
def events():
    # Filters come from the URL, e.g. /events?q=fest&category=Technology&page=2
    current = {
        "q": request.args.get("q", "").strip(),
        "category": request.args.get("category", ""),
        "department": request.args.get("department", ""),
        "when": request.args.get("when", ""),
    }
    query = visible_events().join(Event.category)

    if current["q"]:
        # SQL: title LIKE '%q%'  (autoescape: a % or _ typed by the user is searched literally)
        query = query.where(Event.title.contains(current["q"], autoescape=True))
    if current["category"]:
        query = query.where(Category.name == current["category"])
    if current["department"]:
        # An event for "All" departments shows under every department filter
        query = query.where(Event.department.in_([current["department"], "All"]))

    now = datetime.now()
    if current["when"] == "week":
        query = query.where(Event.start_at <= now + timedelta(days=7))
    elif current["when"] == "month":
        query = query.where(Event.start_at < month_start(now, 1))
    elif current["when"] == "later":
        query = query.where(Event.start_at >= month_start(now, 1))

    page = db.paginate(query, page=request.args.get("page", 1, type=int),
                       per_page=EVENTS_PER_PAGE, error_out=False)

    def filter_link(key, value):
        """URL for a filter pill: change one filter, keep the others, go back to page 1."""
        params = {k: v for k, v in current.items() if v}
        if value:
            params[key] = value
        else:
            params.pop(key, None)
        return url_for("public.events", **params)

    filter_groups = [
        ("category", "Category", [(c.name, c.name, c.icon) for c in all_categories()]),
        ("department", "Department", [(d, d, "") for d in DEPARTMENTS]),
        ("when", "Date", [(k, v, "") for k, v in WHEN_FILTERS.items()]),
    ]
    return render_template("public/events.html", events=page.items, page=page, current=current,
                           filter_groups=filter_groups, filter_link=filter_link)


@bp.route("/events/<int:event_id>")
def event_detail(event_id):
    event = db.get_or_404(Event, event_id)
    my_registration = None
    if current_user.is_authenticated:
        my_registration = db.session.scalar(
            db.select(Registration).filter_by(user_id=current_user.id, event_id=event.id))
    return render_template("public/event_detail.html", event=event, my_registration=my_registration)


@bp.route("/events/<int:event_id>/calendar.ics")
def event_calendar(event_id):
    """'Add to calendar': a small .ics file that phone/desktop calendars can open."""
    e = db.get_or_404(Event, event_id)
    ics = "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CEMS//EN",
        "BEGIN:VEVENT",
        f"UID:cems-event-{e.id}@college.edu.np",
        f"DTSTAMP:{datetime.now():%Y%m%dT%H%M%S}",
        f"DTSTART:{e.start_at:%Y%m%dT%H%M%S}",
        f"DTEND:{e.end_at:%Y%m%dT%H%M%S}",
        f"SUMMARY:{e.title}",
        f"LOCATION:{e.venue}",
        "DESCRIPTION:" + e.description.replace("\n", " "),
        "END:VEVENT", "END:VCALENDAR", "",
    ])
    return Response(ics, mimetype="text/calendar",
                    headers={"Content-Disposition": f"attachment; filename=cems-event-{e.id}.ics"})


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
    events = db.session.scalars(db.select(Event).order_by(Event.start_at).limit(4)).all()
    icons = sorted({c.icon for c in all_categories()})
    return render_template("style_guide.html", colors=colors, icons=icons, events=events, tickets=[])
