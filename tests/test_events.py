"""Event pages on the database: list, search, filters, pagination, detail,
create / edit / delete with validation, banner uploads, organizer ownership."""
import io
from datetime import datetime, timedelta

from PIL import Image

from app.extensions import db
from app.models import Category, Event
from tests.conftest import event_by_title, login


def test_events_list_pagination(client):
    page1 = client.get("/events").get_data(as_text=True)
    assert "12 events found" in page1                     # the finished event is hidden
    assert page1.count('class="event-card"') == 9
    page2 = client.get("/events?page=2").get_data(as_text=True)
    assert page2.count('class="event-card"') == 3
    assert "Old Seminar" not in page1 + page2


def test_events_search_and_filters(client):
    assert "6 events found" in client.get("/events?q=tech").get_data(as_text=True)          # title LIKE
    assert "6 events found" in client.get("/events?category=Sports").get_data(as_text=True)
    assert "1 event found" in client.get("/events?q=Talk 11").get_data(as_text=True)
    assert "0 events found" in client.get("/events?q=%25").get_data(as_text=True)          # % is literal
    # department filter: BCA events + events for "All"
    assert "12 events found" in client.get("/events?department=BCA").get_data(as_text=True)
    assert "9 events found" in client.get("/events?department=BBA").get_data(as_text=True)


def test_event_detail_and_404(client):
    e = event_by_title("Tech Talk 1")
    html = client.get(f"/events/{e.id}").get_data(as_text=True)
    assert "Tech Talk 1" in html and "Log in to register" in html
    assert client.get("/events/9999").status_code == 404


def test_calendar_file(client):
    e = event_by_title("Tech Talk 1")
    r = client.get(f"/events/{e.id}/calendar.ics")
    assert r.mimetype == "text/calendar" and "SUMMARY:Tech Talk 1" in r.get_data(as_text=True)


def test_status_uses_event_status(app):
    e = event_by_title("Old Seminar")
    assert e.status == "completed" and e.admin_status == "done"
    e.is_cancelled = True
    assert e.status == "cancelled"
    assert event_by_title("Tech Talk 1").status == "upcoming"


# ----- create / edit / delete -----
def form_data(**changes):
    start = datetime.now() + timedelta(days=20)
    tech = db.session.scalar(db.select(Category).filter_by(name="Technology"))
    data = {"title": "New Workshop", "category": tech.id, "department": "All", "organizer": 2,
            "description": "A long enough description for the form.", "venue": "Lab 1", "capacity": 30,
            "start_at": start.strftime("%Y-%m-%dT%H:%M"),
            "end_at": (start + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M"),
            "registration_deadline": (start - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")}
    data.update(changes)
    return data


def image_file(fmt="PNG", name="banner.png", size=(40, 20)):
    buf = io.BytesIO()
    Image.new("RGB", size, "skyblue").save(buf, fmt)
    buf.seek(0)
    return (buf, name)


def test_admin_creates_event_with_banner(app, client):
    login(client, "admin@test.np")
    r = client.post("/admin/events/new", data=form_data(banner=image_file()), content_type="multipart/form-data")
    assert r.status_code == 302
    e = event_by_title("New Workshop")
    assert e and e.banner.endswith(".png") and e.banner != "banner.png"      # random safe name
    import os
    assert os.path.exists(os.path.join(app.config["BANNER_FOLDER"], e.banner))


def test_event_validation_errors(client):
    login(client, "admin@test.np")
    start = datetime.now() + timedelta(days=20)
    bad = form_data(end_at=(start - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
                    registration_deadline=(start + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"),
                    start_at=start.strftime("%Y-%m-%dT%H:%M"), capacity=0)
    html = client.post("/admin/events/new", data=bad).get_data(as_text=True)
    assert "must end after it starts" in html
    assert "must close before the event starts" in html
    assert "between 1 and 5000" in html
    assert event_by_title("New Workshop") is None


def test_banner_rules(client):
    login(client, "admin@test.np")
    fake = (io.BytesIO(b"this is not an image"), "virus.png")                 # right name, wrong content
    html = client.post("/admin/events/new", data=form_data(banner=fake),
                       content_type="multipart/form-data").get_data(as_text=True)
    assert "not a valid image" in html
    gif = image_file("GIF", "anim.gif")
    html = client.post("/admin/events/new", data=form_data(banner=gif),
                       content_type="multipart/form-data").get_data(as_text=True)
    assert "Only JPG or PNG" in html
    big = (io.BytesIO(b"\x89PNG" + b"0" * (2 * 1024 * 1024 + 10)), "big.png")
    html = client.post("/admin/events/new", data=form_data(banner=big),
                       content_type="multipart/form-data").get_data(as_text=True)
    assert "smaller than 2 MB" in html
    assert event_by_title("New Workshop") is None


def test_admin_edits_and_deletes(client):
    login(client, "admin@test.np")
    e = event_by_title("Tech Talk 1")
    assert 'value="Tech Talk 1"' in client.get(f"/admin/events/{e.id}/edit").get_data(as_text=True)
    client.post(f"/admin/events/{e.id}/edit", data=form_data(title="Tech Talk One"))
    assert event_by_title("Tech Talk One") is not None
    client.post(f"/admin/events/{e.id}/delete")
    assert db.session.get(Event, e.id) is None


def test_admin_list_search_filter_pagination(client):
    login(client, "admin@test.np")
    assert "13 events" in client.get("/admin/events").get_data(as_text=True)
    assert "Old Seminar" in client.get("/admin/events?status=done").get_data(as_text=True)
    assert "Tech Talk" not in client.get("/admin/events?status=done").get_data(as_text=True)
    assert "2 total" not in client.get("/admin/events?q=Futsal").get_data(as_text=True)
    assert 'aria-current="page">2<' in client.get("/admin/events?page=2").get_data(as_text=True)


def test_organizer_only_manages_own_events(client):
    login(client, "prakash@test.np")
    mine, theirs = event_by_title("Tech Talk 1"), event_by_title("Tech Talk 7")   # 7 belongs to Anjali
    assert client.get(f"/organizer/events/{mine.id}/edit").status_code == 200
    assert client.get(f"/organizer/events/{theirs.id}/edit").status_code == 403
    assert client.post(f"/organizer/events/{theirs.id}/delete").status_code == 403
    # creating: the organizer field is not used, the event is always theirs
    data = form_data(title="My Own Event")
    data.pop("organizer")
    client.post("/organizer/events/new", data=data)
    assert event_by_title("My Own Event").organizer.email == "prakash@test.np"
