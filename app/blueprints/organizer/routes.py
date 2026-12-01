"""
Organizer pages: my events, participants, ticket scanning.

TEMPORARY: these routes still read the mock data in app/mock_data.py.
They are switched to the database step by step.
"""
from datetime import date, datetime, timedelta

from flask import Blueprint, Response, abort, redirect, render_template, request, url_for

from app.mock_data import *  # noqa: F401,F403  (temporary, removed when the database is used)
from app.template_helpers import current_role

bp = Blueprint("organizer", __name__, url_prefix="/organizer")


@bp.route("/events")
def events():
    return render_template("organizer/events.html", events=organizer_events_list())


@bp.route("/events/<int:event_id>/participants")
def participants(event_id):
    event = find_event(event_id)
    people = PARTICIPANTS[event_id]
    checked = sum(p["checked_in"] for p in people)
    percent = round(checked * 100 / len(people)) if people else 0
    return render_template("organizer/participants.html", event=event, people=people,
                           checked=checked, percent=percent)


@bp.route("/scan")
def scan():
    my_events = [e for e in organizer_events_list() if e["status"] != "completed"]
    # Default: the event happening today (ongoing), otherwise the next one
    default = next((e for e in my_events if e["status"] == "ongoing"), my_events[0])
    event = find_event(request.args.get("event", default["id"], type=int))

    # Mock "database" for scan.js: every code of this event + codes of other events
    tickets = {p["code"]: {"name": p["name"], "roll_no": p["roll_no"],
                           "checked_in": p["checked_in"], "time": p["time"]}
               for p in PARTICIPANTS[event["id"]]}
    other_codes = {p["code"]: e["title"] for e in EVENTS if e["id"] != event["id"]
                   for p in PARTICIPANTS[e["id"]]}

    # Three codes to try without a camera: new, already checked in, wrong event
    people = PARTICIPANTS[event["id"]]
    new = next((p["code"] for p in people if not p["checked_in"]), None)
    done = next((p["code"] for p in people if p["checked_in"]), None)
    demo = [(label, code) for label, code in
            [("New", new), ("Already in", done), ("Wrong event", next(iter(other_codes)))]
            if code]
    return render_template("organizer/scan.html", event=event, my_events=my_events,
                           scan_data={"tickets": tickets, "other": other_codes,
                                      "total": len(people)},
                           demo_codes=demo)
