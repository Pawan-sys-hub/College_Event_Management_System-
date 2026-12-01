"""
CEMS - College Event Management System
--------------------------------------
FRONTEND PHASE: every page is rendered from the MOCK DATA in this file.
There is no database and no real login yet. In the backend phase these
Python lists will be replaced by SQLAlchemy models + Flask-Login.

Run:   source venv/bin/activate && python app.py      then open   http://127.0.0.1:5000/
Preview a role:   /dashboard?role=student | organizer | admin
                  (organizer_* and admin_* pages pick their role automatically)
Design check:     /style-guide
"""
import random
from datetime import date, datetime, timedelta

from flask import (Flask, Response, abort, has_request_context, redirect,
                   render_template, request, url_for)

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

DEPARTMENTS = ["BCA", "BBA", "BIM", "BBS"]
SEMESTERS = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th"]

# Date filter on the events page: value in the URL -> label on the pill
WHEN_FILTERS = {"week": "Next 7 days", "month": "This month", "later": "Later"}

# Each event is a dictionary.
#   capacity   = total seats, registered = seats already taken
#   status     = "upcoming" | "ongoing" | "completed" | "full"
#   department = which department it is for ("All" = open to everyone)
#   checked_in = how many registered students were scanned in at the door
EVENTS = [
    {"id": 1, "title": "Tech Fest 2026", "category": "Technology",
     "date": date(2026, 12, 12), "time": "10:00 AM", "venue": "Main Auditorium",
     "organizer": "Prakash Gurung", "capacity": 200, "registered": 154, "checked_in": 0,
     "department": "BCA", "status": "upcoming",
     "description": "Project expo, coding contest and tech talks."},
    {"id": 2, "title": "Inter-College Futsal Cup", "category": "Sports",
     "date": date(2026, 12, 15), "time": "8:00 AM", "venue": "Futsal Ground",
     "organizer": "Bikash Thapa", "capacity": 64, "registered": 64, "checked_in": 0,
     "department": "All", "status": "full",
     "description": "Knock-out futsal tournament, 8 teams."},
    {"id": 3, "title": "Python Bootcamp", "category": "Workshop",
     "date": date(2026, 12, 18), "time": "11:00 AM", "venue": "Computer Lab 2",
     "organizer": "Prakash Gurung", "capacity": 40, "registered": 28, "checked_in": 0,
     "department": "BCA", "status": "upcoming",
     "description": "Hands-on Python basics to Flask in one day."},
    {"id": 4, "title": "Cultural Evening", "category": "Culture",
     "date": date(2026, 12, 20), "time": "4:00 PM", "venue": "Open Theatre",
     "organizer": "Anjali Rai", "capacity": 300, "registered": 120, "checked_in": 0,
     "department": "All", "status": "upcoming",
     "description": "Music, dance and drama by students."},
    {"id": 5, "title": "Career Talk: Freelancing", "category": "Seminar",
     "date": date(2026, 12, 22), "time": "1:00 PM", "venue": "Seminar Hall",
     "organizer": "Bikash Thapa", "capacity": 80, "registered": 51, "checked_in": 0,
     "department": "BBA", "status": "upcoming",
     "description": "Alumni share how they started freelancing."},
    {"id": 6, "title": "Blood Donation Camp", "category": "Social",
     "date": date(2027, 1, 4), "time": "9:00 AM", "venue": "College Ground",
     "organizer": "Anjali Rai", "capacity": 100, "registered": 37, "checked_in": 0,
     "department": "All", "status": "upcoming",
     "description": "Organised with the Nepal Red Cross Society."},
    {"id": 7, "title": "UI/UX Design Workshop", "category": "Workshop",
     "date": date(2026, 12, 1), "time": "10:00 AM", "venue": "Computer Lab 1",
     "organizer": "Prakash Gurung", "capacity": 60, "registered": 58, "checked_in": 41,
     "department": "All", "status": "ongoing",
     "description": "Figma basics: wireframes to a clickable prototype."},
    {"id": 8, "title": "Cyber Security Seminar", "category": "Seminar",
     "date": date(2026, 11, 20), "time": "2:00 PM", "venue": "Seminar Hall",
     "organizer": "Bikash Thapa", "capacity": 80, "registered": 72, "checked_in": 64,
     "department": "BCA", "status": "completed",
     "description": "Staying safe online: passwords, phishing and 2FA."},
    {"id": 9, "title": "Freshers' Welcome 2026", "category": "Culture",
     "date": date(2026, 11, 8), "time": "3:00 PM", "venue": "Open Theatre",
     "organizer": "Anjali Rai", "capacity": 250, "registered": 210, "checked_in": 188,
     "department": "All", "status": "completed",
     "description": "Welcome programme for new students, with music and games."},
    {"id": 10, "title": "Photography Walk", "category": "Workshop",
     "date": date(2026, 11, 14), "time": "7:00 AM", "venue": "Rani Pokhari",
     "organizer": "Prakash Gurung", "capacity": 30, "registered": 30, "checked_in": 24,
     "department": "All", "status": "completed",
     "description": "Morning photo walk around old Kathmandu with a pro photographer."},
]

