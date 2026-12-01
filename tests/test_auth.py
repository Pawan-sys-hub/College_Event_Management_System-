"""Register, login, logout, remember me, and role protection on every route."""
import re

import pytest

from app.extensions import db
from app.models import User
from tests.conftest import login


def test_register_creates_student_with_hashed_password(client):
    r = client.post("/register", data={"name": "Bibek Gurung", "email": "Bibek@Test.np", "department": "BCA",
                                       "semester": "2nd", "roll_no": "7", "password": "secret123"})
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    user = db.session.scalar(db.select(User).filter_by(email="bibek@test.np"))   # saved in lower case
    assert user.role == "student"
    assert user.password_hash != "secret123" and user.check_password("secret123")


def test_register_rejects_duplicate_email_and_bad_input(client):
    r = client.post("/register", data={"name": "X", "email": "sita@test.np", "department": "",
                                       "semester": "6th", "roll_no": "abc", "password": "short"})
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    for message in ["already exists", "at least 3", "choose the department", "must be a number", "at least 8"]:
        assert message in html


def test_register_cannot_choose_role(client):
    client.post("/register", data={"name": "Hacker Person", "email": "h@test.np", "department": "BCA",
                                   "semester": "2nd", "roll_no": "1", "password": "secret123", "role": "admin"})
    assert db.session.scalar(db.select(User).filter_by(email="h@test.np")).role == "student"


def test_login_wrong_password(client):
    r = login(client, "sita@test.np", "wrong-password")
    assert r.status_code == 200 and "Wrong email or password" in r.get_data(as_text=True)


@pytest.mark.parametrize("email, home", [("sita@test.np", "/dashboard"), ("prakash@test.np", "/organizer/events"),
                                         ("admin@test.np", "/admin")])
def test_login_sends_each_role_home(client, email, home):
    r = login(client, email)
    assert r.status_code == 302 and r.headers["Location"].endswith(home)


def test_login_goes_back_to_next_page_but_not_other_sites(client):
    r = client.post("/login?next=/tickets", data={"email": "sita@test.np", "password": "Test@1234"})
    assert r.headers["Location"].endswith("/tickets")
    client.post("/logout")
    r = client.post("/login?next=https://evil.example.com", data={"email": "sita@test.np", "password": "Test@1234"})
    assert "evil" not in r.headers["Location"]


def test_remember_me_sets_cookie(client):
    r = login(client, "sita@test.np", remember=True)
    assert "remember_token" in r.headers.get("Set-Cookie", "") or \
        any("remember_token" in h for h in r.headers.getlist("Set-Cookie"))


def test_logout_needs_post_and_logs_out(client):
    login(client, "sita@test.np")
    assert client.get("/logout").status_code == 405          # GET is not allowed
    client.post("/logout")
    assert client.get("/tickets").status_code == 302         # back to login


# ----- role protection: every protected route, every role -----
def fill_ids(rule):
    """/tickets/<int:ticket_id> -> /tickets/1"""
    return re.sub(r"<int:\w+>", "1", rule)


def protected_routes(app):
    """All GET routes of the student / organizer / admin blueprints, with ids filled in."""
    urls = []
    for rule in app.url_map.iter_rules():
        if rule.endpoint.split(".")[0] in ("student", "organizer", "admin") and "GET" in rule.methods:
            urls.append((rule.endpoint.split(".")[0], fill_ids(rule.rule)))
    return urls


# Routes anyone may open (everything else must refuse visitors)
PUBLIC = {"static", "public.home", "public.events", "public.event_detail", "public.event_calendar",
          "public.style_guide", "auth.login", "auth.register"}


def test_every_non_public_route_refuses_visitors(app, client):
    """Walk EVERY route of the app, GET and POST: a visitor must be sent to login (302)
    or get 401 (JSON API). This catches a new route that forgot its role check."""
    checked = 0
    for rule in app.url_map.iter_rules():
        if rule.endpoint in PUBLIC:
            continue
        url = fill_ids(rule.rule)
        for method in rule.methods & {"GET", "POST"}:
            r = client.open(url, method=method, json={} if rule.endpoint.startswith("api.") else None)
            assert r.status_code in (302, 401), (method, url, r.status_code)
            if r.status_code == 302:
                assert "/login" in r.headers["Location"], (method, url)
            checked += 1
    assert checked > 25


def test_visitors_are_sent_to_login(app, client):
    for _, url in protected_routes(app):
        r = client.get(url)
        assert r.status_code == 302 and "/login" in r.headers["Location"], url


@pytest.mark.parametrize("email, role", [("sita@test.np", "student"), ("prakash@test.np", "organizer"),
                                         ("admin@test.np", "admin")])
def test_roles_only_open_their_own_pages(app, client, email, role):
    login(client, email)
    for area, url in protected_routes(app):
        if url == "/dashboard":
            continue                       # /dashboard redirects every role to its own home
        code = client.get(url).status_code
        if area == role:
            # 302: e.g. scan page with no events; 404: test ids like /tickets/1 that don't exist
            assert code in (200, 302, 404), (role, url, code)
        else:
            assert code == 403, (role, url, code)


def test_post_routes_are_protected_too(client):
    login(client, "sita@test.np")
    assert client.post("/admin/events/1/delete").status_code == 403
    assert client.post("/organizer/events/1/delete").status_code == 403
