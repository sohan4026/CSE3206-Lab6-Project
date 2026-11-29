from flask import Blueprint, flash, g, redirect, render_template, url_for

from app.utils import c, login_required

bp = Blueprint("registrations", __name__)


@bp.post("/events/<int:event_id>/register")
@login_required()
def register(event_id):
    outcome = c().registration_service.register(g.user, event_id)
    flash("You are registered!" if outcome == "confirmed"
          else "The event is full: you were added to the waiting list.", "success")
    return redirect(url_for("events.detail", event_id=event_id))


@bp.post("/events/<int:event_id>/unregister")
@login_required()
def unregister(event_id):
    c().registration_service.cancel(g.user, event_id)
    flash("Your registration was cancelled.", "info")
    return redirect(url_for("events.detail", event_id=event_id))


@bp.route("/my-registrations")
@login_required()
def mine():
    return render_template("my_registrations.html",
                           registrations=c().registration_service.list_for_user(g.user))