# One fake user per role, so every dashboard can be previewed.
# The student is the default "current user".
USERS = {
    "student": {"name": "Sita Sharma", "initials": "SS",
                "email": "sita@college.edu.np", "program": "BCA 6th Semester",
                "department": "BCA", "semester": "6th", "roll_no": "23",
                "phone": "98XXXXXXXX", "joined": date(2023, 9, 1),
                # Used later for "For you" recommendations
                "interests": ["Technology", "Workshop", "Seminar"]},
    "organizer": {"name": "Prakash Gurung", "initials": "PG",
                  "email": "prakash@college.edu.np", "program": "Event Organizer",
                  "department": "BCA", "joined": date(2021, 4, 12), "interests": []},
    "admin": {"name": "Ram Adhikari", "initials": "RA",
              "email": "admin@college.edu.np", "program": "Administrator",
              "department": "Administration", "joined": date(2019, 1, 6), "interests": []},
}
CURRENT_USER = USERS["student"]

# Sita Sharma's tickets.
#   status = "upcoming" (event not happened yet) | "checked_in" (scanned at the door)
#            | "missed" (event is over and she never checked in)
TICKETS = [
    {"id": 1, "code": "CEMS-2026-0142", "event_id": 1, "status": "upcoming",
     "booked_on": date(2026, 11, 25), "checked_in_at": None},
    {"id": 2, "code": "CEMS-2026-0157", "event_id": 3, "status": "upcoming",
     "booked_on": date(2026, 11, 28), "checked_in_at": None},
    {"id": 3, "code": "CEMS-2026-0163", "event_id": 7, "status": "checked_in",
     "booked_on": date(2026, 11, 22), "checked_in_at": "10:04 AM"},
    {"id": 4, "code": "CEMS-2026-0098", "event_id": 8, "status": "checked_in",
     "booked_on": date(2026, 11, 10), "checked_in_at": "1:52 PM"},
    {"id": 5, "code": "CEMS-2026-0031", "event_id": 9, "status": "checked_in",
     "booked_on": date(2026, 10, 30), "checked_in_at": "2:47 PM"},
    {"id": 6, "code": "CEMS-2026-0074", "event_id": 10, "status": "missed",
     "booked_on": date(2026, 11, 2), "checked_in_at": None},
]

# Label shown for each ticket status
TICKET_STATUS = {"upcoming": "Upcoming", "checked_in": "Checked in", "missed": "Missed"}

ORGANIZERS = ["Prakash Gurung", "Bikash Thapa", "Anjali Rai"]

# Students waiting for a seat in a full event (first in the list = first to get a seat)
WAITLIST = [
    {"event_id": 2, "name": "Rohan Karki", "roll_no": "14", "joined": datetime(2026, 11, 26, 9, 12)},
    {"event_id": 2, "name": "Kriti Maharjan", "roll_no": "37", "joined": datetime(2026, 11, 26, 11, 40)},
    {"event_id": 2, "name": "Sagar Thapa", "roll_no": "8", "joined": datetime(2026, 11, 27, 16, 5)},
    {"event_id": 2, "name": "Nisha Rai", "roll_no": "51", "joined": datetime(2026, 11, 29, 8, 30)},
    {"event_id": 7, "name": "Ujjwal KC", "roll_no": "22", "joined": datetime(2026, 11, 30, 18, 2)},
]

# All accounts, for the admin "Users" page. role = student | organizer | admin
ALL_USERS = [
    {"id": 1, "name": "Sita Sharma", "email": "sita@college.edu.np", "role": "student", "department": "BCA", "joined": date(2023, 9, 1)},
    {"id": 2, "name": "Prakash Gurung", "email": "prakash@college.edu.np", "role": "organizer", "department": "BCA", "joined": date(2021, 4, 12)},
    {"id": 3, "name": "Ram Adhikari", "email": "admin@college.edu.np", "role": "admin", "department": "Administration", "joined": date(2019, 1, 6)},
    {"id": 4, "name": "Bikash Thapa", "email": "bikash@college.edu.np", "role": "organizer", "department": "BBA", "joined": date(2022, 2, 3)},
    {"id": 5, "name": "Anjali Rai", "email": "anjali@college.edu.np", "role": "organizer", "department": "BIM", "joined": date(2022, 7, 19)},
    {"id": 6, "name": "Aarav Shrestha", "email": "aarav@college.edu.np", "role": "student", "department": "BCA", "joined": date(2024, 9, 2)},
    {"id": 7, "name": "Kriti Maharjan", "email": "kriti@college.edu.np", "role": "student", "department": "BBA", "joined": date(2023, 9, 4)},
    {"id": 8, "name": "Rohan Karki", "email": "rohan@college.edu.np", "role": "student", "department": "BIM", "joined": date(2025, 1, 10)},
    {"id": 9, "name": "Nisha Rai", "email": "nisha@college.edu.np", "role": "student", "department": "BBS", "joined": date(2024, 3, 15)},
    {"id": 10, "name": "Ujjwal KC", "email": "ujjwal@college.edu.np", "role": "student", "department": "BCA", "joined": date(2025, 9, 1)},
]

# Admin dashboard: registrations per month (mock numbers)
REGISTRATION_TREND = {"labels": ["Aug", "Sep", "Oct", "Nov", "Dec"],
                      "values": [96, 188, 142, 371, 278]}

# Admin view of event status: Open / Full / Done
ADMIN_STATUS = {"upcoming": "open", "ongoing": "open", "full": "full", "completed": "done"}

# "Events attended" chart on the student dashboard (mock numbers)
ACTIVITY = {
    "week": {"labels": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
             "values": [0, 1, 0, 0, 1, 0, 0]},
    "month": {"labels": ["Week 1", "Week 2", "Week 3", "Week 4"],
              "values": [1, 0, 2, 1]},
    "semester": {"labels": ["Aug", "Sep", "Oct", "Nov", "Dec"],
                 "values": [2, 3, 1, 4, 1]},
}
REGISTERED_THIS_SEMESTER = 12   # attended 11 of 12 -> attendance ring

# Names used to make up participant lists
FIRST_NAMES = ["Aarav", "Anisha", "Bibek", "Binita", "Dipesh", "Gita", "Hari", "Kriti",
               "Manish", "Nisha", "Pooja", "Rajesh", "Rohan", "Sabina", "Sagar",
               "Sanjana", "Suman", "Sunita", "Ujjwal", "Yasmin"]
LAST_NAMES = ["Adhikari", "Bhandari", "Gurung", "Karki", "KC", "Magar", "Maharjan",
              "Poudel", "Rai", "Shrestha", "Tamang", "Thapa"]

ROLES = ("student", "organizer", "admin")

