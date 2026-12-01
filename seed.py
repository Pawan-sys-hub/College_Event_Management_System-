"""
Fill the database with test data: 6 categories, 1 admin, 2 organizers,
10 students, 10 events (December 2026 / January 2027) and some registrations
(one full event with a waitlist, one finished event with attendance).

Run AFTER the tables exist (flask --app run db upgrade):

    python seed.py            # only works on an empty database
    python seed.py --reset    # deletes ALL existing data first, then seeds again

No passwords are written in this file. They come from .env:
    ADMIN_NAME, ADMIN_EMAIL, ADMIN_PASSWORD   the admin account
    SEED_DEMO_PASSWORD                         every demo organizer and student
"""
import os
import sys
from datetime import datetime, timedelta

from sqlalchemy import inspect

from app import create_app
from app.extensions import db
from app.models import Category, Certificate, Event, Registration, User
from app.services.qr import new_token

CATEGORIES = ["Technology", "Sports", "Workshop", "Culture", "Seminar", "Social"]

ORGANIZERS = [
    {"name": "Prakash Gurung", "email": "prakash@college.edu.np", "department": "BCA"},
    {"name": "Anjali Rai", "email": "anjali@college.edu.np", "department": "BIM"},
]

# name, department, semester, roll no, interests
STUDENTS = [
    ("Sita Sharma", "BCA", "6th", "23", "Technology,Workshop,Seminar"),
    ("Aarav Shrestha", "BCA", "4th", "11", "Technology,Sports"),
    ("Kriti Maharjan", "BBA", "6th", "37", "Seminar,Social"),
    ("Rohan Karki", "BIM", "2nd", "14", "Sports,Culture"),
    ("Nisha Rai", "BBS", "8th", "51", "Culture,Social"),
    ("Ujjwal KC", "BCA", "2nd", "22", "Technology,Workshop"),
    ("Binita Tamang", "BIM", "6th", "9", "Workshop,Culture"),
    ("Sagar Thapa", "BBA", "4th", "8", "Sports,Seminar"),
    ("Pooja Poudel", "BCA", "8th", "30", "Seminar,Technology"),
    ("Dipesh Bhandari", "BBS", "6th", "45", "Social,Sports"),
]

# title, category, department, venue, start, hours long, capacity, organizer index, description
EVENTS = [
    ("UI/UX Design Workshop", "Workshop", "BIM", "Computer Lab 1", datetime(2026, 12, 1, 10, 0), 6, 60, 0,
     "Figma basics: from wireframes to a clickable prototype. Bring your laptop with Figma installed."),
    ("Tech Fest 2026", "Technology", "All", "Main Auditorium", datetime(2026, 12, 12, 10, 0), 6, 200, 0,
     "Project expo, coding contest and tech talks by alumni working in Kathmandu's IT companies."),
    ("Inter-College Futsal Cup", "Sports", "All", "Futsal Ground", datetime(2026, 12, 15, 8, 0), 6, 64, 1,
     "Knock-out futsal tournament with 8 teams. Register as a player; teams are made on the day."),
    ("Python Bootcamp", "Workshop", "BCA", "Computer Lab 2", datetime(2026, 12, 18, 11, 0), 4, 8, 0,
     "Hands-on Python from the basics to a small Flask web app, in one day."),
    ("Cultural Evening", "Culture", "All", "Open Theatre", datetime(2026, 12, 20, 16, 0), 3, 300, 1,
     "Music, dance and drama by students, with traditional food stalls."),
    ("Career Talk: Freelancing", "Seminar", "BBA", "Seminar Hall", datetime(2026, 12, 22, 13, 0), 2, 80, 1,
     "Alumni share how they started freelancing: finding clients, pricing and getting paid from Nepal."),
    ("Blood Donation Camp", "Social", "All", "College Ground", datetime(2027, 1, 4, 9, 0), 6, 100, 1,
     "Organised with the Nepal Red Cross Society. Eat breakfast before you donate."),
    ("24h Hackathon", "Technology", "BCA", "Lab Block", datetime(2027, 1, 10, 9, 0), 24, 60, 0,
     "Build something useful for your community in 24 hours, in teams of three."),
    ("Maghe Sankranti Celebration", "Culture", "All", "Open Theatre", datetime(2027, 1, 14, 11, 0), 3, 250, 1,
     "Celebrate Maghe Sankranti with ghee, chaku, til ko laddu and cultural programmes."),
    ("Cyber Security Seminar", "Seminar", "All", "Seminar Hall", datetime(2027, 1, 20, 14, 0), 2, 80, 0,
     "Staying safe online: strong passwords, phishing, mobile banking scams and two-factor login."),
]


