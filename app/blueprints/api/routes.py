"""
JSON API used by JavaScript (scan.js and the live participants list).

POST /api/scan                     check a ticket in at the door          (organizer of the event, admin)
GET  /api/events/<id>/attendance   live check-in numbers + who is in      (organizer of the event, admin)
GET  /api/student/activity         "Events attended" chart data           (student)
GET  /api/admin/trend              registrations per month chart          (admin)
GET  /api/admin/attendance         attendance % per event chart           (admin)

Security:
- only organizers (for their own events) and admins
- CSRF: the POST must send the X-CSRFToken header (scan.js reads it from <meta name="csrf-token">);
  Flask-WTF's CSRFProtect checks it like a form's hidden csrf_token field
"""
import re
from datetime import datetime
from functools import wraps

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.extensions import db
from app.models import Event, Registration
from app.services.algorithms import attendance_percentage
from app.services.stats import attendance_rows, registration_trend, student_activity

bp = Blueprint("api", __name__, url_prefix="/api")

CODE_PATTERN = re.compile(r"^CEMS-(\d{1,9})$")          # short code typed by hand, e.g. CEMS-00042


def error(message, status):
    return jsonify({"result": "error", "message": message}), status


def api_role_required(*roles):
    """Like decorators.role_required, but answers with JSON (401 / 403) instead of
    redirecting to the login page, because the caller is JavaScript, not a person."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return error("Please log in.", 401)
            if current_user.role not in roles:
                return error("Not allowed.", 403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def check_staff_for(event):
    """None if the current user may manage this event's check-in, else an error response."""
    if not current_user.is_authenticated:
        return error("Please log in.", 401)
    if current_user.role == "admin":
        return None
    if current_user.role == "organizer" and event.organizer_id == current_user.id:
        return None
    return error("You can only scan tickets for your own events.", 403)


def counts(event):
    """Checked-in / registered numbers for the progress bar (fresh from the database)."""
    total = db.session.scalar(db.select(db.func.count(Registration.id))
                              .filter_by(event_id=event.id, status="registered"))
    checked = db.session.scalar(db.select(db.func.count(Registration.id))
                                .filter_by(event_id=event.id, status="registered", attended=True))
    return {"checked_in": checked, "total": total, "percent": attendance_percentage(checked, total)}


def find_registration(value):
    """The QR contains the secret token; the manual box accepts the short code CEMS-00042."""
    match = CODE_PATTERN.match(value.upper())
    if match:
        return db.session.get(Registration, int(match.group(1)))
    return db.session.scalar(db.select(Registration).filter_by(qr_token=value))


@bp.route("/scan", methods=["POST"])
@api_role_required("organizer", "admin")      # login + role first, before looking anything up
def scan():
    data = request.get_json(silent=True) or {}
    value = str(data.get("token", "")).strip()
    event = db.session.get(Event, data.get("event_id") or 0)
    if event is None:
        return error("Unknown event.", 404)
    denied = check_staff_for(event)
    if denied:
        return denied

    reg = find_registration(value) if value else None

    # 1. invalid: no such ticket, or not a confirmed seat (cancelled / still waitlisted)
    if reg is None or reg.status != "registered":
        message = "This person is on the waitlist, not registered." if reg and reg.status == "waitlisted" \
            else "This is not a valid ticket."
        return jsonify({"result": "invalid", "message": message, **counts(event)})

    # 2. wrong event: a real ticket, but for another event
    if reg.event_id != event.id:
        return jsonify({"result": "wrong_event", "name": reg.user.name,
                        "message": f"This ticket is for “{reg.event.title}”.", **counts(event)})

    # 3. lock the registration row so two scanners can't check the same ticket in twice
    reg = db.session.scalar(db.select(Registration).filter_by(id=reg.id).with_for_update())
    if reg.attended:
        db.session.rollback()                     # release the lock, nothing changed
        return jsonify({"result": "already_checked_in", "name": reg.user.name,
                        "time": reg.checked_in_time, **counts(event)})

    # 4. success
    reg.attended = True
    reg.checked_in_at = datetime.now()
    db.session.commit()
    return jsonify({"result": "success", "name": reg.user.name, "roll_no": reg.user.roll_no or "–",
                    "code": reg.code, "time": reg.checked_in_time, **counts(event)})


@bp.route("/events/<int:event_id>/attendance")
@api_role_required("organizer", "admin")
def attendance(event_id):
    """Polled every few seconds by the participants page to update the list live."""
    event = db.get_or_404(Event, event_id)
    denied = check_staff_for(event)
    if denied:
        return denied
    checked = db.session.scalars(db.select(Registration)
                                 .filter_by(event_id=event.id, status="registered", attended=True)).all()
    return jsonify({**counts(event),
                    "checked": {r.code: r.checked_in_time for r in checked}})


# ---------------------------------------------------------------------------
# Chart data (charts.js / dashboard.js fetch these and draw them with Chart.js)
# ---------------------------------------------------------------------------

@bp.route("/student/activity")
@api_role_required("student")
def student_activity_data():
    return jsonify(student_activity(current_user))


@bp.route("/admin/trend")
@api_role_required("admin")
def admin_trend():
    return jsonify(registration_trend())


@bp.route("/admin/attendance")
@api_role_required("admin")
def admin_attendance():
    rows = attendance_rows()
    return jsonify({"labels": [r["event"].title for r in rows],
                    "values": [r["percent"] for r in rows]})
