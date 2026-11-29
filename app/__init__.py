import os

from flask import Flask, flash, g, redirect, render_template, request, session, url_for

from app.container import Container
from app.database import Database
from app.errors import NotFoundError, PermissionDeniedError, ValidationError


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-change-me"),
        DATABASE=os.path.join(app.instance_path, "cems.sqlite"),
        SEED_ADMIN=True,
        ADMIN_EMAIL=os.environ.get("ADMIN_EMAIL", "admin@campus.edu"),
        ADMIN_PASSWORD=os.environ.get("ADMIN_PASSWORD", "admin123"),
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(os.path.dirname(os.path.abspath(app.config["DATABASE"])), exist_ok=True)

    db = Database(app.config["DATABASE"])
    db.init_schema()
    container = Container(db)
    app.extensions["cems"] = container
    if app.config["SEED_ADMIN"]:
        container.auth.ensure_admin(app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"])

    from app.blueprints import admin, auth, events, notifications, participants, registrations
    for module in (auth, events, registrations, participants, notifications, admin):
        app.register_blueprint(module.bp)

    @app.before_request
    def load_user():
        user_id = session.get("user_id")
        g.user = container.users.get_by_id(user_id) if user_id else None

    @app.context_processor
    def inject_globals():
        user = g.get("user")
        unread = container.notification_service.unread_count(user["id"]) if user else 0
        return {"current_user": user, "unread_count": unread}

    @app.errorhandler(ValidationError)
    def handle_validation(exc):
        flash(str(exc), "danger")
        return redirect(request.referrer or url_for("events.index"))

    @app.errorhandler(NotFoundError)
    def handle_not_found(exc):
        return render_template("error.html", code=404, message=str(exc)), 404

    @app.errorhandler(PermissionDeniedError)
    def handle_denied(exc):
        return render_template("error.html", code=403, message=str(exc)), 403

    @app.errorhandler(404)
    def page_not_found(_):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("error.html", code=403, message="You are not allowed to open this page."), 403

    return app
