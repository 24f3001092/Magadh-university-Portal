import os
import uuid

from flask import current_app

ALLOWED_DOC_TYPES = {"application/pdf", "image/jpeg", "image/png"}
MAX_DOC_BYTES = 5 * 1024 * 1024


def upload_dir() -> str:
    path = current_app.config.get("UPLOAD_DIR") or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "uploads"
    )
    os.makedirs(path, exist_ok=True)
    return path


def malware_scan_hook(stored_path: str) -> bool:
    """Hook where an antivirus scanner (e.g. ClamAV) would run. Returns True when clean.

    Prototype stub: no scanner configured, so files pass. Replace with a real
    scanner call before production.
    """
    return True


def save_document(stream, original_filename: str, content_type: str) -> dict:
    if content_type not in ALLOWED_DOC_TYPES:
        raise ValueError("Only PDF, JPEG or PNG documents are accepted.")
    data = stream.read(MAX_DOC_BYTES + 1)
    if len(data) > MAX_DOC_BYTES:
        raise ValueError("Document exceeds the 5 MB size limit.")
    stored = f"{uuid.uuid4().hex}{os.path.splitext(original_filename or 'doc')[1][:10]}"

    import io

    from .storage import get_storage

    scan_stream = io.BytesIO(data)
    result = get_storage().save(scan_stream, stored)
    scan_stream.seek(0)
    if not malware_scan_hook(stored):
        get_storage().delete(result["key"])
        raise ValueError("Document failed the malware scan.")
    return {"stored_filename": result["key"], "content_type": content_type, "size_bytes": len(data)}
