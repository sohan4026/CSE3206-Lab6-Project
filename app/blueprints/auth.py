from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.errors import ValidationError
from app.utils import c

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            c().auth.register(request.form.get("name"), request.form.get("email"),
                              request.form.get("password"), request.form.get("role", "student"))
        except ValidationError as exc:
            flash(str(exc), "danger")
            return render_template("register.html", form=request.form), 400
        flash("Account created. Please log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("register.html", form={})


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            user = c().auth.login(request.form.get("email"), request.form.get("password"))
        except ValidationError as exc:
            flash(str(exc), "danger")
            return render_template("login.html", form=request.form), 401
        session.clear()
        session["user_id"] = user["id"]
        flash(f"Welcome, {user['name']}!", "success")
        return redirect(url_for("events.index"))
    return render_template("login.html", form={})


@bp.post("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("events.index"))
