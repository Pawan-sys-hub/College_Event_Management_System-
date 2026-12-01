"""
Things every template can use: date filters, the sidebar items for the
logged-in user's role, and page_url() for pagination links.

register_template_helpers(app) is called once from create_app().
"""
from flask import request, url_for
from flask_login import current_user

from app.constants import NAV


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


def page_url(page):
    """Link to another page of the current list, keeping the search and filters.
    /events?q=fest&page=1  ->  page_url(2)  ->  /events?q=fest&page=2"""
    args = request.args.to_dict()
    args["page"] = page
    return url_for(request.endpoint, **(request.view_args or {}), **args)


def register_template_helpers(app):
    app.add_template_filter(nice_date, "nice_date")
    app.add_template_filter(day_number, "day")
    app.add_template_filter(month_short, "month")
    app.add_template_global(page_url, "page_url")

    @app.context_processor
    def inject_globals():
        """Variables available in EVERY template.
        user      = the logged-in user (None for visitors)
        role      = 'student' / 'organizer' / 'admin' (None for visitors)
        nav_items = sidebar buttons for that role"""
        if current_user.is_authenticated:
            return {"user": current_user, "role": current_user.role,
                    "nav_items": NAV[current_user.role]}
        return {"user": None, "role": None, "nav_items": []}
