"""
Fill the database with test data: 6 categories, 1 admin, 2 organizers,
10 students and 10 events (December 2026 / January 2027).

Run AFTER the tables exist (flask --app run db upgrade):

    python seed.py            # only works on an empty database
    python seed.py --reset    # deletes ALL existing data first, then seeds again

The test passwords below are for development only.
"""
import sys
from datetime import datetime, timedelta

from sqlalchemy import inspect

from app import create_app
from app.extensions import db
from app.models import Category, Certificate, Event, Registration, User

# ----- test accounts (development only) -----
ADMIN_PASSWORD = "Admin@123"
ORGANIZER_PASSWORD = "Organizer@123"
STUDENT_PASSWORD = "Student@123"

CATEGORIES = ["Technology", "Sports", "Workshop", "Culture", "Seminar", "Social"]

ADMIN = {"name": "Ram Adhikari", "email": "admin@college.edu.np", "department": "Administration"}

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
    ("Python Bootcamp", "Workshop", "BCA", "Computer Lab 2", datetime(2026, 12, 18, 11, 0), 4, 40, 0,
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
    categories = {name: Category(name=name) for name in CATEGORIES}
    db.session.add_all(categories.values())

    make_user(ADMIN["name"], ADMIN["email"], "admin", ADMIN_PASSWORD, ADMIN["department"])
    organizers = [make_user(o["name"], o["email"], "organizer", ORGANIZER_PASSWORD, o["department"])
                  for o in ORGANIZERS]
    for name, dept, sem, roll, interests in STUDENTS:
        email = name.split()[0].lower() + "@college.edu.np"
        make_user(name, email, "student", STUDENT_PASSWORD, dept, sem, roll, interests)

    db.session.flush()     # gives the organizers their ids before the events use them

    for title, cat, dept, venue, start, hours, capacity, org, description in EVENTS:
        db.session.add(Event(
            title=title, category=categories[cat], department=dept, venue=venue,
            start_at=start, end_at=start + timedelta(hours=hours),
            # registration closes the evening before the event
            registration_deadline=(start - timedelta(days=1)).replace(hour=23, minute=59),
            capacity=capacity, organizer=organizers[org], description=description))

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
              f"{len(STUDENTS)} students and {len(EVENTS)} events.")
        print(f"  admin:      {ADMIN['email']} / {ADMIN_PASSWORD}")
        print(f"  organizers: prakash@college.edu.np, anjali@college.edu.np / {ORGANIZER_PASSWORD}")
        print(f"  students:   sita@college.edu.np (and 9 more) / {STUDENT_PASSWORD}")
