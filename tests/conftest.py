"""
Shared test setup (pytest loads this file automatically).

Tests use an in-memory SQLite database, not MySQL: it is created fresh for
every test and thrown away afterwards, so tests never touch real data.
Run all tests with:   pytest -q
"""
from datetime import datetime, timedelta

import pytest

from app import create_app
from app.extensions import db
from app.models import Category, Event, User
from config import Config

PASSWORD = "Test@1234"


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"     # in memory
    SQLALCHEMY_ENGINE_OPTIONS = {}
    WTF_CSRF_ENABLED = False                  # tests post forms without a CSRF token
    SERVER_NAME = "localhost"


@pytest.fixture
def app(tmp_path):
    TestConfig.BANNER_FOLDER = str(tmp_path / "banners")
    TestConfig.QR_FOLDER = str(tmp_path / "qr")
    TestConfig.CERTIFICATE_FOLDER = str(tmp_path / "certs")   # tests never write into the real folders
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        make_sample_data()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def make_user(name, email, role, **extra):
    user = User(name=name, email=email, role=role, **extra)
    user.set_password(PASSWORD)
    db.session.add(user)
    return user


def make_sample_data():
    """2 categories, 1 admin, 2 organizers, 1 student, 12 future events + 1 finished one."""
    tech, sports = Category(name="Technology"), Category(name="Sports")
    db.session.add_all([tech, sports])
    make_user("Pawan Pokharel", "admin@test.np", "admin")
    org1 = make_user("Prakash Gurung", "prakash@test.np", "organizer")
    org2 = make_user("Anjali Rai", "anjali@test.np", "organizer")
    make_user("Sita Sharma", "sita@test.np", "student", department="BCA", semester="6th",
              roll_no="23", interests="Technology")
    db.session.flush()

    now = datetime.now().replace(second=0, microsecond=0)
    for i in range(12):                        # 12 future events -> 2 pages of 9 on /events
        start = now + timedelta(days=10 + i)
        db.session.add(Event(
            title=f"Tech Talk {i + 1}" if i % 2 == 0 else f"Futsal Match {i + 1}",
            category=tech if i % 2 == 0 else sports, department="BCA" if i < 3 else "All",
            venue="Seminar Hall", start_at=start, end_at=start + timedelta(hours=2),
            registration_deadline=start - timedelta(days=1), capacity=50,
            organizer=org1 if i < 6 else org2,
            description="A sample event used by the automated tests."))
    past = now - timedelta(days=30)
    db.session.add(Event(title="Old Seminar", category=tech, department="All", venue="Hall",
                         start_at=past, end_at=past + timedelta(hours=2),
                         registration_deadline=past - timedelta(days=1), capacity=10,
                         organizer=org1, description="An event that already finished."))
    db.session.commit()


def login(client, email, password=PASSWORD, remember=False):
    data = {"email": email, "password": password}
    if remember:
        data["remember"] = "y"
    return client.post("/login", data=data)


def event_by_title(title):
    return db.session.scalar(db.select(Event).filter_by(title=title))


def user_by_email(email):
    return db.session.scalar(db.select(User).filter_by(email=email))


def make_student(n, department="BCA", interests=""):
    """Extra students for waitlist tests: student1@test.np, student2@test.np, ..."""
    user = make_user(f"Student {n}", f"student{n}@test.np", "student", department=department,
                     semester="2nd", roll_no=str(n), interests=interests)
    db.session.commit()
    return user
