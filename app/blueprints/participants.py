from flask import Blueprint, Response, flash, g, redirect, render_template, url_for

from app.utils import c, login_required

bp = Blueprint("participants", __name__)


@bp.route("/events/<int:event_id>/participants")
@login_required("organizer", "admin")
def list_participants(event_id):
    event, rows = c().participant_service.list_participants(g.user, event_id)
    return render_template("participants.html", event=event, participants=rows)


@bp.post("/registrations/<int:reg_id>/check-in")
@login_required("organizer", "admin")
def check_in(reg_id):
    reg = c().participant_service.check_in(g.user, reg_id)
    flash("Participant checked in.", "success")
    return redirect(url_for("participants.list_participants", event_id=reg["event_id"]))


@bp.route("/events/<int:event_id>/participants.csv")
@login_required("organizer", "admin")
def export_csv(event_id):
    data = c().participant_service.export_csv(g.user, event_id)
    return Response(data, mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=participants_{event_id}.csv"})
