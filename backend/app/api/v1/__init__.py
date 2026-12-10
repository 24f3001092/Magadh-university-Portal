from flask import Blueprint

api_bp = Blueprint("api", __name__)

from app.api.v1 import admin, auth, colleges, college, exams, insights, payments_api, services, students  # noqa: E402,F401
