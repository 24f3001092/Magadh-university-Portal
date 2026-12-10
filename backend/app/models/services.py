import json

from app.extensions import db
from app.models.user import TimestampMixin

APPLICATION_STATES = (
    "Draft",
    "Submitted",
    "Payment pending",
    "Paid",
    "College verification",
    "University review",
    "Returned for correction",
    "Approved",
    "Ready",
    "Dispatched",
    "Closed",
    "Rejected",
)

TRANSITIONS = {
    "Draft": {"Submitted"},
    "Submitted": {"Payment pending", "College verification", "University review"},
    "Payment pending": {"Paid", "Closed"},
    "Paid": {"College verification", "University review"},
    "College verification": {"University review", "Returned for correction"},
    "University review": {"Approved", "Rejected", "Returned for correction"},
    "Returned for correction": {"Submitted"},
    "Approved": {"Ready", "Closed"},
    "Ready": {"Dispatched"},
    "Dispatched": {"Closed"},
    "Rejected": {"Closed"},
    "Closed": set(),
}

RESTRICTED_GRIEVANCE_CATEGORIES = ("anti_ragging", "sexual_harassment")
GRIEVANCE_STATUSES = ("open", "in_progress", "resolved", "closed")


def can_transition(current: str, nxt: str) -> bool:
    return nxt in TRANSITIONS.get(current, set())


def service_steps_for(service) -> list[str]:
    try:
        steps = json.loads(service.approval_steps or "[]")
    except (TypeError, ValueError):
        return []
    return steps


class ServiceDef(db.Model, TimestampMixin):
    __tablename__ = "service_defs"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), unique=True, nullable=False, index=True)
    name_en = db.Column(db.String(200), nullable=False)
    name_hi = db.Column(db.String(200))
    category = db.Column(db.String(40), default="student", index=True)
    fields = db.Column(db.Text, default="[]", nullable=False)
    required_documents = db.Column(db.Text, default="[]", nullable=False)
    fee_minor = db.Column(db.Integer, default=0, nullable=False)
    fee_head = db.Column(db.String(80), default="university", nullable=False)
    approval_steps = db.Column(db.Text, default='["university"]', nullable=False)
    output_document = db.Column(db.String(200))
    processing_days = db.Column(db.Integer, default=15)
    is_active = db.Column(db.Boolean, default=True, nullable=False)


class ServiceApplication(db.Model, TimestampMixin):
    __tablename__ = "service_applications"

    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(db.Integer, db.ForeignKey("service_defs.id"), nullable=False, index=True)
    student_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    college_id = db.Column(db.Integer, db.ForeignKey("colleges.id"), index=True)
    institution_applicant_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    fields = db.Column(db.Text, default="{}", nullable=False)
    state = db.Column(db.String(40), default="Draft", nullable=False, index=True)
    return_note = db.Column(db.Text)

    service = db.relationship("ServiceDef")
    events = db.relationship(
        "ApplicationEvent", back_populates="application", cascade="all, delete-orphan"
    )
    documents = db.relationship(
        "ApplicationDocument", back_populates="application", cascade="all, delete-orphan"
    )


class ApplicationEvent(db.Model, TimestampMixin):
    __tablename__ = "application_events"

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(
        db.Integer, db.ForeignKey("service_applications.id"), nullable=False, index=True
    )
    actor_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    from_state = db.Column(db.String(40))
    to_state = db.Column(db.String(40))
    note = db.Column(db.Text)

    application = db.relationship("ServiceApplication", back_populates="events")


class ApplicationDocument(db.Model, TimestampMixin):
    __tablename__ = "application_documents"

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(
        db.Integer, db.ForeignKey("service_applications.id"), nullable=False, index=True
    )
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False)
    content_type = db.Column(db.String(100))
    size_bytes = db.Column(db.Integer)

    application = db.relationship("ServiceApplication", back_populates="documents")


class Payment(db.Model, TimestampMixin):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(
        db.Integer, db.ForeignKey("service_applications.id"), nullable=False, index=True
    )
    fee_head = db.Column(db.String(80), nullable=False)
    receiving_account = db.Column(db.String(80), default="university", nullable=False)
    amount_minor = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(3), default="INR", nullable=False)
    gateway = db.Column(db.String(40), default="mock", nullable=False)
    gateway_txn_id = db.Column(db.String(120), unique=True, nullable=False)
    status = db.Column(db.String(20), default="created", nullable=False, index=True)
    application = db.relationship("ServiceApplication")
    receipt = db.relationship("Receipt", back_populates="payment", uselist=False)


class Receipt(db.Model, TimestampMixin):
    __tablename__ = "receipts"

    id = db.Column(db.Integer, primary_key=True)
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id"), nullable=False, index=True)
    number = db.Column(db.String(40), unique=True, nullable=False)
    verify_token = db.Column(db.String(64), unique=True, nullable=False)

    payment = db.relationship("Payment", back_populates="receipt")


class Grievance(db.Model, TimestampMixin):
    __tablename__ = "grievances"

    id = db.Column(db.Integer, primary_key=True)
    ticket_no = db.Column(db.String(30), unique=True, nullable=False)
    category = db.Column(db.String(40), nullable=False, index=True)
    college_id = db.Column(db.Integer, db.ForeignKey("colleges.id"), index=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    subject = db.Column(db.String(255), nullable=False)
    detail = db.Column(db.Text)
    status = db.Column(db.String(20), default="open", nullable=False, index=True)
    assignee_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    deadline = db.Column(db.DateTime)
    escalated = db.Column(db.Boolean, default=False, nullable=False)
    restricted = db.Column(db.Boolean, default=False, nullable=False, index=True)
