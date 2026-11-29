from functools import wraps

from flask import abort, current_app, flash, g, redirect, url_for


def c():
    """Shortcut to the dependency container."""
    return current_app.extensions["cems"]


def login_required(*roles):
    """Usage: @login_required()  or  @login_required('organizer', 'admin')"""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if g.user is None:
                flash("Please log in first.", "warning")
                return redirect(url_for("auth.login"))
            if roles and g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorator
