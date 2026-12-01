"""
CEMS - College Event Management System
--------------------------------------
FRONTEND PHASE: every page is rendered from the MOCK DATA in this file.
There is no database and no real login yet. In the backend phase these
Python lists will be replaced by SQLAlchemy models + Flask-Login.

Run:   source venv/bin/activate && python app.py      then open   http://127.0.0.1:5000/
Preview a role:   /dashboard?role=student | organizer | admin
Design check:     /style-guide
"""
from datetime import date

from flask import Flask, abort, render_template, request

app = Flask(__name__)


# =================================================================
# 1. MOCK DATA  (replaced by the database later)
# =================================================================

# Bootstrap Icons name shown for each event category
CATEGORY_ICONS = {
    "Technology": "cpu",
    "Sports": "trophy",
    "Workshop": "tools",
    "Culture": "music-note-beamed",
    "Seminar": "mic",
    "Social": "heart-pulse",
}

# Each event is a dictionary.
#   capacity   = total seats, registered = seats already taken
#   status     = "upcoming" | "ongoing" | "completed" | "full"
EVENTS = [
    {"id": 1, "title": "Tech Fest 2026", "category": "Technology",
     "date": date(2026, 12, 12), "time": "10:00 AM", "venue": "Main Auditorium",
     "organizer": "Prakash Gurung", "capacity": 200, "registered": 154,
     "status": "upcoming",
     "description": "Project expo, coding contest and tech talks."},
    {"id": 2, "title": "Inter-College Futsal Cup", "category": "Sports",
     "date": date(2026, 12, 15), "time": "8:00 AM", "venue": "Futsal Ground",
     "organizer": "Bikash Thapa", "capacity": 64, "registered": 64,
     "status": "full",
     "description": "Knock-out futsal tournament, 8 teams."},
    {"id": 3, "title": "Python Bootcamp", "category": "Workshop",
     "date": date(2026, 12, 18), "time": "11:00 AM", "venue": "Computer Lab 2",
     "organizer": "Prakash Gurung", "capacity": 40, "registered": 28,
     "status": "upcoming",
     "description": "Hands-on Python basics to Flask in one day."},
    {"id": 4, "title": "Cultural Evening", "category": "Culture",
     "date": date(2026, 12, 20), "time": "4:00 PM", "venue": "Open Theatre",
     "organizer": "Anjali Rai", "capacity": 300, "registered": 120,
     "status": "upcoming",
     "description": "Music, dance and drama by students."},
    {"id": 5, "title": "Career Talk: Freelancing", "category": "Seminar",
     "date": date(2026, 12, 22), "time": "1:00 PM", "venue": "Seminar Hall",
     "organizer": "Bikash Thapa", "capacity": 80, "registered": 51,
     "status": "upcoming",
     "description": "Alumni share how they started freelancing."},
    {"id": 6, "title": "Blood Donation Camp", "category": "Social",
     "date": date(2027, 1, 4), "time": "9:00 AM", "venue": "College Ground",
     "organizer": "Anjali Rai", "capacity": 100, "registered": 37,
     "status": "upcoming",
     "description": "Organised with the Nepal Red Cross Society."},
    {"id": 7, "title": "UI/UX Design Workshop", "category": "Workshop",
     "date": date(2026, 12, 1), "time": "10:00 AM", "venue": "Computer Lab 1",
     "organizer": "Prakash Gurung", "capacity": 35, "registered": 30,
     "status": "ongoing",
     "description": "Figma basics: wireframes to a clickable prototype."},
    {"id": 8, "title": "Cyber Security Seminar", "category": "Seminar",
     "date": date(2026, 11, 20), "time": "2:00 PM", "venue": "Seminar Hall",
     "organizer": "Bikash Thapa", "capacity": 80, "registered": 72,
     "status": "completed",
     "description": "Staying safe online: passwords, phishing and 2FA."},
]

# One fake user per role, so every dashboard can be previewed.
# The student is the default "current user".
USERS = {
    "student": {"name": "Sita Sharma", "initials": "SS",
                "email": "sita@college.edu.np", "program": "BCA 6th Semester"},
    "organizer": {"name": "Prakash Gurung", "initials": "PG",
                  "email": "prakash@college.edu.np", "program": "Event Organizer"},
    "admin": {"name": "Ram Adhikari", "initials": "RA",
              "email": "admin@college.edu.np", "program": "Administrator"},
}
CURRENT_USER = USERS["student"]

# Sita Sharma's tickets. status = "booked" (not used yet) | "checked_in" | "attended"
TICKETS = [
    {"code": "CEMS-2026-0142", "event_id": 1, "status": "booked",
     "booked_on": date(2026, 11, 25)},
    {"code": "CEMS-2026-0157", "event_id": 3, "status": "booked",
     "booked_on": date(2026, 11, 28)},
    {"code": "CEMS-2026-0163", "event_id": 7, "status": "checked_in",
     "booked_on": date(2026, 11, 22)},
    {"code": "CEMS-2026-0098", "event_id": 8, "status": "attended",
     "booked_on": date(2026, 11, 10)},
]

ROLES = ("student", "organizer", "admin")

