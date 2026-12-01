"""
Things every template can use: date filters and the variables for the
sidebar / topbar (role, user, nav_items).

register_template_helpers(app) is called once from create_app().
"""
from flask import has_request_context, request

from app.mock_data import NAV, ROLES, USERS


def current_role():
    """Which role we are previewing as.
    TEMPORARY (until login is built in step 4): comes from ?role=... ;
    if missing, pages of the organizer/admin blueprints use their own role.
    Later Flask-Login's current_user.role decides this."""
    role = request.args.get("role")
    if role in ROLES:
        return role
    if request.blueprint in ("organizer", "admin"):
        return request.blueprint
    return "student"


# ---------- date filters, used like {{ event.date|nice_date }} ----------

def nice_date(d):
    """date(2026, 12, 12) -> 'Sat, 12 Dec'"""
    return f"{d:%a}, {d.day} {d:%b}"


def day_number(d):
    """date(2026, 12, 12) -> 12"""
    return d.day


def month_short(d):
    """date(2026, 12, 12) -> 'Dec'"""
    return f"{d:%b}"


def register_template_helpers(app):
    app.add_template_filter(nice_date, "nice_date")
    app.add_template_filter(day_number, "day")
    app.add_template_filter(month_short, "month")

    @app.url_defaults
    def keep_role_in_links(endpoint, values):
        """While previewing as organizer/admin, every url_for() link keeps ?role=...
        so clicking around does not switch back to the student view. (TEMPORARY)"""
        if endpoint == "static" or "role" in values or not has_request_context():
            return
        role = current_role()
        if role != "student":
            values["role"] = role

    @app.context_processor
    def inject_globals():
        """Variables available in EVERY template."""
        role = current_role()
        return {"role": role, "roles": ROLES, "user": USERS[role], "nav_items": NAV[role]}
