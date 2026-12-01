"""Step (b): admin manages organizer accounts."""
from app.extensions import db
from app.models import User
from tests.conftest import event_by_title, login, user_by_email

GOOD = {"name": "Bina Shrestha", "email": "Bina@College.edu.np", "department": "BCA", "password": "Strong#Pass9"}


def add(client, **changes):
    return client.post("/admin/organizers/new", data={**GOOD, **changes})


def test_admin_creates_organizer_and_sees_password_once(client):
    login(client, "admin@test.np")
    r = add(client)
    html = r.get_data(as_text=True)
    assert r.status_code == 200 and "Organizer added" in html
    assert "Strong#Pass9" in html and "only once" in html            # shown on this one page
    assert r.headers["Cache-Control"] == "no-store"                    # browser must not cache it

    user = user_by_email("bina@college.edu.np")                        # email saved in lower case
    assert user.role == "organizer" and user.is_active and user.must_change_password
    assert user.created_by == user_by_email("admin@test.np").id
    assert "Strong#Pass9" not in user.password_hash and user.check_password("Strong#Pass9")

    listing = client.get("/admin/organizers").get_data(as_text=True)
    assert "Bina Shrestha" in listing and "Strong#Pass9" not in listing  # list never shows passwords


def test_validation_duplicate_email_format_and_weak_password(client):
    login(client, "admin@test.np")
    html = add(client, email="PRAKASH@test.np").get_data(as_text=True)    # exists (case-insensitive)
    assert "already exists" in html
    assert "valid email" in add(client, email="not-an-email").get_data(as_text=True)
    weak = add(client, password="password").get_data(as_text=True)
    assert "Password needs" in weak and "upper-case" in weak and "symbol" in weak
    assert user_by_email("bina@college.edu.np") is None


def test_edit_keeps_unique_email(client):
    login(client, "admin@test.np")
    org = user_by_email("prakash@test.np")
    client.post(f"/admin/organizers/{org.id}/edit", data={"name": "Prakash G.", "email": "prakash@test.np", "department": ""})
    assert org.name == "Prakash G."                                    # own email is fine
    html = client.post(f"/admin/organizers/{org.id}/edit",
                       data={"name": "Prakash G.", "email": "anjali@test.np", "department": ""}).get_data(as_text=True)
    assert "already exists" in html and org.email == "prakash@test.np"


def test_reset_password_shows_once_and_forces_change(client):
    login(client, "admin@test.np")
    org = user_by_email("prakash@test.np")
    org.failed_logins = 5
    db.session.commit()
    r = client.post(f"/admin/organizers/{org.id}/reset-password", data={"password": "New#Pass2026"})
    assert "New#Pass2026" in r.get_data(as_text=True) and r.headers["Cache-Control"] == "no-store"
    assert org.check_password("New#Pass2026") and org.must_change_password and org.failed_logins == 0


def test_deactivate_and_reactivate(client):
    login(client, "admin@test.np")
    org = user_by_email("anjali@test.np")
    client.post(f"/admin/organizers/{org.id}/toggle-active")
    assert org.is_active is False
    client.post(f"/admin/organizers/{org.id}/toggle-active")
    assert org.is_active is True


def test_delete_only_without_events(client):
    login(client, "admin@test.np")
    busy = user_by_email("prakash@test.np")                            # runs events
    html = client.post(f"/admin/organizers/{busy.id}/delete", follow_redirects=True).get_data(as_text=True)
    assert "still runs" in html and user_by_email("prakash@test.np") is not None
    add(client)
    new = user_by_email("bina@college.edu.np")
    client.post(f"/admin/organizers/{new.id}/delete")
    assert user_by_email("bina@college.edu.np") is None


def test_only_organizer_accounts_can_be_managed_here(client):
    login(client, "admin@test.np")
    student = user_by_email("sita@test.np")
    assert client.get(f"/admin/organizers/{student.id}/edit").status_code == 404
    assert client.post(f"/admin/organizers/{student.id}/delete").status_code == 404


def test_organizer_cannot_open_admin_organizer_pages(client):
    login(client, "prakash@test.np")
    for url in ["/admin/organizers", "/admin/organizers/new"]:
        assert client.get(url).status_code == 403
    assert client.post("/admin/organizers/new", data=GOOD).status_code == 403
    assert user_by_email("bina@college.edu.np") is None