# Icon-only sidebar items for each role: endpoint (route function name), icon, label.
# "also" = other pages that keep this button highlighted (e.g. a ticket under My tickets).
NAV = {
    "student": [
        {"endpoint": "dashboard", "icon": "grid-1x2", "label": "Dashboard"},
        {"endpoint": "events", "icon": "calendar-event", "label": "Events", "also": ["event_detail"]},
        {"endpoint": "student_tickets", "icon": "ticket-perforated", "label": "My tickets", "also": ["student_ticket"]},
        {"endpoint": "student_certificates", "icon": "award", "label": "Certificates"},
        {"endpoint": "profile", "icon": "person", "label": "Profile"},
    ],
    "organizer": [
        {"endpoint": "organizer_events", "icon": "calendar-check", "label": "My events", "also": ["organizer_participants"]},
        {"endpoint": "organizer_scan", "icon": "qr-code-scan", "label": "Scan tickets"},
        {"endpoint": "profile", "icon": "person", "label": "Profile"},
    ],
    "admin": [
        {"endpoint": "admin_dashboard", "icon": "grid-1x2", "label": "Dashboard"},
        {"endpoint": "admin_events", "icon": "collection", "label": "Manage events", "also": ["admin_event_form"]},
        {"endpoint": "admin_users", "icon": "people", "label": "Users"},
        {"endpoint": "admin_reports", "icon": "bar-chart-line", "label": "Attendance & reports"},
        {"endpoint": "profile", "icon": "person", "label": "Profile"},
    ],
}

def add_event_stats():
    """Add calculated fields to every event (icon, seats left, % filled, full?)."""
    for e in EVENTS:
        e["icon"] = CATEGORY_ICONS[e["category"]]
        e["seats_left"] = e["capacity"] - e["registered"]
        e["percent"] = round(e["registered"] * 100 / e["capacity"])
        e["is_full"] = e["status"] == "full"


add_event_stats()


def make_participants(event):
    """Make up a list of registered students for one event.
    random.Random(event id) gives the same list every time the app starts."""
    rng = random.Random(event["id"])
    start = datetime.strptime(event["time"], "%I:%M %p")
    people = []

    # Sita is in the list for every event she has a ticket for
    for t in TICKETS:
        if t["event_id"] == event["id"]:
            people.append({"name": CURRENT_USER["name"], "roll_no": CURRENT_USER["roll_no"],
                           "department": CURRENT_USER["department"], "code": t["code"],
                           "checked_in": t["status"] == "checked_in",
                           "time": t["checked_in_at"]})

    n = 1
    used = {p["name"] for p in people}
    while len(people) < event["registered"]:
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        if name in used and len(used) < len(FIRST_NAMES) * len(LAST_NAMES):
            continue                      # no two people with the same name
        used.add(name)
        people.append({"name": name,
                       "roll_no": str(rng.randint(1, 60)),
                       "department": rng.choice(DEPARTMENTS) if event["department"] == "All"
                       else event["department"],
                       "code": f"CEMS-2026-{event['id']}{n:03d}",
                       "checked_in": False, "time": None})
        n += 1

    # Mark exactly event["checked_in"] people as checked in
    still_needed = event["checked_in"] - sum(p["checked_in"] for p in people)
    not_yet = [p for p in people if not p["checked_in"]]
    for p in rng.sample(not_yet, max(still_needed, 0)):
        p["checked_in"] = True
        p["time"] = f"{start + timedelta(minutes=rng.randint(-20, 40)):%I:%M %p}".lstrip("0")

    people.sort(key=lambda p: p["name"])
    return people


PARTICIPANTS = {e["id"]: make_participants(e) for e in EVENTS}


def find_ticket(ticket_id):
    for t in TICKETS:
        if t["id"] == ticket_id:
            return t
    abort(404)


def ticket_with_event(t):
    """A ticket dictionary plus its event, ready for templates."""
    return {**t, "event": find_event(t["event_id"]), "status_label": TICKET_STATUS[t["status"]]}


