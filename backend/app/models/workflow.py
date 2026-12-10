import json

from app.extensions import db
from app.models.user import TimestampMixin


class CollegeProfileDraft(db.Model, TimestampMixin):
    __tablename__ = "college_profile_drafts"

    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey("colleges.id"), nullable=False, index=True)
    payload = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="draft", nullable=False, index=True)
    version = db.Column(db.Integer, nullable=False)
    submitted_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    reviewed_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    review_note = db.Column(db.Text)


class CollegeProfileVersion(db.Model, TimestampMixin):
    __tablename__ = "college_profile_versions"

    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey("colleges.id"), nullable=False, index=True)
    version = db.Column(db.Integer, nullable=False)
    payload = db.Column(db.Text, nullable=False)
    source_draft_id = db.Column(db.Integer)
    published_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
