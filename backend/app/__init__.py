import secrets

from flask import Flask, g, jsonify, render_template, request, session

from app.config import config_from_env
from app.extensions import db
from app.services.i18n import available_languages, translate

PROTOTYPE_BANNER = "Prototype. Not an official Magadh University website."

CSRF_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
CSRF_EXEMPT_PATHS = (
    "/api/v1/payments/webhook",
    "/api/v1/payments/mock/",
)


def create_app(config_object=None):
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_object or config_from_env())

    db.init_app(app)

    from app.api.v1 import api_bp
    from app.public.views import public_bp

    app.register_blueprint(api_bp, url_prefix="/api/v1")
    app.register_blueprint(public_bp)

    with app.app_context():
        db.create_all()

    @app.before_request
    def load_user_and_lang():
        g.current_user = None
        user_id = session.get("user_id")
        if user_id:
            from app.models.user import User

            user = db.session.get(User, user_id)
            if user is not None and user.is_active:
                g.current_user = user
            else:
                session.pop("user_id", None)

        lang = request.args.get("lang") or session.get("lang") or "en"
        if lang not in available_languages():
            lang = "en"
        session["lang"] = lang
        g.lang = lang

        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)

    @app.before_request
    def csrf_protect():
        if request.method in CSRF_METHODS:
            if any(request.path.startswith(p) for p in CSRF_EXEMPT_PATHS):
                return None
            token = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
            if not token or token != session.get("csrf_token"):
                if request.path.startswith("/api/"):
                    return jsonify(error="CSRF token missing or invalid."), 400
                return render_template("public/error.html", code=400,
                                       message="The form session expired. Please try again."), 400

    @app.after_request
    def set_headers(response):
        if "csrf_token" in session:
            response.set_cookie("csrf_token", session["csrf_token"], samesite="Strict")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        return response

    @app.context_processor
    def template_globals():
        return {
            "t": lambda key: translate(key, g.get("lang", "en")),
            "lang": g.get("lang", "en"),
            "banner_text": PROTOTYPE_BANNER,
            "csrf_token": session.get("csrf_token", ""),
            "current_user": g.get("current_user"),
        }

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith("/api/"):
            return jsonify(error="Not found."), 404
        return render_template("public/error.html", code=404,
                               message="The page you were looking for does not exist."), 404

    @app.errorhandler(500)
    def server_error(error):
        if request.path.startswith("/api/"):
            return jsonify(error="Something went wrong on our side."), 500
        return render_template("public/error.html", code=500,
                               message="Something went wrong. Please try again later."), 500

    return app
