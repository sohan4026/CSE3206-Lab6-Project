from flask import Blueprint, flash, g, redirect, render_template, url_for

from app.utils import c, login_required

bp = Blueprint("admin", __name__)


@bp.route("/admin")
@login_required("admin")
def dashboard():
    return render_template("admin_dashboard.html",
                           stats=c().admin_service.stats(g.user),
                           pending=c().admin_service.pending_events(g.user))


@bp.post("/admin/events/<int:event_id>/approve")
@login_required("admin")
def approve(event_id):
    c().event_service.approve_event(g.user, event_id)
    flash("Event approved.", "success")
    return redirect(url_for("admin.dashboard"))
