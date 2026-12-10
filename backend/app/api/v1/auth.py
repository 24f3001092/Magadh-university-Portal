from flask import current_app, g, jsonify, request, session

from app.api.v1 import api_bp
from app.extensions import db
from app.models.user import TWO_FA_ROLES
from app.services import audit
from app.services.auth_flow import (
    AuthError,
    authenticate,
    signup_student,
    start_login_session,
    verify_signup_otp,
    verify_twofa,
)
from app.services.security import rate_limit_clear, rate_limit_hit
from app.services.validation import valid_email, valid_phone


def client_ip():
    return request.remote_addr or "unknown"


@api_bp.post("/auth/signup")
def auth_signup():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    key = f"signup:{client_ip()}"
    limit = current_app.config["OTP_RATE_LIMIT"]
    if not rate_limit_hit(key, limit[0], limit[1]):
        return jsonify(error="Too many attempts. Please try again later."), 429
    try:
        user, otp, code = signup_student(data)
    except AuthError as exc:
        return jsonify(error=exc.messages[0], errors=exc.messages), exc.status

    response = {"otp_id": otp.id, "message": "OTP sent for verification."}
    if current_app.config.get("DEBUG_OTP_ECHO"):
        response["debug_otp"] = code
    return jsonify(response), 201


@api_bp.post("/auth/verify-otp")
def auth_verify_otp():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    otp_id = data.get("otp_id")
    code = (data.get("code") or "").strip()
    if not otp_id or not str(otp_id).isdigit():
        return jsonify(error="otp_id is required."), 400
    try:
        user = verify_signup_otp(int(str(otp_id)), code)
    except AuthError as exc:
        return jsonify(error=exc.messages[0], errors=exc.messages), exc.status
    start_login_session(user)
    audit.log("auth.otp_verified", "user", user.id)
    return jsonify(message="Account verified and logged in.", user={"id": user.id, "name": user.name, "role": user.role})


@api_bp.post("/auth/login")
def auth_login():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    identifier = (data.get("identifier") or "").strip()
    password = data.get("password") or ""
    key = f"login:{client_ip()}:{identifier.lower()}"
    limit = current_app.config["LOGIN_RATE_LIMIT"]
    if not rate_limit_hit(key, limit[0], limit[1]):
        return jsonify(error="Too many login attempts. Please wait and try again."), 429

    user = authenticate(identifier, password)
    if user is None:
        return jsonify(error="Invalid credentials."), 401

    if user.role in TWO_FA_ROLES:
        if not user.twofa_enabled:
            return jsonify(error="Two-factor authentication must be enabled for staff accounts. Contact an administrator."), 403
        session["pre_2fa_user_id"] = user.id
        return jsonify(two_fa_required=True), 200

    rate_limit_clear(key)
    start_login_session(user)
    audit.log("auth.login", "user", user.id)
    return jsonify(user={"id": user.id, "name": user.name, "role": user.role, "college_id": user.college_id})


@api_bp.post("/auth/verify-2fa")
def auth_verify_2fa():
    user_id = session.get("pre_2fa_user_id")
    if not user_id:
        return jsonify(error="No pending two-factor login."), 400
    from app.extensions import db as _db
    from app.models.user import User

    user = _db.session.get(User, user_id)
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    if user is None or not verify_twofa(user, data.get("code") or ""):
        return jsonify(error="Invalid two-factor code."), 401
    session.pop("pre_2fa_user_id", None)
    start_login_session(user)
    audit.log("auth.login_2fa", "user", user.id)
    return jsonify(user={"id": user.id, "name": user.name, "role": user.role, "college_id": user.college_id})


@api_bp.post("/auth/logout")
def auth_logout():
    from app.services.auth_flow import logout

    audit.log("auth.logout", "user", getattr(g.current_user, "id", None))
    logout()
    return jsonify(message="Logged out.")


@api_bp.get("/auth/me")
def auth_me():
    user = g.current_user
    if user is None:
        return jsonify(user=None), 200
    return jsonify(user={
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "college_id": user.college_id,
        "registration_no": user.registration_no,
    })


@api_bp.get("/csrf")
def csrf_token():
    return jsonify(csrf_token=session.get("csrf_token", ""))
