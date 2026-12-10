from flask import jsonify, request
from sqlalchemy import func, or_

from app.api.v1 import api_bp
from app.extensions import db
from app.models.college import College, CollegeCourse


def college_to_dict(college: College, detail: bool = False):
    data = {
        "id": college.id,
        "slug": college.slug,
        "name_en": college.name_en,
        "name_hi": college.name_hi,
        "code": college.code,
        "type": college.type,
        "district": college.district,
        "block": college.block,
        "verified": college.verified,
        "temporary_campus": college.temporary_campus,
    }
    if detail:
        data.update(
            address=college.address,
            campus_address=college.campus_address,
            established_year=college.established_year,
            website=college.website,
            latitude=college.latitude,
            longitude=college.longitude,
            courses=[
                {
                    "name_en": c.name_en,
                    "name_hi": c.name_hi,
                    "level": c.level,
                    "seats": c.seats,
                    "vacancies": c.vacancies,
                }
                for c in college.courses
            ],
            **college.public_contact_fields(),
        )
    return data


@api_bp.get("/colleges")
def list_colleges():
    query = db.session.query(College)
    search = (request.args.get("q") or "").strip()
    if search:
        like = f"%{search.lower()}%"
        query = query.filter(
            or_(
                func.lower(College.name_en).like(like),
                func.lower(College.name_hi).like(like),
                func.lower(College.code).like(like),
                func.lower(College.principal_name).like(like),
            )
        )
    for field in ("type", "district", "block"):
        value = (request.args.get(field) or "").strip()
        if value:
            query = query.filter(getattr(College, field) == value)
    course = (request.args.get("course") or "").strip()
    if course:
        query = (
            query.join(CollegeCourse, CollegeCourse.college_id == College.id)
            .filter(func.lower(CollegeCourse.name_en).like(f"%{course.lower()}%"))
            .distinct()
        )
    colleges = query.order_by(College.name_en).limit(200).all()
    return jsonify(count=len(colleges), colleges=[college_to_dict(c) for c in colleges])


@api_bp.get("/colleges/<slug>")
def college_detail(slug):
    college = db.session.query(College).filter(College.slug == slug).first()
    if college is None:
        return jsonify(error="College not found."), 404
    return jsonify(college=college_to_dict(college, detail=True))
