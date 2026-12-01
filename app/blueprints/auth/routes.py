"""
Account pages: log in, register, profile.

TEMPORARY: these routes still read the mock data in app/mock_data.py.
They are switched to the database step by step.
"""
from datetime import date, datetime, timedelta

from flask import Blueprint, Response, abort, redirect, render_template, request, url_for

from app.mock_data import *  # noqa: F401,F403  (temporary, removed when the database is used)
from app.template_helpers import current_role

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    # FRONTEND PHASE: no real check yet. A valid form just opens the dashboard.
    if request.method == "POST":
        return redirect(url_for("student.dashboard", role="student"))
    return render_template("public/login.html",
                           registered=request.args.get("registered"))


@bp.route("/register", methods=["GET", "POST"])
def register():
    # FRONTEND PHASE: nothing is saved yet. A valid form goes to the login page.
    if request.method == "POST":
        return redirect(url_for("auth.login", registered=1))
    return render_template("public/register.html",
                           departments=DEPARTMENTS, semesters=SEMESTERS)


@bp.route("/profile")
def profile():
    return render_template("student/profile.html", categories=category_list(),
                           tickets_count=len(TICKETS))