def recommend(user, how_many=2):
    """'For you' events: open events the user has not booked, scored by
    how well they fit the user's interests and department (mock formula)."""
    booked = {t["event_id"] for t in TICKETS}
    scored = []
    for e in EVENTS:
        if e["id"] in booked or e["status"] in ("completed", "full"):
            continue
        score = 55
        if e["category"] in user["interests"]:
            score += 30
        if e["department"] == user["department"]:
            score += 10
        elif e["department"] == "All":
            score += 5
        scored.append({**e, "match": min(score, 99)})
    scored.sort(key=lambda e: (-e["match"], e["date"]))
    return scored[:how_many]


def organizer_events_list():
    """Events run by the organizer we are previewing as (finished ones last)."""
    name = USERS["organizer"]["name"]
    return sorted((e for e in EVENTS if e["organizer"] == name),
                  key=lambda e: (e["status"] == "completed", e["date"]))


def find_event(event_id):
    """Return the event with this id, or show the 404 page."""
    for e in EVENTS:
        if e["id"] == event_id:
            return e
    abort(404)


# =================================================================
# 2. TEMPLATE HELPERS
# =================================================================

def current_role():
    """Which role we are previewing as.
    Comes from ?role=... ; if missing, organizer_/admin_ pages use their own role.
    Later Flask-Login's current_user will decide this."""
    role = request.args.get("role")
    if role in ROLES:
        return role
    endpoint = request.endpoint or ""
    for r in ("organizer", "admin"):
        if endpoint.startswith(r + "_"):
            return r
    return "student"


@app.url_defaults
def keep_role_in_links(endpoint, values):
    """While previewing as organizer/admin, every url_for() link keeps ?role=...
    so clicking around does not switch back to the student view."""
    if endpoint == "static" or "role" in values or not has_request_context():
        return
    role = current_role()
    if role != "student":
        values["role"] = role


@app.context_processor
def inject_globals():
    """Variables available in EVERY template."""
    role = current_role()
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


# =================================================================
# 3. ROUTES — public pages
# =================================================================

@app.route("/")
def home():
    # Only events that are still open or about to happen (not completed)
    upcoming = sorted((e for e in EVENTS if e["status"] != "completed"),
                      key=lambda e: e["date"])
    next_event = next(e for e in upcoming if e["status"] == "upcoming")
    return render_template("public/home.html", upcoming=upcoming[:6],
                           next_event=next_event, categories=category_list())


def category_list():
    return [{"name": c, "icon": i} for c, i in CATEGORY_ICONS.items()]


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


@app.route("/events")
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
        return url_for("events", **params)

    # Pill rows shown above the grid: (url key, label, [(value, text, icon), ...])
    filter_groups = [
        ("category", "Category", [(c, c, i) for c, i in CATEGORY_ICONS.items()]),
        ("department", "Department", [(d, d, "") for d in DEPARTMENTS]),
        ("when", "Date", [(k, v, "") for k, v in WHEN_FILTERS.items()]),
    ]
    return render_template("public/events.html", events=results, current=current,
                           filter_groups=filter_groups, filter_link=filter_link)


@app.route("/events/<int:event_id>")
def event_detail(event_id):
    event = find_event(event_id)
    return render_template("public/event_detail.html", event=event)


@app.route("/login", methods=["GET", "POST"])
def login():
    # FRONTEND PHASE: no real check yet. A valid form just opens the dashboard.
    if request.method == "POST":
        return redirect(url_for("dashboard", role="student"))
    return render_template("public/login.html",
                           registered=request.args.get("registered"))


@app.route("/register", methods=["GET", "POST"])
def register():
    # FRONTEND PHASE: nothing is saved yet. A valid form goes to the login page.
    if request.method == "POST":
        return redirect(url_for("login", registered=1))
    return render_template("public/register.html",
                           departments=DEPARTMENTS, semesters=SEMESTERS)


# =================================================================
# 4. ROUTES — app pages (inside the app shell with sidebar)
# =================================================================

@app.route("/dashboard")
def dashboard():
    # Each role has its own home page
    if current_role() == "admin":
        return redirect(url_for("admin_dashboard"))
    if current_role() == "organizer":
        return redirect(url_for("organizer_events"))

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


