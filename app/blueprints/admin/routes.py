"""
Admin pages: dashboard, manage events, users, reports.

TEMPORARY: these routes still read the mock data in app/mock_data.py.
They are switched to the database step by step.
"""
from datetime import date, datetime, timedelta

from flask import Blueprint, Response, abort, redirect, render_template, request, url_for

from app.mock_data import *  # noqa: F401,F403  (temporary, removed when the database is used)
from app.template_helpers import current_role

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


@bp.route("/events")
def events():
    return render_template("admin/events.html",
                           events=sorted(EVENTS, key=lambda e: e["date"], reverse=True),
                           categories=list(CATEGORY_ICONS), admin_status=ADMIN_STATUS,
                           saved=request.args.get("saved"))


def event_form_values(e):
    """Turn an event into the values the edit form shows (datetime-local format)."""
    start = datetime.combine(e["date"], datetime.strptime(e["time"], "%I:%M %p").time())
    deadline = datetime.combine(e["date"] - timedelta(days=1), datetime.strptime("23:59", "%H:%M").time())
    return {**e, "start": f"{start:%Y-%m-%dT%H:%M}",
            "end": f"{start + timedelta(hours=2):%Y-%m-%dT%H:%M}",
            "deadline": f"{deadline:%Y-%m-%dT%H:%M}"}


@bp.route("/events/new", methods=["GET", "POST"])
@bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
def event_form(event_id=None):
    # FRONTEND PHASE: nothing is saved. A valid form goes back to the list.
    if request.method == "POST":
        return redirect(url_for("admin.events", saved=1))
    event = event_form_values(find_event(event_id)) if event_id else None
    return render_template("admin/event_form.html", event=event,
                           categories=list(CATEGORY_ICONS), departments=["All"] + DEPARTMENTS,
                           organizers=ORGANIZERS)


@bp.route("/users")
def users():
    counts = {r: sum(u["role"] == r for u in ALL_USERS) for r in ROLES}
    return render_template("admin/users.html", users=ALL_USERS, counts=counts)


@bp.route("/reports")
def reports():
    rows = attendance_rows()
    chart = {"labels": [r["event"]["title"] for r in rows],
             "values": [r["percent"] for r in rows]}
    totals = {"registered": sum(r["registered"] for r in rows),
              "attended": sum(r["attended"] for r in rows)}
    totals["percent"] = round(totals["attended"] * 100 / totals["registered"])
    return render_template("admin/reports.html", rows=rows, chart=chart, totals=totals)
