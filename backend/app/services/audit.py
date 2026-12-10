from flask import g, request

from app.models.importing import AuditLog
from app.extensions import db


def log(action: str, entity_type: str | None = None, entity_id=None, detail: dict | None = None):
    import json

    actor = getattr(g, "current_user", None)
    entry = AuditLog(
        actor_user_id=actor.id if actor else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        detail=json.dumps(detail, ensure_ascii=False, default=str) if detail else None,
        ip=request.remote_addr if request else None,
    )
    db.session.add(entry)
    db.session.commit()
