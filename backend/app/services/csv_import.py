import csv
import io
import json
import re
import unicodedata

from app.extensions import db
from app.models.college import College, CollegeCourse
from app.models.importing import CsvImport, CsvImportRow

from .validation import validate_college_row


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode()
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return value or "college"


def unique_slug(base: str) -> str:
    slug = base
    n = 2
    while db.session.query(College.id).filter(College.slug == slug).scalar() is not None:
        slug = f"{base}-{n}"
        n += 1
    return slug


def _clean_row(raw: dict) -> dict:
    return {
        (k or "").strip(): (v or "").strip() if isinstance(v, str) else (v or "")
        for k, v in raw.items()
    }


def preview_import(filename: str, stream, uploader_id: int | None) -> CsvImport:
    text = stream.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    reader.fieldnames = [f.strip() for f in (reader.fieldnames or [])]

    seen_codes: set[str] = set()
    seen_names: set[str] = set()
    principals: dict[str, list[int]] = {}
    phones: dict[str, list[int]] = {}

    import_obj = CsvImport(filename=filename, uploaded_by_user_id=uploader_id, status="previewed")
    db.session.add(import_obj)
    db.session.flush()

    row_number = 1
    for raw in reader:
        row_number += 1
        row = _clean_row(raw)
        if not any(row.values()):
            continue
        errors, warnings = validate_college_row(row)

        code = (row.get("code") or "").strip().lower()
        name_key = (row.get("name_en") or "").strip().lower()
        duplicates: list[str] = []
        if code and code in seen_codes:
            duplicates.append("code repeated in this file")
        if name_key and name_key in seen_names:
            duplicates.append("name repeated in this file")
        existing = None
        if code:
            existing = db.session.query(College).filter(db.func.lower(College.code) == code).first()
        if existing is None and name_key:
            existing = (
                db.session.query(College)
                .filter(db.func.lower(College.name_en) == name_key)
                .first()
            )
        if existing is not None:
            duplicates.append(f"already exists in the database (id {existing.id})")

        status = "error" if errors else ("duplicate" if duplicates else "ok")
        principal = (row.get("principal_name") or "").strip().lower()
        phone = (row.get("phone") or "").strip() or (row.get("principal_phone") or "").strip()
        if principal:
            principals.setdefault(principal, []).append(row_number)
        if phone:
            phones.setdefault(phone, []).append(row_number)

        db.session.add(
            CsvImportRow(
                import_id=import_obj.id,
                row_number=row_number,
                payload=json.dumps(row, ensure_ascii=False),
                errors=json.dumps(errors, ensure_ascii=False) if errors else None,
                warnings=json.dumps(warnings + [f"duplicate: {d}" for d in duplicates], ensure_ascii=False)
                if (warnings or duplicates)
                else None,
                status=status,
            )
        )

        if code:
            seen_codes.add(code)
        if name_key:
            seen_names.add(name_key)

    import_obj.row_count = row_number - 1
    import_obj.error_count = sum(1 for r in import_obj.rows if r.status == "error")
    import_obj.duplicate_count = sum(1 for r in import_obj.rows if r.status == "duplicate")

    shared_principal_warnings = sum(max(0, len(rows) - 1) for rows in principals.values())
    shared_phone_warnings = sum(max(0, len(rows) - 1) for rows in phones.values())
    import_obj.warning_count = shared_principal_warnings + shared_phone_warnings
    db.session.commit()
    return import_obj


def commit_import(import_obj: CsvImport, actor_id: int | None) -> int:
    if import_obj.status != "previewed":
        raise ValueError(f"Import is {import_obj.status}, not previewed.")
    created = 0
    for row in import_obj.rows:
        if row.status != "ok":
            continue
        data = json.loads(row.payload)
        college = College(
            slug=unique_slug(slugify(data.get("name_en") or "college")),
            name_en=data.get("name_en"),
            name_hi=data.get("name_hi") or None,
            code=data.get("code") or None,
            type=(data.get("type") or "").strip().lower().replace(" ", "_").replace("-", "_"),
            district=data.get("district") or None,
            block=data.get("block") or None,
            address=data.get("address") or None,
            principal_name=data.get("principal_name") or None,
            principal_email=data.get("principal_email") or None,
            principal_phone=data.get("principal_phone") or None,
            phone=data.get("phone") or None,
            email=data.get("email") or None,
            website=data.get("website") or None,
            established_year=int(data["established_year"]) if (data.get("established_year") or "").isdigit() else None,
            verified=False,
            created_by_import_id=import_obj.id,
            created_by_user_id=actor_id,
        )
        db.session.add(college)
        db.session.flush()
        row.created_college_id = college.id
        created += 1
    import_obj.status = "committed"
    db.session.commit()
    return created


def rollback_import(import_obj: CsvImport, actor_id: int | None) -> int:
    if import_obj.status != "committed":
        raise ValueError(f"Import is {import_obj.status}, not committed.")
    removed = 0
    for row in import_obj.rows:
        if row.created_college_id:
            college = db.session.get(College, row.created_college_id)
            if college is not None:
                db.session.query(CollegeCourse).filter(
                    CollegeCourse.college_id == college.id
                ).delete()
                db.session.delete(college)
                row.created_college_id = None
                removed += 1
    import_obj.status = "rolled_back"
    db.session.commit()
    return removed
