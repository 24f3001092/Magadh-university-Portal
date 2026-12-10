import json

from app.extensions import db
from app.models.user import TimestampMixin

EXAM_FORM_TYPES = ("regular", "back", "ex_student")
EXAM_FORM_STATUSES = ("draft", "submitted", "college_verified", "approved", "rejected")
RESULT_STATUSES = ("Pass", "Fail", "Absent", "Promoted", "Pending")
UPLOAD_STATUSES = ("pending_review", "first_approved", "published", "rejected")


class ExamSession(db.Model, TimestampMixin):
    __tablename__ = "exam_sessions"

    id = db.Column(db.Integer, primary_key=True)
    name_en = db.Column(db.String(120), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    semester = db.Column(db.String(30))
    course_level = db.Column(db.String(40), default="undergraduate")
    is_active = db.Column(db.Boolean, default=True, nullable=False)


class ExamForm(db.Model, TimestampMixin):
    __tablename__ = "exam_forms"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("exam_sessions.id"), nullable=False, index=True)
    student_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    college_id = db.Column(db.Integer, db.ForeignKey("colleges.id"), nullable=False, index=True)
    registration_no = db.Column(db.String(40), nullable=False, index=True)
    exam_type = db.Column(db.String(20), nullable=False)
    subjects = db.Column(db.Text, default="[]", nullable=False)
    status = db.Column(db.String(30), default="draft", nullable=False, index=True)
    college_verified_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    approved_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    rejection_reason = db.Column(db.Text)

    admit_card = db.relationship("AdmitCard", back_populates="exam_form", uselist=False)


class AdmitCard(db.Model, TimestampMixin):
    __tablename__ = "admit_cards"

    id = db.Column(db.Integer, primary_key=True)
    exam_form_id = db.Column(db.Integer, db.ForeignKey("exam_forms.id"), nullable=False, index=True)
    roll_no = db.Column(db.String(40), unique=True, nullable=False)
    centre = db.Column(db.String(200))

    exam_form = db.relationship("ExamForm", back_populates="admit_card")


class MarksUpload(db.Model, TimestampMixin):
    __tablename__ = "marks_uploads"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("exam_sessions.id"), nullable=False, index=True)
    subject = db.Column(db.String(160), nullable=False)
    college_id = db.Column(db.Integer, db.ForeignKey("colleges.id"), index=True)
    uploaded_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(30), default="pending_review", nullable=False, index=True)
    first_approved_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    second_approved_by = db.Column(db.Integer, db.ForeignKey("users.id"))

    rows = db.relationship(
        "MarksRow", back_populates="upload", cascade="all, delete-orphan"
    )


class MarksRow(db.Model, TimestampMixin):
    __tablename__ = "marks_rows"

    id = db.Column(db.Integer, primary_key=True)
    upload_id = db.Column(db.Integer, db.ForeignKey("marks_uploads.id"), nullable=False, index=True)
    registration_no = db.Column(db.String(40), nullable=False)
    marks = db.Column(db.Integer)
    entry_status = db.Column(db.String(20), default="present", nullable=False)
    validation_errors = db.Column(db.Text)

    upload = db.relationship("MarksUpload", back_populates="rows")


class Result(db.Model, TimestampMixin):
    __tablename__ = "results"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("exam_sessions.id"), nullable=False, index=True)
    registration_no = db.Column(db.String(40), nullable=False, index=True)
    subject = db.Column(db.String(160), nullable=False)
    marks = db.Column(db.Integer)
    status = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.String(255))
    upload_id = db.Column(db.Integer, db.ForeignKey("marks_uploads.id"))


class Tender(db.Model, TimestampMixin):
    __tablename__ = "tenders"

    id = db.Column(db.Integer, primary_key=True)
    title_en = db.Column(db.String(255), nullable=False)
    title_hi = db.Column(db.String(255))
    description_en = db.Column(db.Text)
    description_hi = db.Column(db.Text)
    document_url = db.Column(db.String(300))
    opens_at = db.Column(db.DateTime)
    closes_at = db.Column(db.DateTime)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))


class AlumniProfile(db.Model, TimestampMixin):
    __tablename__ = "alumni_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    batch_year = db.Column(db.Integer)
    organisation = db.Column(db.String(200))
    designation = db.Column(db.String(200))
    is_public = db.Column(db.Boolean, default=False, nullable=False, index=True)


def dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def loads(value, default):
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default
