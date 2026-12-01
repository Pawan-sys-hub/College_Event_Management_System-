"""
Account pages: register (students only), log in, log out, profile.
"""
from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.forms import LoginForm, RegisterForm
from app.models import Category, Registration, User

bp = Blueprint("auth", __name__)


def home_for(user):
    """Where each role lands after logging in."""
    return {"admin": url_for("admin.dashboard"),
            "organizer": url_for("organizer.events")}.get(user.role, url_for("student.dashboard"))


def safe_next_url():
    """The ?next= page to go back to after login, but only if it is a page of THIS site.
    (Otherwise a link like /login?next=https://evil.com could send users to another site.)"""
    target = request.args.get("next", "")
    if target.startswith("/") and not target.startswith("//") and not urlsplit(target).netloc:
        return target
    return None


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(home_for(current_user))

    form = RegisterForm()
    if form.validate_on_submit():            # POST + CSRF token OK + every field valid
        user = User(name=form.name.data.strip(),
                    email=form.email.data.strip().lower(),
                    role="student",           # sign-up can only create students
                    department=form.department.data,
                    semester=form.semester.data,
                    roll_no=form.roll_no.data.strip())
        user.set_password(form.password.data)   # only the hash is saved
        db.session.add(user)
        db.session.commit()
        flash("Account created. You can log in now.", "success")
        return redirect(url_for("auth.login"))

    return render_template("public/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(home_for(current_user))

    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(db.select(User).filter_by(email=form.email.data.strip().lower()))
        # Same message for "no such email" and "wrong password", so nobody can find out which emails exist
        if user is None or not user.check_password(form.password.data):
            flash("Wrong email or password.", "error")
        else:
            login_user(user, remember=form.remember.data)
            flash(f"Welcome back, {user.name.split()[0]}!", "success")
            return redirect(safe_next_url() or home_for(user))

    return render_template("public/login.html", form=form)


@bp.route("/logout", methods=["POST"])       # POST (with CSRF token) so a link on another site can't log you out
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("public.home"))


@bp.route("/profile")
@login_required                               # every role has a profile
def profile():
    categories = db.session.scalars(db.select(Category).order_by(Category.name)).all()
    tickets_count = db.session.scalar(
        db.select(db.func.count(Registration.id))
        .where(Registration.user_id == current_user.id, Registration.status != "cancelled"))
    return render_template("student/profile.html", categories=categories, tickets_count=tickets_count)