@app.route("/tickets")
def student_tickets():
    order = {"upcoming": 0, "checked_in": 1, "missed": 2}
    tickets = [ticket_with_event(t) for t in TICKETS]
    # Upcoming: soonest first. Past tickets: most recent first.
    tickets.sort(key=lambda t: (order[t["status"]],
                                t["event"]["date"].toordinal() * (1 if t["status"] == "upcoming" else -1)))
    counts = {s: sum(t["status"] == s for t in tickets) for s in TICKET_STATUS}
    return render_template("student/tickets.html", tickets=tickets,
                           counts=counts, status_labels=TICKET_STATUS)


@app.route("/tickets/<int:ticket_id>")
def student_ticket(ticket_id):
    return render_template("student/ticket.html", t=ticket_with_event(find_ticket(ticket_id)))


@app.route("/certificates")
def student_certificates():
    # A certificate exists for every finished event the student checked in to
    certificates = []
    for t in TICKETS:
        e = find_event(t["event_id"])
        if t["status"] == "checked_in" and e["status"] == "completed":
            certificates.append({"event": e, "code": t["code"].replace("CEMS", "CERT")})
    return render_template("student/certificates.html", certificates=certificates)


@app.route("/profile")
def profile():
    return render_template("student/profile.html", categories=category_list(),
                           tickets_count=len(TICKETS))


@app.route("/events/<int:event_id>/calendar.ics")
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


# ---------- organizer pages (preview with ?role=organizer) ----------

@app.route("/organizer/events")
def organizer_events():
    return render_template("organizer/events.html", events=organizer_events_list())


@app.route("/organizer/events/<int:event_id>/participants")
def organizer_participants(event_id):
    event = find_event(event_id)
    people = PARTICIPANTS[event_id]
    checked = sum(p["checked_in"] for p in people)
    percent = round(checked * 100 / len(people)) if people else 0
    return render_template("organizer/participants.html", event=event, people=people,
                           checked=checked, percent=percent)


@app.route("/organizer/scan")
def organizer_scan():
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


# ---------- admin pages (preview with ?role=admin) ----------

def attendance_rows():
    """One row per event that has happened (or is happening): registered, attended, %."""
    rows = []
    for e in sorted(EVENTS, key=lambda e: e["date"]):
        if e["status"] in ("completed", "ongoing"):
            rows.append({"event": e, "registered": e["registered"], "attended": e["checked_in"],
                         "percent": round(e["checked_in"] * 100 / e["registered"])})
    return rows


@app.route("/admin")
def admin_dashboard():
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


@app.route("/admin/events")
def admin_events():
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


@app.route("/admin/events/new", methods=["GET", "POST"])
@app.route("/admin/events/<int:event_id>/edit", methods=["GET", "POST"])
def admin_event_form(event_id=None):
    # FRONTEND PHASE: nothing is saved. A valid form goes back to the list.
    if request.method == "POST":
        return redirect(url_for("admin_events", saved=1))
    event = event_form_values(find_event(event_id)) if event_id else None
    return render_template("admin/event_form.html", event=event,
                           categories=list(CATEGORY_ICONS), departments=["All"] + DEPARTMENTS,
                           organizers=ORGANIZERS)


@app.route("/admin/users")
def admin_users():
    counts = {r: sum(u["role"] == r for u in ALL_USERS) for r in ROLES}
    return render_template("admin/users.html", users=ALL_USERS, counts=counts)


@app.route("/admin/reports")
def admin_reports():
    rows = attendance_rows()
    chart = {"labels": [r["event"]["title"] for r in rows],
             "values": [r["percent"] for r in rows]}
    totals = {"registered": sum(r["registered"] for r in rows),
              "attended": sum(r["attended"] for r in rows)}
    totals["percent"] = round(totals["attended"] * 100 / totals["registered"])
    return render_template("admin/reports.html", rows=rows, chart=chart, totals=totals)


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


# =================================================================
# 5. ERRORS
# =================================================================

@app.errorhandler(404)
def not_found(error):
    return render_template("errors/404.html"), 404


if __name__ == "__main__":
    app.run(debug=True)
