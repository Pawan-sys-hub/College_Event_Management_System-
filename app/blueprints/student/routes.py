"""
Student pages: dashboard, tickets, certificates.

TEMPORARY: these routes still read the mock data in app/mock_data.py.
They are switched to the database step by step.
"""
from datetime import date, datetime, timedelta

from flask import Blueprint, Response, abort, redirect, render_template, request, url_for

from app.mock_data import *  # noqa: F401,F403  (temporary, removed when the database is used)
from app.template_helpers import current_role

bp = Blueprint("student", __name__)


@bp.route("/dashboard")
def dashboard():
    # Each role has its own home page
    if current_role() == "admin":
        return redirect(url_for("admin.dashboard"))
    if current_role() == "organizer":
        return redirect(url_for("organizer.events"))

    user = USERS["student"]
    tickets = [ticket_with_event(t) for t in TICKETS]
    my_upcoming = sorted((t for t in tickets if t["status"] == "upcoming"),
                         key=lambda t: t["event"]["date"])
    booked = {t["event_id"] for t in TICKETS}
    open_events = sorted((e for e in EVENTS if e["status"] in ("upcoming", "full")
                          and e["id"] not in booked), key=lambda e: e["date"])

    attended = sum(ACTIVITY["semester"]["values"])
    return render_template(
        "student/dashboard.html",
        next_ticket=my_upcoming[0] if my_upcoming else None,
        recommendations=recommend(user),
        upcoming=open_events[:5],
        attended=attended,
        attendance_percent=round(attended * 100 / REGISTERED_THIS_SEMESTER),
        registered_total=REGISTERED_THIS_SEMESTER,
        activity=ACTIVITY,
    )


@bp.route("/tickets")
def tickets():
    order = {"upcoming": 0, "checked_in": 1, "missed": 2}
    tickets = [ticket_with_event(t) for t in TICKETS]
    # Upcoming: soonest first. Past tickets: most recent first.
    tickets.sort(key=lambda t: (order[t["status"]],
                                t["event"]["date"].toordinal() * (1 if t["status"] == "upcoming" else -1)))
    counts = {s: sum(t["status"] == s for t in tickets) for s in TICKET_STATUS}
    return render_template("student/tickets.html", tickets=tickets,
                           counts=counts, status_labels=TICKET_STATUS)


@bp.route("/tickets/<int:ticket_id>")
def ticket(ticket_id):
    return render_template("student/ticket.html", t=ticket_with_event(find_ticket(ticket_id)))


@bp.route("/certificates")
def certificates():
    # A certificate exists for every finished event the student checked in to
    certificates = []
    for t in TICKETS:
        e = find_event(t["event_id"])
        if t["status"] == "checked_in" and e["status"] == "completed":
            certificates.append({"event": e, "code": t["code"].replace("CEMS", "CERT")})
    return render_template("student/certificates.html", certificates=certificates)
