"""B7: certificates (PDF), admin users / role change, reports + CSV, chart JSON endpoints, 500 page."""
import csv
import io
import os
from datetime import datetime, timedelta

from app.extensions import db
from app.models import Certificate, Registration
from app.services.qr import new_token
from tests.conftest import event_by_title, login, make_student, user_by_email


def attended_registration(user, event, attended=True):
    reg = Registration(user=user, event=event, status="registered", qr_token=new_token(),
                       attended=attended, checked_in_at=event.start_at if attended else None)
    db.session.add(reg)
    db.session.commit()
    return reg


# ----- certificates -----
def test_certificate_only_for_attended_completed_events(app, client):
    sita = user_by_email("sita@test.np")
    attended_registration(sita, event_by_title("Old Seminar"))                     # finished + attended
    attended_registration(sita, event_by_title("Tech Talk 1"), attended=False)     # future, not attended
    login(client, "sita@test.np")
    html = client.get("/certificates").get_data(as_text=True)
    cert = db.session.scalar(db.select(Certificate))
    assert "Old Seminar" in html and "Tech Talk 1" not in html
    assert cert.certificate_no == f"CERT-{event_by_title('Old Seminar').start_at.year}-{cert.registration_id:06d}"


def test_certificate_pdf_download(app, client):
    reg = attended_registration(user_by_email("sita@test.np"), event_by_title("Old Seminar"))
    login(client, "sita@test.np")
    client.get("/certificates")                                   # issues the certificate
    cert = reg.certificate
    r = client.get(f"/certificates/{cert.id}/download")
    assert r.status_code == 200 and r.mimetype == "application/pdf"
    assert r.data.startswith(b"%PDF") and len(r.data) > 1000
    assert f"{cert.certificate_no}.pdf" in r.headers["Content-Disposition"]
    assert os.path.exists(os.path.join(app.config["CERTIFICATE_FOLDER"], f"{cert.certificate_no}.pdf"))


def test_certificate_numbers_unique_and_private(client):
    other = make_student(1)
    old = event_by_title("Old Seminar")
    r1 = attended_registration(user_by_email("sita@test.np"), old)
    r2 = attended_registration(other, old)
    login(client, "student1@test.np")
    client.get("/certificates")
    client.post("/logout")
    login(client, "sita@test.np")
    client.get("/certificates")
    assert r1.certificate.certificate_no != r2.certificate.certificate_no
    assert client.get(f"/certificates/{r2.certificate.id}/download").status_code == 404   # not hers


# ----- admin users -----
def test_admin_changes_role_but_not_own(client):
    login(client, "admin@test.np")
    sita = user_by_email("sita@test.np")
    client.post(f"/admin/users/{sita.id}/role", data={"role": "organizer"})
    assert sita.role == "organizer"
    admin = user_by_email("admin@test.np")
    html = client.post(f"/admin/users/{admin.id}/role", data={"role": "student"},
                       follow_redirects=True).get_data(as_text=True)
    assert admin.role == "admin" and "remove your own admin role" in html
    assert client.post(f"/admin/users/{sita.id}/role", data={"role": "king"}).status_code == 400


def test_admin_users_search_and_filter(client):
    login(client, "admin@test.np")
    assert "Sita Sharma" in client.get("/admin/users?q=sita").get_data(as_text=True)
    organizers = client.get("/admin/users?role=organizer").get_data(as_text=True)
    assert "Prakash Gurung" in organizers and "Sita Sharma" not in organizers


# ----- reports, CSV, chart data -----
def test_reports_page_and_csv(client):
    old = event_by_title("Old Seminar")
    attended_registration(user_by_email("sita@test.np"), old)
    attended_registration(make_student(1), old, attended=False)
    login(client, "admin@test.np")
    html = client.get("/admin/reports").get_data(as_text=True)
    assert "Old Seminar" in html and "50%" in html
    r = client.get("/admin/reports.csv")
    assert r.mimetype == "text/csv" and "attachment" in r.headers["Content-Disposition"]
    rows = list(csv.reader(io.StringIO(r.get_data(as_text=True).lstrip("﻿"))))
    assert rows[0][0] == "Event" and rows[1][0] == "Old Seminar" and rows[1][5:] == ["2", "1", "50"]
    assert rows[-1][0] == "Total"


def test_chart_endpoints(client):
    attended_registration(user_by_email("sita@test.np"), event_by_title("Old Seminar"))
    login(client, "admin@test.np")
    trend = client.get("/api/admin/trend").get_json()
    assert len(trend["labels"]) == 5 and sum(trend["values"]) >= 1
    attendance = client.get("/api/admin/attendance").get_json()
    assert attendance == {"labels": ["Old Seminar"], "values": [100]}
    assert client.get("/api/student/activity").status_code == 403        # admin is not a student
    client.post("/logout")
    login(client, "sita@test.np")
    activity = client.get("/api/student/activity").get_json()
    assert set(activity) == {"week", "month", "semester"} and len(activity["week"]["values"]) == 7
    assert client.get("/api/admin/trend").status_code == 403


def test_admin_dashboard_real_numbers(client):
    old = event_by_title("Old Seminar")
    attended_registration(user_by_email("sita@test.np"), old)
    login(client, "admin@test.np")
    html = client.get("/admin").get_data(as_text=True)
    assert 'class="display-num">1<' in html                          # 1 registration in total
    assert "100%" in html                                            # average attendance


# ----- 500 page -----
def test_500_page(app):
    app.config["PROPAGATE_EXCEPTIONS"] = False         # behave like the real site, not like a test

    @app.route("/boom")
    def boom():
        raise RuntimeError("test error")
    r = app.test_client().get("/boom")
    assert r.status_code == 500 and "Something went wrong" in r.get_data(as_text=True)
    assert "test error" not in r.get_data(as_text=True)              # no technical details shown
