import datetime as dt

from app.extensions import db
from app.models.user import TimestampMixin

IMPORT_STATUSES = ("previewed", "committed", "rolled_back", "failed")
ROW_STATUSES = ("ok", "error", "duplicate")


class CsvImport(db.Model, TimestampMixin):
    __tablename__ = "csv_imports"

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    uploaded_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    status = db.Column(db.String(20), default="previewed", nullable=False, index=True)
    row_count = db.Column(db.Integer, default=0, nullable=False)
    error_count = db.Column(db.Integer, default=0, nullable=False)
    duplicate_count = db.Column(db.Integer, default=0, nullable=False)
    warning_count = db.Column(db.Integer, default=0, nullable=False)

    rows = db.relationship(
        "CsvImportRow", back_populates="import_", cascade="all, delete-orphan"
    )


class CsvImportRow(db.Model, TimestampMixin):
    __tablename__ = "csv_import_rows"

    id = db.Column(db.Integer, primary_key=True)
    import_id = db.Column(db.Integer, db.ForeignKey("csv_imports.id"), nullable=False, index=True)
    row_number = db.Column(db.Integer, nullable=False)
    payload = db.Column(db.Text, nullable=False)
    errors = db.Column(db.Text)
    warnings = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False)
    created_college_id = db.Column(db.Integer, db.ForeignKey("colleges.id"))

    import_ = db.relationship("CsvImport", back_populates="rows")


class AuditLog(db.Model, TimestampMixin):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    action = db.Column(db.String(60), nullable=False, index=True)
    entity_type = db.Column(db.String(60))
    entity_id = db.Column(db.String(60))
    detail = db.Column(db.Text)
    ip = db.Column(db.String(60))


class RateLimitBucket(db.Model, TimestampMixin):
    __tablename__ = "rate_limit_buckets"

    id = db.Column(db.Integer, primary_key=True)
    bucket_key = db.Column(db.String(255), nullable=False, index=True)
    window_start = db.Column(db.DateTime, nullable=False)
    hits = db.Column(db.Integer, default=0, nullable=False)


class StudentRecord(db.Model, TimestampMixin):
    __tablename__ = "student_records"

    id = db.Column(db.Integer, primary_key=True)
    registration_no = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name_en = db.Column(db.String(160), nullable=False)
    name_hi = db.Column(db.String(160))
    college_id = db.Column(db.Integer, db.ForeignKey("colleges.id"), index=True)
    course = db.Column(db.String(160))
    email = db.Column(db.String(255))
    phone = db.Column(db.String(20))


class Setting(db.Model, TimestampMixin):
    __tablename__ = "settings"

    key = db.Column(db.String(120), primary_key=True)
    value = db.Column(db.Text)


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)