# Icon-only sidebar items for each role: endpoint (route function name), icon, label
NAV = {
    "student": [
        {"endpoint": "dashboard", "icon": "grid-1x2", "label": "Dashboard"},
        {"endpoint": "events", "icon": "calendar-event", "label": "Events"},
        {"endpoint": "student_tickets", "icon": "ticket-perforated", "label": "My tickets"},
        {"endpoint": "student_certificates", "icon": "award", "label": "Certificates"},
        {"endpoint": "student_profile", "icon": "person", "label": "Profile"},
    ],
    "organizer": [
        {"endpoint": "dashboard", "icon": "grid-1x2", "label": "Dashboard"},
        {"endpoint": "organizer_events", "icon": "calendar-check", "label": "My events"},
        {"endpoint": "organizer_scan", "icon": "qr-code-scan", "label": "Scan tickets"},
        {"endpoint": "student_profile", "icon": "person", "label": "Profile"},
    ],
    "admin": [
        {"endpoint": "dashboard", "icon": "grid-1x2", "label": "Dashboard"},
        {"endpoint": "admin_events", "icon": "collection", "label": "Events"},
        {"endpoint": "admin_users", "icon": "people", "label": "Users"},
        {"endpoint": "admin_attendance", "icon": "clipboard-check", "label": "Attendance"},
        {"endpoint": "admin_reports", "icon": "bar-chart-line", "label": "Reports"},
    ],
}

# The four steps shown on the home page
HOW_IT_WORKS = [
    {"icon": "calendar-plus", "label": "Register"},
    {"icon": "qr-code", "label": "Get QR ticket"},
    {"icon": "qr-code-scan", "label": "Check in"},
    {"icon": "award", "label": "Get certificate"},
]


def add_event_stats():
    """Add calculated fields to every event (icon, seats left, % filled, full?)."""
    for e in EVENTS:
        e["icon"] = CATEGORY_ICONS[e["category"]]
        e["seats_left"] = e["capacity"] - e["registered"]
        e["percent"] = round(e["registered"] * 100 / e["capacity"])
        e["is_full"] = e["status"] == "full"


add_event_stats()


def find_event(event_id):
    """Return the event with this id, or show the 404 page."""
    for e in EVENTS:
        if e["id"] == event_id:
            return e
    abort(404)


# =================================================================
# 2. TEMPLATE HELPERS
# =================================================================

@app.context_processor
def inject_globals():
    """Variables available in EVERY template.
    The role comes from the query string (?role=admin) only for previewing;
    later Flask-Login's current_user will decide it."""
    role = request.args.get("role", "student")
    if role not in ROLES:
        role = "student"
    return {"role": role, "roles": ROLES, "user": USERS[role],
            "nav_items": NAV[role]}


@app.template_filter("nice_date")
def nice_date(d):
    """date(2026, 12, 12) -> 'Sat, 12 Dec'"""
    return f"{d:%a}, {d.day} {d:%b}"


@app.template_filter("day")
def day_number(d):
    return d.day


@app.template_filter("month")
def month_short(d):
    return f"{d:%b}"


def coming_soon(title, layout="layouts/app.html"):
    """Temporary placeholder for pages that are built in later steps."""
    return render_template("partials/coming_soon.html",
                           page_title=title, layout=layout)


# =================================================================
# 3. ROUTES — public pages
# =================================================================

@app.route("/")
def home():
    # Only events that are still open or about to happen (not completed)
    upcoming = sorted((e for e in EVENTS if e["status"] != "completed"),
                      key=lambda e: e["date"])
    next_event = next(e for e in upcoming if e["status"] == "upcoming")
    stats = {
        "events": len(EVENTS),
        "registrations": sum(e["registered"] for e in EVENTS),
        "certificates": 312,  # mock number
    }
    categories = [{"name": c, "icon": i} for c, i in CATEGORY_ICONS.items()]
    return render_template("public/home.html", upcoming=upcoming[:6],
                           next_event=next_event, stats=stats,
                           categories=categories, steps=HOW_IT_WORKS)


@app.route("/events")
def events():
    return coming_soon("Events", "layouts/public.html")


@app.route("/events/<int:event_id>")
def event_detail(event_id):
    event = find_event(event_id)
    return coming_soon(event["title"], "layouts/public.html")


@app.route("/login")
def login():
    return coming_soon("Log in", "layouts/public.html")


@app.route("/register")
def register():
    return coming_soon("Register", "layouts/public.html")


# =================================================================
# 4. ROUTES — app pages (inside the app shell with sidebar)
# =================================================================

@app.route("/dashboard")
def dashboard():
    return coming_soon("Dashboard")


@app.route("/tickets")
def student_tickets():
    return coming_soon("My tickets")


@app.route("/tickets/<int:event_id>")
def student_ticket(event_id):
    return coming_soon("Ticket")


@app.route("/certificates")
def student_certificates():
    return coming_soon("Certificates")


@app.route("/profile")
def student_profile():
    return coming_soon("Profile")


@app.route("/organizer/events")
def organizer_events():
    return coming_soon("My events")


@app.route("/organizer/events/<int:event_id>/participants")
def organizer_participants(event_id):
    return coming_soon("Participants")


@app.route("/organizer/scan")
def organizer_scan():
    return coming_soon("Scan tickets")


@app.route("/admin/events")
def admin_events():
    return coming_soon("Manage events")


@app.route("/admin/events/new")
def admin_event_form():
    return coming_soon("Event form")


@app.route("/admin/users")
def admin_users():
    return coming_soon("Users")


@app.route("/admin/attendance")
def admin_attendance():
    return coming_soon("Attendance")


@app.route("/admin/reports")
def admin_reports():
    return coming_soon("Reports")


@app.route("/style-guide")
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
    ]
    icons = sorted(set(CATEGORY_ICONS.values()))
    return render_template("style_guide.html", colors=colors, icons=icons,
                           events=EVENTS, tickets=TICKETS)


# =================================================================
# 5. ERRORS
# =================================================================

@app.errorhandler(404)
def not_found(error):
    return render_template("errors/404.html"), 404


if __name__ == "__main__":
    app.run(debug=True)
