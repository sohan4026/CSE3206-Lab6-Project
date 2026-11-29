from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from app.errors import NotFoundError, ValidationError
from app.utils import c, login_required

bp = Blueprint("events", __name__)


@bp.route("/")
def index():
    query = request.args.get("q", "").strip()
    return render_template("index.html", events=c().event_service.search(query), q=query)


@bp.route("/events/<int:event_id>")
def detail(event_id):
    event = c().event_service.get(event_id)
    user = g.user
    can_manage = bool(user and (user["role"] == "admin" or user["id"] == event["organizer_id"]))
    if event["status"] == "pending" and not can_manage:
        raise NotFoundError("Event not found.")
    my_reg = c().registrations.find(event_id, user["id"]) if user else None
    if my_reg and my_reg["status"] == "cancelled":
        my_reg = None
    return render_template("event_detail.html", event=event, my_reg=my_reg, can_manage=can_manage,
                           confirmed=c().registrations.count_confirmed(event_id),
                           seats_left=c().registration_service.seats_left(event))


@bp.route("/events/new", methods=["GET", "POST"])
@login_required("organizer", "admin")
def create():
    if request.method == "POST":
        try:
            event_id = c().event_service.create_event(g.user, request.form)
        except ValidationError as exc:
            flash(str(exc), "danger")
            return render_template("event_form.html", form=request.form, event=None), 400
        flash("Event created." + ("" if g.user["role"] == "admin" else " It will be public after admin approval."), "success")
        return redirect(url_for("events.detail", event_id=event_id))
    return render_template("event_form.html", form={}, event=None)


@bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
@login_required("organizer", "admin")
def edit(event_id):
    event = c().event_service.get(event_id)
    if request.method == "POST":
        try:
            c().event_service.update_event(g.user, event_id, request.form)
        except ValidationError as exc:
            flash(str(exc), "danger")
            return render_template("event_form.html", form=request.form, event=event), 400
        flash("Event updated. Registered participants were notified.", "success")
        return redirect(url_for("events.detail", event_id=event_id))
    return render_template("event_form.html", form=event, event=event)


@bp.post("/events/<int:event_id>/cancel")
@login_required("organizer", "admin")
def cancel(event_id):
    c().event_service.cancel_event(g.user, event_id)
    flash("Event cancelled. Participants were notified.", "info")
    return redirect(url_for("events.detail", event_id=event_id))


@bp.route("/my-events")
@login_required("organizer", "admin")
def my_events():
    return render_template("my_events.html", events=c().event_service.list_for_organizer(g.user))