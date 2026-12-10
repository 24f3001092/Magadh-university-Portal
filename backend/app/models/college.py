from app.extensions import db
from app.models.user import TimestampMixin

COLLEGE_TYPES = (
    "constituent",
    "affiliated",
    "minority",
    "new_government_degree",
    "bed",
    "law",
    "vocational",
)


class College(db.Model, TimestampMixin):
    __tablename__ = "colleges"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(160), unique=True, nullable=False, index=True)
    name_en = db.Column(db.String(255), nullable=False, index=True)
    name_hi = db.Column(db.String(255))
    code = db.Column(db.String(30), index=True)
    type = db.Column(db.String(40), nullable=False, index=True)
    district = db.Column(db.String(80), index=True)
    block = db.Column(db.String(80), index=True)
    address = db.Column(db.Text)
    temporary_campus = db.Column(db.Boolean, default=False, nullable=False)
    campus_address = db.Column(db.Text)
    principal_name = db.Column(db.String(160), index=True)
    principal_email = db.Column(db.String(255))
    principal_phone = db.Column(db.String(20))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(255))
    website = db.Column(db.String(255))
    established_year = db.Column(db.Integer)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    verified = db.Column(db.Boolean, default=False, nullable=False, index=True)
    created_by_import_id = db.Column(
        db.Integer, db.ForeignKey("csv_imports.id", use_alter=True)
    )
    created_by_user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", use_alter=True)
    )

    users = db.relationship(
        "User",
        back_populates="college",
        foreign_keys="User.college_id",
        cascade="all, delete-orphan",
    )
    courses = db.relationship(
        "CollegeCourse", back_populates="college", cascade="all, delete-orphan"
    )

    def public_contact_fields(self):
        if not self.verified:
            return {}
        return {
            "phone": self.phone,
            "email": self.email,
            "principal_email": self.principal_email,
            "principal_phone": self.principal_phone,
        }


class CollegeCourse(db.Model, TimestampMixin):
    __tablename__ = "college_courses"

    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey("colleges.id"), nullable=False, index=True)
    name_en = db.Column(db.String(160), nullable=False)
    name_hi = db.Column(db.String(160))
    level = db.Column(db.String(40))
    seats = db.Column(db.Integer)
    vacancies = db.Column(db.Integer)

    college = db.relationship("College", back_populates="courses")
