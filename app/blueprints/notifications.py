from flask import Blueprint, g, render_template

from app.utils import c, login_required

bp = Blueprint("notifications", __name__)


@bp.route("/notifications")
@login_required()
def inbox():
    items = c().notification_service.list_for_user(g.user["id"])
    c().notification_service.mark_all_read(g.user["id"])
    return render_template("notifications.html", notifications=items)
