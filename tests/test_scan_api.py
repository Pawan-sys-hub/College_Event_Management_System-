"""B5: POST /api/scan results, permissions, CSRF, and the live attendance API."""
from app.extensions import db
from app.services.registration import register_for_event
from tests.conftest import TestConfig, event_by_title, login, make_student, user_by_email


def scan(client, token, event_id):
    return client.post("/api/scan", json={"token": token, "event_id": event_id}).get_json()


def setup_tickets():
    talk1, talk3 = event_by_title("Tech Talk 1"), event_by_title("Tech Talk 3")   # both Prakash's
    r1 = register_for_event(user_by_email("sita@test.np"), talk1.id)
    r2 = register_for_event(make_student(1), talk3.id)
    return talk1, talk3, r1, r2


def test_scan_success_then_already_checked_in(app, client):
    talk1, _, r1, _ = setup_tickets()
    login(client, "prakash@test.np")
    first = scan(client, r1.qr_token, talk1.id)
    assert first["result"] == "success" and first["name"] == "Sita Sharma" and first["time"]
    assert first["checked_in"] == 1 and first["total"] == 1 and first["percent"] == 100
    again = scan(client, r1.qr_token, talk1.id)
    assert again["result"] == "already_checked_in" and again["time"] == first["time"]


def test_scan_short_code_typed_by_hand(client):
    talk1, _, r1, _ = setup_tickets()
    login(client, "prakash@test.np")
    assert scan(client, r1.code.lower(), talk1.id)["result"] == "success"     # cems-00001 works too


def test_scan_wrong_event_and_invalid(client):
    talk1, talk3, r1, r2 = setup_tickets()
    login(client, "prakash@test.np")
    wrong = scan(client, r2.qr_token, talk1.id)
    assert wrong["result"] == "wrong_event" and "Tech Talk 3" in wrong["message"]
    assert scan(client, "not-a-real-token", talk1.id)["result"] == "invalid"
    assert scan(client, "", talk1.id)["result"] == "invalid"


def test_waitlisted_ticket_is_invalid(client):
    e = event_by_title("Tech Talk 1")
    e.capacity = 1
    db.session.commit()
    register_for_event(make_student(1), e.id)
    waiting = register_for_event(make_student(2), e.id)
    login(client, "prakash@test.np")
    assert scan(client, waiting.qr_token, e.id)["result"] == "invalid"


def test_scan_permissions(client):
    talk1, _, r1, _ = setup_tickets()
    assert client.post("/api/scan", json={"token": r1.qr_token, "event_id": talk1.id}).status_code == 401
    login(client, "sita@test.np")                                       # students can't scan
    assert client.post("/api/scan", json={"token": r1.qr_token, "event_id": talk1.id}).status_code == 403
    client.post("/logout")
    login(client, "anjali@test.np")                                     # not her event
    assert client.post("/api/scan", json={"token": r1.qr_token, "event_id": talk1.id}).status_code == 403
    client.post("/logout")
    login(client, "admin@test.np")                                      # admins can scan any event
    assert scan(client, r1.qr_token, talk1.id)["result"] == "success"


def test_attendance_api_for_live_list(client):
    talk1, _, r1, _ = setup_tickets()
    login(client, "prakash@test.np")
    scan(client, r1.qr_token, talk1.id)
    data = client.get(f"/api/events/{talk1.id}/attendance").get_json()
    assert data["checked_in"] == 1 and r1.code in data["checked"]


def test_scan_needs_csrf_token(tmp_path):
    """With CSRF switched on (like the real site), a POST without the X-CSRFToken header fails."""
    import re
    from app import create_app
    from tests.conftest import make_sample_data

    class CsrfConfig(TestConfig):
        WTF_CSRF_ENABLED = True
    app = create_app(CsrfConfig)
    with app.app_context():
        db.create_all()
        make_sample_data()
        talk1, _, r1, _ = setup_tickets()
        client = app.test_client()
        page = client.get("/login").get_data(as_text=True)
        token = re.search(r'name="csrf-token" content="([^"]+)"', page).group(1)
        client.post("/login", data={"csrf_token": token, "email": "prakash@test.np", "password": "Test@1234"})
        body = {"token": r1.qr_token, "event_id": talk1.id}
        assert client.post("/api/scan", json=body).status_code == 400                       # no header
        ok = client.post("/api/scan", json=body, headers={"X-CSRFToken": token})
        assert ok.get_json()["result"] == "success"
        db.session.remove()
        db.drop_all()
