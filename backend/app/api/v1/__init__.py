from flask import Blueprint

api_bp = Blueprint("api", __name__)

from app.api.v1 import auth, colleges, students, admin  # noqa: E402,F401
