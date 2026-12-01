"""
MOCK DATA used while the frontend was built. The routes still read it.
It is replaced by real database data step by step, then this file is deleted.
"""
import random
from datetime import date, datetime, timedelta

from flask import abort

from app.constants import CATEGORY_ICONS, DEPARTMENTS, NAV, ROLES, SEMESTERS, WHEN_FILTERS  # noqa: F401


# =================================================================
# 1. MOCK DATA  (replaced by the database later)
# =================================================================



# Date filter on the events page: value in the URL -> label on the pill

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


def category_list():
    """[{'name': 'Technology', 'icon': 'cpu'}, ...] for category pills."""
    return [{"name": c, "icon": i} for c, i in CATEGORY_ICONS.items()]
