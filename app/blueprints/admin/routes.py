"""
Admin pages: dashboard, manage events, users, reports.

Only admins can open them (@role_required("admin")).
Manage events + event form use the database.
TEMPORARY: dashboard, users and reports still read app/mock_data.py until their step.
"""
from datetime import date, datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.constants import ADMIN_ROWS_PER_PAGE
from app.decorators import role_required
from app.extensions import db
from app.forms import EventForm
from app.mock_data import *  # noqa: F401,F403  (TEMPORARY: dashboard, users, reports until their step)
from app.models import Category, Event, Registration
from app.services.events import BannerError, delete_event, fill_form_choices, save_event

bp = Blueprint("admin", __name__, url_prefix="/admin")


def attendance_rows():
    """One row per event that has happened (or is happening): registered, attended, %."""
    rows = []
    for e in sorted(EVENTS, key=lambda e: e["date"]):
        if e["status"] in ("completed", "ongoing"):
            rows.append({"event": e, "registered": e["registered"], "attended": e["checked_in"],
                         "percent": round(e["checked_in"] * 100 / e["registered"])})
    return rows


@bp.route("")
@role_required("admin")
def dashboard():
    rows = attendance_rows()
    avg = round(sum(r["attended"] for r in rows) * 100 / sum(r["registered"] for r in rows))
    waitlist = [{**w, "event": find_event(w["event_id"])} for w in WAITLIST]
    stats = {
        "registrations": sum(e["registered"] for e in EVENTS),
        "this_month": REGISTRATION_TREND["values"][-1],
        "events": len(EVENTS),
        "open": sum(ADMIN_STATUS[e["status"]] == "open" for e in EVENTS),
        "waitlist": len(WAITLIST),
        "certificates": sum(e["checked_in"] for e in EVENTS if e["status"] == "completed"),
    }
    # The 5 nearest open/full events, then the 2 most recently finished ones
    active = sorted((e for e in EVENTS if e["status"] != "completed"), key=lambda e: e["date"])
    done = sorted((e for e in EVENTS if e["status"] == "completed"), key=lambda e: e["date"], reverse=True)
    return render_template("admin/dashboard.html", stats=stats, events=active[:5] + done[:2],
                           avg_attendance=avg, trend=REGISTRATION_TREND, waitlist=waitlist,
                           admin_status=ADMIN_STATUS)


# ---------------------------------------------------------------------------
# Manage events (database)
# ---------------------------------------------------------------------------

@bp.route("/events")
@role_required("admin")
def events():
    now = datetime.now()
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    category = request.args.get("category", "")

    # Seats taken per event, counted inside the database (used for the "Full" filter)
    taken = (db.select(db.func.count(Registration.id))
             .where(Registration.event_id == Event.id, Registration.status == "registered")
             .scalar_subquery())
    upcoming = (Event.start_at > now) & Event.is_cancelled.is_(False)
    is_full = upcoming & (taken >= Event.capacity)

    query = db.select(Event).join(Event.category).order_by(Event.start_at.desc())
    if q:
        # SQL: title LIKE '%q%' OR venue LIKE '%q%'
        query = query.where(Event.title.contains(q, autoescape=True) | Event.venue.contains(q, autoescape=True))
    if category:
        query = query.where(Category.name == category)
    if status == "open":
        query = query.where(Event.is_cancelled.is_(False), Event.end_at >= now, ~is_full)
    elif status == "full":
        query = query.where(is_full)
    elif status == "done":
        query = query.where(Event.is_cancelled.is_(False), Event.end_at < now)
    elif status == "cancelled":
        query = query.where(Event.is_cancelled.is_(True))

    page = db.paginate(query, page=request.args.get("page", 1, type=int),
                       per_page=ADMIN_ROWS_PER_PAGE, error_out=False)
    categories = db.session.scalars(db.select(Category).order_by(Category.name)).all()
    return render_template("admin/events.html", events=page.items, page=page, categories=categories,
                           current={"q": q, "status": status, "category": category})


@bp.route("/events/new", methods=["GET", "POST"])
@bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def event_form(event_id=None):
    event = db.get_or_404(Event, event_id) if event_id else None
    form = EventForm(obj=event)                 # obj fills the fields when editing
    fill_form_choices(form, organizer_can_choose=True)
    if event and request.method == "GET":
        form.category.data = event.category_id  # field names differ from the model columns
        form.organizer.data = event.organizer_id
    if event:
        form.registered = event.registered

    if form.validate_on_submit():
        try:
            save_event(form, event)
            flash("Event saved.", "success")
            return redirect(url_for("admin.events"))
        except BannerError as error:
            form.banner.errors.append(str(error))

    return render_template("admin/event_form.html", form=form, event=event,
                           form_action=request.path, back_url=url_for("admin.events"),
                           back_label="Manage events")


@bp.route("/events/<int:event_id>/delete", methods=["POST"])
@role_required("admin")
def event_delete(event_id):
    event = db.get_or_404(Event, event_id)
    title = event.title
    delete_event(event)
    flash(f"Deleted “{title}” and its registrations.", "success")
    return redirect(url_for("admin.events"))


@bp.route("/users")
@role_required("admin")
def users():
    counts = {r: sum(u["role"] == r for u in ALL_USERS) for r in ROLES}
    return render_template("admin/users.html", users=ALL_USERS, counts=counts)


@bp.route("/reports")
@role_required("admin")
def reports():
    rows = attendance_rows()
    chart = {"labels": [r["event"]["title"] for r in rows],
             "values": [r["percent"] for r in rows]}
    totals = {"registered": sum(r["registered"] for r in rows),
              "attended": sum(r["attended"] for r in rows)}
    totals["percent"] = round(totals["attended"] * 100 / totals["registered"])
    return render_template("admin/reports.html", rows=rows, chart=chart, totals=totals)
