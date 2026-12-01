"""B4: registering, duplicates, waitlist (FIFO), cancel + promotion, time clash, deadline."""
from datetime import datetime, timedelta

import pytest

from app.extensions import db
from app.models import Event, Registration
from app.services.registration import RegistrationError, cancel_registration, register_for_event
from tests.conftest import event_by_title, login, make_student, user_by_email


@pytest.fixture
def small_event(app):
    """A future event with only 2 seats."""
    e = event_by_title("Tech Talk 1")
    e.capacity = 2
    db.session.commit()
    return e


def test_register_gets_seat_and_qr(app, small_event):
    import os
    sita = user_by_email("sita@test.np")
    reg = register_for_event(sita, small_event.id)
    assert reg.status == "registered" and len(reg.qr_token) >= 20
    assert os.path.exists(os.path.join(app.config["QR_FOLDER"], f"{reg.qr_token}.png"))


def test_duplicate_registration_is_blocked(small_event):
    sita = user_by_email("sita@test.np")
    register_for_event(sita, small_event.id)
    with pytest.raises(RegistrationError, match="already registered"):
        register_for_event(sita, small_event.id)
    assert db.session.scalar(db.select(db.func.count(Registration.id))) == 1


def test_full_event_goes_to_waitlist_in_order(small_event):
    students = [make_student(i) for i in range(1, 5)]
    regs = [register_for_event(s, small_event.id) for s in students]
    assert [r.status for r in regs] == ["registered", "registered", "waitlisted", "waitlisted"]
    assert [r.waitlist_position for r in regs] == [None, None, 1, 2]
    assert small_event.seats_left == 0 and small_event.status == "full"


def test_cancel_promotes_first_waitlisted_fifo(small_event):
    s1, s2, s3, s4 = [make_student(i) for i in range(1, 5)]
    r1 = register_for_event(s1, small_event.id)
    register_for_event(s2, small_event.id)
    now = datetime.now()
    r3 = register_for_event(s3, small_event.id, now=now)                       # waits first
    r4 = register_for_event(s4, small_event.id, now=now + timedelta(seconds=5))   # waits second

    promoted = cancel_registration(s1, r1.id)
    assert promoted.id == r3.id                       # the OLDEST waitlisted student gets the seat
    assert r1.status == "cancelled" and r3.status == "registered"
    assert r4.status == "waitlisted" and r4.waitlist_position == 1
    assert small_event.registered == 2                # never more than capacity


def test_cancel_waitlisted_does_not_promote(small_event):
    s1, s2, s3 = [make_student(i) for i in range(1, 4)]
    register_for_event(s1, small_event.id)
    register_for_event(s2, small_event.id)
    r3 = register_for_event(s3, small_event.id)
    assert cancel_registration(s3, r3.id) is None


def test_register_again_after_cancel(small_event):
    sita = user_by_email("sita@test.np")
    reg = register_for_event(sita, small_event.id)
    old_token = reg.qr_token
    cancel_registration(sita, reg.id)
    again = register_for_event(sita, small_event.id)
    assert again.id == reg.id and again.status == "registered" and again.qr_token != old_token


def test_time_clash_is_blocked(app):
    sita = user_by_email("sita@test.np")
    first = event_by_title("Tech Talk 1")
    other = event_by_title("Tech Talk 3")
    other.start_at = first.start_at + timedelta(hours=1)     # overlaps the 2-hour Tech Talk 1
    other.end_at = other.start_at + timedelta(hours=2)
    db.session.commit()
    register_for_event(sita, first.id)
    with pytest.raises(RegistrationError, match="clashes with “Tech Talk 1”"):
        register_for_event(sita, other.id)


def test_deadline_and_roles(app):
    e = event_by_title("Tech Talk 1")
    with pytest.raises(RegistrationError, match="closed"):
        register_for_event(user_by_email("sita@test.np"), e.id, now=e.registration_deadline)
    with pytest.raises(RegistrationError, match="Only logged-in students"):
        register_for_event(user_by_email("admin@test.np"), e.id)
    with pytest.raises(RegistrationError, match="closed"):
        register_for_event(user_by_email("sita@test.np"), event_by_title("Old Seminar").id)


def test_cannot_cancel_someone_elses_ticket(small_event):
    reg = register_for_event(user_by_email("sita@test.np"), small_event.id)
    with pytest.raises(RegistrationError):
        cancel_registration(make_student(1), reg.id)


# ----- the same through the web pages -----
def test_register_and_cancel_through_pages(client, small_event):
    login(client, "sita@test.np")
    r = client.post(f"/events/{small_event.id}/register")
    reg = db.session.scalar(db.select(Registration))
    assert r.headers["Location"].endswith(f"/tickets/{reg.id}")
    ticket = client.get(f"/tickets/{reg.id}").get_data(as_text=True)
    assert f"qr/{reg.qr_token}.png" in ticket and reg.code in ticket
    detail = client.get(f"/events/{small_event.id}").get_data(as_text=True)
    assert "You're registered" in detail
    client.post(f"/tickets/{reg.id}/cancel")
    assert db.session.get(Registration, reg.id).status == "cancelled"


def test_waitlist_position_on_event_page(client, small_event):
    for i in (1, 2):
        register_for_event(make_student(i), small_event.id)
    login(client, "sita@test.np")
    client.post(f"/events/{small_event.id}/register")
    html = client.get(f"/events/{small_event.id}").get_data(as_text=True)
    assert "You're number 1 on the waitlist" in html


def test_students_only_see_own_tickets(client, small_event):
    reg = register_for_event(make_student(1), small_event.id)
    login(client, "sita@test.np")
    assert client.get(f"/tickets/{reg.id}").status_code == 404


def test_dashboard_for_you_excludes_registered_and_past(client):
    """B6: 'For you' uses cosine similarity, never shows past events or events already registered."""
    sita = user_by_email("sita@test.np")                       # interests: Technology, department BCA
    first_tech = event_by_title("Tech Talk 1")                 # Technology, BCA -> best match
    login(client, "sita@test.np")
    html = client.get("/dashboard").get_data(as_text=True)
    assert "Tech Talk 1" in html and "% match" in html or "%</strong> match" in html
    assert "Old Seminar" not in html                           # finished event
    register_for_event(sita, first_tech.id)
    html = client.get("/dashboard").get_data(as_text=True)
    for_you = html[html.index('id="foryou-title"'):html.index('id="up-title"')]
    assert "Tech Talk 1" not in for_you                        # registered -> not recommended
    assert "Tech Talk 3" in for_you                            # next best Technology + BCA event
    assert "100%</strong> match" in for_you