# Sample registrations: event title -> list of (student first name, minutes after 09:00 on 20 Nov
# when they registered, checked in at "HH:MM" or None). Order of registering = waitlist order.
REGISTRATIONS = {
    # finished event with attendance (for the dashboard chart and the attendance ring)
    "UI/UX Design Workshop": [("Sita", 0, "09:52"), ("Binita", 5, "09:58"), ("Aarav", 9, "10:03"),
                              ("Ujjwal", 14, "10:11"), ("Rohan", 20, None), ("Kriti", 31, "10:20"),
                              ("Pooja", 40, None)],
    "Tech Fest 2026": [("Sita", 3, None), ("Aarav", 4, None), ("Ujjwal", 7, None), ("Pooja", 12, None),
                       ("Dipesh", 15, None)],
    # 8 seats: the first 8 get a seat, the last 2 are on the waitlist (FIFO demo)
    "Python Bootcamp": [("Sita", 1, None), ("Aarav", 2, None), ("Ujjwal", 3, None), ("Binita", 4, None),
                        ("Kriti", 5, None), ("Rohan", 6, None), ("Nisha", 7, None), ("Sagar", 8, None),
                        ("Dipesh", 9, None), ("Pooja", 10, None)],
    "Inter-College Futsal Cup": [("Rohan", 2, None), ("Sagar", 3, None), ("Dipesh", 6, None)],
}


def settings():
    """Read the admin details and the demo password from the environment (.env).
    Stops with a clear message if one is missing, so nothing is hard-coded here."""
    needed = ["ADMIN_NAME", "ADMIN_EMAIL", "ADMIN_PASSWORD", "SEED_DEMO_PASSWORD"]
    missing = [k for k in needed if not os.getenv(k)]
    if missing:
        sys.exit("Add these to .env first (see .env.example): " + ", ".join(missing))
    return {"admin_name": os.environ["ADMIN_NAME"], "admin_email": os.environ["ADMIN_EMAIL"].strip().lower(),
            "admin_password": os.environ["ADMIN_PASSWORD"], "demo_password": os.environ["SEED_DEMO_PASSWORD"]}


def make_user(name, email, role, password, department=None, semester=None, roll_no=None, interests=""):
    user = User(name=name, email=email, role=role, department=department,
                semester=semester, roll_no=roll_no, interests=interests)
    user.set_password(password)
    db.session.add(user)
    return user


def delete_everything():
    """Empty the tables, children first (foreign keys)."""
    for model in (Certificate, Registration, Event, Category, User):
        db.session.query(model).delete()
    db.session.commit()


def seed():
    cfg = settings()
    categories = {name: Category(name=name) for name in CATEGORIES}
    db.session.add_all(categories.values())

    admin = make_user(cfg["admin_name"], cfg["admin_email"], "admin", cfg["admin_password"], "Administration")
    db.session.flush()
    organizers = [make_user(o["name"], o["email"], "organizer", cfg["demo_password"], o["department"])
                  for o in ORGANIZERS]
    for org in organizers:
        org.created_by = admin.id          # organizers are accounts made by the admin
    for name, dept, sem, roll, interests in STUDENTS:
        email = name.split()[0].lower() + "@college.edu.np"
        make_user(name, email, "student", cfg["demo_password"], dept, sem, roll, interests)

    db.session.flush()     # gives the organizers their ids before the events use them

    for title, cat, dept, venue, start, hours, capacity, org, description in EVENTS:
        db.session.add(Event(
            title=title, category=categories[cat], department=dept, venue=venue,
            start_at=start, end_at=start + timedelta(hours=hours),
            # registration closes the evening before the event
            registration_deadline=(start - timedelta(days=1)).replace(hour=23, minute=59),
            capacity=capacity, organizer=organizers[org], description=description))
    db.session.flush()

    # Registrations are added directly (not through register_for_event()), because some events
    # are already over and their deadline has passed. QR images are made when a ticket is opened.
    students = {u.name.split()[0]: u for u in db.session.scalars(db.select(User).filter_by(role="student"))}
    for title, rows in REGISTRATIONS.items():
        event = db.session.scalar(db.select(Event).filter_by(title=title))
        for position, (first_name, minutes, checked_in) in enumerate(rows):
            db.session.add(Registration(
                user=students[first_name], event=event, qr_token=new_token(),
                status="registered" if position < event.capacity else "waitlisted",
                created_at=datetime(2026, 11, 20, 9, 0) + timedelta(minutes=minutes),
                attended=checked_in is not None,
                checked_in_at=datetime.combine(event.start_at.date(),
                                               datetime.strptime(checked_in, "%H:%M").time())
                if checked_in else None))

    db.session.commit()


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        if not inspect(db.engine).has_table("users"):
            sys.exit("The tables don't exist yet. Run:  flask --app run db upgrade")

        if "--reset" in sys.argv:
            delete_everything()
        elif db.session.scalar(db.select(db.func.count(User.id))):
            sys.exit("The database already has data. Use  python seed.py --reset  to start again.")

        seed()
        print(f"Seeded {len(CATEGORIES)} categories, 1 admin, {len(ORGANIZERS)} organizers, "
              f"{len(STUDENTS)} students, {len(EVENTS)} events and "
              f"{sum(len(r) for r in REGISTRATIONS.values())} registrations.")
        # emails only: the passwords are in your .env, never printed
        print(f"  admin:      {settings()['admin_email']}  (password: ADMIN_PASSWORD in .env)")
        print("  organizers: prakash@college.edu.np, anjali@college.edu.np  (password: SEED_DEMO_PASSWORD)")
        print("  students:   sita@college.edu.np and 9 more  (password: SEED_DEMO_PASSWORD)")
