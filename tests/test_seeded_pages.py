"""B8: every page works with the data from seed.py, for every role."""
import re

import pytest

import seed
from app import create_app
from app.extensions import db
from app.models import Certificate, Event, Registration, User
from tests.conftest import TestConfig


ADMIN_PASSWORD = "Test-Admin#2026"      # test values only, set in the environment for seed.py
DEMO_PASSWORD = "Test-Demo#2026"


@pytest.fixture
def seeded(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_NAME", "Test Admin")
    monkeypatch.setenv("ADMIN_EMAIL", "admin@college.edu.np")
    monkeypatch.setenv("ADMIN_PASSWORD", ADMIN_PASSWORD)
    monkeypatch.setenv("SEED_DEMO_PASSWORD", DEMO_PASSWORD)
    TestConfig.BANNER_FOLDER = str(tmp_path / "banners")
    TestConfig.QR_FOLDER = str(tmp_path / "qr")
    TestConfig.CERTIFICATE_FOLDER = str(tmp_path / "certs")
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        seed.seed()
        yield app
        db.session.remove()
        db.drop_all()


def ids(model, **filters):
    return [x.id for x in db.session.scalars(db.select(model).filter_by(**filters)).all()]


def get_all(client, urls):
    for url in urls:
        r = client.get(url)
        assert r.status_code == 200, (url, r.status_code)


def test_public_pages(seeded):
    c = seeded.test_client()
    get_all(c, ["/", "/events", "/events?q=fest", "/events?category=Culture&when=later", "/login",
                "/register", "/style-guide"] + [f"/events/{i}" for i in ids(Event)]
            + [f"/events/{i}/calendar.ics" for i in ids(Event)])


def login(client, email, password):
    r = client.post("/login", data={"email": email, "password": password})
    assert r.status_code == 302, email


def test_every_student_page(seeded):
    for email in [u.email for u in db.session.scalars(db.select(User).filter_by(role="student"))]:
        c = seeded.test_client()
        login(c, email, DEMO_PASSWORD)
        user = db.session.scalar(db.select(User).filter_by(email=email))
        tickets = [f"/tickets/{r.id}" for r in user.registrations]
        get_all(c, ["/dashboard", "/tickets", "/certificates", "/profile", "/api/student/activity"] + tickets)
        for cert in db.session.scalars(db.select(Certificate).join(Registration)
                                       .where(Registration.user_id == user.id)):
            assert c.get(f"/certificates/{cert.id}/download").mimetype == "application/pdf"
        c.post("/logout")      # the test keeps one app context, so log out before the next user


def test_every_organizer_page(seeded):
    for email in ["prakash@college.edu.np", "anjali@college.edu.np"]:
        c = seeded.test_client()
        login(c, email, DEMO_PASSWORD)
        me = db.session.scalar(db.select(User).filter_by(email=email))
        mine = ids(Event, organizer_id=me.id)
        r = c.get("/organizer/scan")
        assert r.status_code in (200, 302)          # 302 only if all their events are over
        get_all(c, ["/organizer/events", "/organizer/events/new", "/profile"]
                + [f"/organizer/events/{i}/participants" for i in mine]
                + [f"/organizer/events/{i}/edit" for i in mine]
                + [f"/api/events/{i}/attendance" for i in mine])
        c.post("/logout")


def test_every_admin_page(seeded):
    c = seeded.test_client()
    login(c, "admin@college.edu.np", ADMIN_PASSWORD)
    get_all(c, ["/admin", "/admin/events", "/admin/events?status=full", "/admin/events/new", "/admin/users",
                "/admin/users?role=student", "/admin/reports", "/admin/reports.csv", "/profile",
                "/api/admin/trend", "/api/admin/attendance"]
            + [f"/admin/events/{i}/edit" for i in ids(Event)])


def test_seed_waitlist_demo(seeded):
    """Python Bootcamp: 8 seats, 10 registrations -> 8 registered, 2 waitlisted in order."""
    bootcamp = db.session.scalar(db.select(Event).filter_by(title="Python Bootcamp"))
    assert bootcamp.registered == 8 and bootcamp.waitlisted == 2 and bootcamp.status == "full"
    waiting = sorted((r for r in bootcamp.registrations if r.status == "waitlisted"),
                     key=lambda r: r.waitlist_position)
    assert [r.user.name for r in waiting] == ["Dipesh Bhandari", "Pooja Poudel"]
