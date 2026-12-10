import datetime as dt

import pyotp
from flask import current_app, session

from app.extensions import db
from app.models.importing import StudentRecord
from app.models.user import OtpCode, User

from .security import (
    check_otp,
    hash_otp,
    hash_password,
    issue_otp,
    validate_password,
    verify_password,
)


class AuthError(ValueError):
    def __init__(self, messages, status=400):
        if isinstance(messages, str):
            messages = [messages]
        super().__init__("; ".join(messages))
        self.messages = messages
        self.status = status


def find_student_record(registration_no: str) -> StudentRecord | None:
    return (
        db.session.query(StudentRecord)
        .filter(db.func.lower(StudentRecord.registration_no) == (registration_no or "").strip().lower())
        .first()
    )


def signup_student(data: dict) -> tuple[User, OtpCode, str]:
    name = (data.get("name") or "").strip()
    registration_no = (data.get("registration_no") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""

    errors = []
    if not name:
        errors.append("Name is required.")
    record = find_student_record(registration_no)
    if record is None:
        errors.append("Registration number does not match any university record.")
    if not email and not phone:
        errors.append("Provide a mobile number or an email for OTP verification.")
    if email and "@" not in email:
        errors.append("Email address looks invalid.")
    errors += validate_password(
        password,
        {"name": name, "registration number": registration_no, "roll number": registration_no},
    )
    if errors:
        raise AuthError(errors)

    existing = db.session.query(User).filter(
        (User.email == email) | (User.registration_no == registration_no)
    ).first() if email else db.session.query(User).filter(
        User.registration_no == registration_no
    ).first()
    if existing is not None:
        raise AuthError("An account already exists for this registration number or email.")

    user = User(
        name=name,
        email=email or None,
        phone=phone or None,
        role="student",
        registration_no=registration_no,
        college_id=record.college_id if record else None,
        password_hash=hash_password(password),
        is_active=False,
    )
    db.session.add(user)
    db.session.flush()
    otp, code = issue_otp(user, purpose="signup")
    db.session.commit()
    return user, otp, code


def verify_signup_otp(otp_id: int, code: str) -> User:
    otp = db.session.get(OtpCode, otp_id)
    ok, message = check_otp(otp, code, current_app.config["OTP_MAX_ATTEMPTS"])
    if not ok:
        raise AuthError(message, status=400)
    user = db.session.get(User, otp.user_id)
    user.is_active = True
    db.session.commit()
    return user


def authenticate(identifier: str, password: str) -> User | None:
    ident = (identifier or "").strip()
    user = None
    if ident:
        user = db.session.query(User).filter(
            (db.func.lower(User.email) == ident.lower()) | (User.registration_no == ident)
        ).first()
    if user is None or not user.is_active:
        return None
    if not verify_password(user.password_hash, password or ""):
        return None
    return user


def verify_twofa(user: User, code: str) -> bool:
    if not user.twofa_secret or not user.twofa_enabled:
        return False
    totp = pyotp.TOTP(user.twofa_secret)
    return totp.verify((code or "").strip(), valid_window=1)


def start_login_session(user: User) -> None:
    csrf_token = session.get("csrf_token")
    session.clear()
    session["user_id"] = user.id
    session["csrf_token"] = csrf_token
    session.permanent = True


def logout() -> None:
    session.clear()
