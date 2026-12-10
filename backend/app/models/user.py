import datetime as dt

from app.extensions import db


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=lambda: dt.datetime.now(dt.timezone.utc), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: dt.datetime.now(dt.timezone.utc),
        onupdate=lambda: dt.datetime.now(dt.timezone.utc),
        nullable=False,
    )


ROLES = (
    "super_admin",
    "university_admin",
    "exam_controller",
    "finance_officer",
    "college_admin",
    "college_staff",
    "student",
    "alumnus",
    "cell_officer",
)

UNIVERSITY_ROLES = ("super_admin", "university_admin", "exam_controller", "finance_officer")
TWO_FA_ROLES = ("super_admin", "university_admin", "exam_controller", "finance_officer")
COLLEGE_SCOPED_ROLES = ("college_admin", "college_staff")
EXAM_ROLES = ("exam_controller", "super_admin", "university_admin")
CELL_COMMITTEE_ROLES = ("cell_officer", "super_admin")


class User(db.Model, TimestampMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, index=True)
    phone = db.Column(db.String(20), index=True)
    password_hash = db.Column(db.String(255))
    role = db.Column(db.String(30), nullable=False, index=True)
    college_id = db.Column(db.Integer, db.ForeignKey("colleges.id"), index=True)
    registration_no = db.Column(db.String(40), index=True)
    is_active = db.Column(db.Boolean, default=False, nullable=False)
    twofa_secret = db.Column(db.String(64))
    twofa_enabled = db.Column(db.Boolean, default=False, nullable=False)
    must_set_password = db.Column(db.Boolean, default=False, nullable=False)

    college = db.relationship(
        "College", back_populates="users", foreign_keys=[college_id]
    )
    otps = db.relationship("OtpCode", back_populates="user", cascade="all, delete-orphan")

    def is_university_level(self) -> bool:
        return self.role in UNIVERSITY_ROLES

    def is_college_scoped(self) -> bool:
        return self.role in COLLEGE_SCOPED_ROLES

    def two_fa_required(self) -> bool:
        return self.role in TWO_FA_ROLES


class OtpCode(db.Model, TimestampMixin):
    __tablename__ = "otp_codes"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    purpose = db.Column(db.String(30), nullable=False)
    code_hash = db.Column(db.String(255), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    attempts = db.Column(db.Integer, default=0, nullable=False)
    consumed_at = db.Column(db.DateTime)

    user = db.relationship("User", back_populates="otps")

    def is_expired(self) -> bool:
        expires_at = self.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=dt.timezone.utc)
        return dt.datetime.now(dt.timezone.utc) >= expires_at

    def is_used(self) -> bool:
        return self.consumed_at is not None
