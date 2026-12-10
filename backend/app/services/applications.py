import uuid

from app.extensions import db
from app.models.services import APPLICATION_STATES, ApplicationEvent, Receipt
from app.models.services import can_transition


class InvalidTransition(Exception):
    pass


def change_state(application, to_state: str, actor_user_id=None, note=None, commit=True):
    if to_state not in APPLICATION_STATES:
        raise InvalidTransition(f"Unknown state '{to_state}'.")
    if not can_transition(application.state, to_state):
        raise InvalidTransition(f"Cannot move from '{application.state}' to '{to_state}'.")
    event = ApplicationEvent(
        application_id=application.id,
        actor_user_id=actor_user_id,
        from_state=application.state,
        to_state=to_state,
        note=note,
    )
    db.session.add(event)
    application.state = to_state
    if commit:
        db.session.commit()


def issue_receipt(payment) -> Receipt:
    if payment.receipt is not None:
        return payment.receipt
    year = payment.created_at.year if payment.created_at else 2026
    count = db.session.query(Receipt.id).count() + 1
    receipt = Receipt(
        payment_id=payment.id,
        number=f"MU/{year}/{count:06d}",
        verify_token=uuid.uuid4().hex,
    )
    db.session.add(receipt)
    db.session.flush()
    return receipt
