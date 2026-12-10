import datetime as dt

from app.extensions import db
from app.models.user import TimestampMixin


def _utcnow():
    return dt.datetime.now(dt.timezone.utc)

PAGE_STATUSES = ("draft", "submitted", "approved", "returned", "published")


class ContentPage(db.Model, TimestampMixin):
    __tablename__ = "content_pages"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(160), unique=True, nullable=False, index=True)
    title_en = db.Column(db.String(255), nullable=False)
    title_hi = db.Column(db.String(255))
    body_en = db.Column(db.Text)
    body_hi = db.Column(db.Text)
    status = db.Column(db.String(20), default="draft", nullable=False, index=True)
    current_version = db.Column(db.Integer, default=1, nullable=False)
    updated_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    versions = db.relationship(
        "ContentPageVersion", back_populates="page", cascade="all, delete-orphan"
    )


class ContentPageVersion(db.Model, TimestampMixin):
    __tablename__ = "content_page_versions"

    id = db.Column(db.Integer, primary_key=True)
    page_id = db.Column(db.Integer, db.ForeignKey("content_pages.id"), nullable=False, index=True)
    version = db.Column(db.Integer, nullable=False)
    title_en = db.Column(db.String(255))
    title_hi = db.Column(db.String(255))
    body_en = db.Column(db.Text)
    body_hi = db.Column(db.Text)
    status = db.Column(db.String(20))
    changed_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    change_note = db.Column(db.String(255))

    page = db.relationship("ContentPage", back_populates="versions")


class Notice(db.Model, TimestampMixin):
    __tablename__ = "notices"

    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey("colleges.id"), index=True)
    title_en = db.Column(db.String(255), nullable=False)
    title_hi = db.Column(db.String(255))
    body_en = db.Column(db.Text)
    body_hi = db.Column(db.Text)
    category = db.Column(db.String(40), index=True)
    publish_at = db.Column(db.DateTime, default=_utcnow)
    expiry_at = db.Column(db.DateTime)
    status = db.Column(db.String(20), default="published", nullable=False)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
