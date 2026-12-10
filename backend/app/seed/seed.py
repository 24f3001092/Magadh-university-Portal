"""Seed the database with fictional demo data.

Run from the backend directory:
    python -m app.seed.seed
"""
import datetime as dt

from app import create_app, db
from app.models.college import College, CollegeCourse
from app.models.content import Notice
from app.models.importing import StudentRecord
from app.models.services import ServiceDef
from app.models.user import User
from app.services.security import hash_password

DEV_PASSWORD = "ChangeMe#2024"
DEV_2FA_SECRETS = {
    "super_admin": "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP",
    "university_admin": "KRSXG5CTMVRXEZLUKRSXG5CTMVRXEZLU",
    "exam_controller": "MFRGGZDFMZTWQ2LKMFRGGZDFMZTWQ2LK",
    "finance_officer": "NBSWY3DPFQQFO33SNBSWY3DPFQQFO33S",
}

COLLEGES = [
    {
        "name_en": "Nalanda Valley College",
        "name_hi": "नालंदा वैली कॉलेज",
        "code": "MU-NC-001",
        "type": "constituent",
        "district": "Nalanda",
        "block": "Silao",
        "address": "Station Road, Silao, Nalanda, Bihar 803117",
        "principal_name": "Dr. Sunita Prasad",
        "principal_email": "principal.sunita@example.edu.in",
        "principal_phone": "+91 9000000001",
        "phone": "+91 9000000002",
        "email": "office@nalandavalley.example.edu.in",
        "website": "https://nalanda-valley.example.edu.in",
        "established_year": 1958,
        "verified": True,
        "latitude": 25.125,
        "longitude": 85.42,
        "courses": [
            ("B.A. History", "Undergraduate", 120, 12),
            ("B.Sc. Physics", "Undergraduate", 60, 4),
            ("M.A. History", "Postgraduate", 40, 0),
        ],
    },
    {
        "name_en": "Bodh Gaya Law College",
        "name_hi": "बोधगया विधि महाविद्यालय",
        "code": "MU-LC-002",
        "type": "law",
        "district": "Gaya",
        "block": "Bodh Gaya",
        "address": "Dharmashala Road, Bodh Gaya, Bihar 824231",
        "principal_name": "Prof. Ramesh Kumar",
        "principal_email": "principal.ramesh@example.edu.in",
        "principal_phone": "+91 9000000003",
        "phone": "+91 9000000004",
        "email": "office@bg-law.example.edu.in",
        "website": "https://bg-law.example.edu.in",
        "established_year": 1975,
        "verified": True,
        "courses": [("B.A. LL.B.", "Integrated", 100, 8)],
    },
    {
        "name_en": "Atri Degree College",
        "code": "MU-GY-011",
        "type": "new_government_degree",
        "district": "Gaya",
        "block": "Atri",
        "address": "Atri Block Headquarters, Gaya, Bihar 823003",
        "temporary_campus": True,
        "campus_address": "Block Resource Centre Building, Atri (temporary campus)",
        "principal_name": "Dr. Anil Bharti",
        "phone": "+91 9000000011",
        "email": "atri@example.edu.in",
        "verified": False,
        "courses": [("B.A.", "Undergraduate", 120, 120)],
    },
    {
        "name_en": "Banke Bazar Degree College",
        "code": "MU-GY-012",
        "type": "new_government_degree",
        "district": "Gaya",
        "block": "Banke Bazar",
        "address": "Banke Bazar Block Headquarters, Gaya, Bihar 824207",
        "temporary_campus": True,
        "campus_address": "Community Hall Campus, Banke Bazar (temporary campus)",
        "principal_name": "Prof. Meena Kumari",
        "phone": "+91 9000000012",
        "email": "bankebazar@example.edu.in",
        "verified": False,
        "courses": [("B.A.", "Undergraduate", 120, 120), ("B.Sc.", "Undergraduate", 60, 60)],
    },
    {
        "name_en": "Dumaria Degree College",
        "code": "MU-GY-013",
        "type": "new_government_degree",
        "district": "Gaya",
        "block": "Dumaria",
        "address": "Dumaria Block Headquarters, Gaya, Bihar 824206",
        "temporary_campus": True,
        "campus_address": "Block Education Office Campus, Dumaria (temporary campus)",
        "principal_name": "Dr. Sanjay Paswan",
        "phone": "+91 9000000013",
        "verified": False,
        "courses": [("B.A.", "Undergraduate", 120, 120)],
    },
    {
        "name_en": "Konch Degree College",
        "code": "MU-GY-014",
        "type": "new_government_degree",
        "district": "Gaya",
        "block": "Konch",
        "address": "Konch Block Headquarters, Gaya, Bihar 824210",
        "temporary_campus": True,
        "campus_address": "Old Middle School Building, Konch (temporary campus)",
        "principal_name": "Prof. Usha Devi",
        "phone": "+91 9000000014",
        "verified": False,
        "courses": [("B.A.", "Undergraduate", 120, 120)],
    },
    {
        "name_en": "Mohanpur Degree College",
        "code": "MU-GY-015",
        "type": "new_government_degree",
        "district": "Gaya",
        "block": "Mohanpur",
        "address": "Mohanpur Block Headquarters, Gaya, Bihar 824207",
        "temporary_campus": True,
        "campus_address": "Panchayat Bhavan Campus, Mohanpur (temporary campus)",
        "principal_name": "Dr. Vijay Sharma",
        "phone": "+91 9000000015",
        "verified": False,
        "courses": [("B.A.", "Undergraduate", 120, 120), ("B.Ed.", "Undergraduate", 50, 50)],
    },
    {
        "name_en": "Mohra Degree College",
        "code": "MU-GY-016",
        "type": "new_government_degree",
        "district": "Gaya",
        "block": "Mohra",
        "address": "Mohra Block Headquarters, Gaya, Bihar 824120",
        "temporary_campus": True,
        "campus_address": "ITI Building Campus, Mohra (temporary campus)",
        "principal_name": "Prof. Kavita Sinha",
        "phone": "+91 9000000016",
        "verified": False,
        "courses": [("B.A.", "Undergraduate", 120, 120)],
    },
    {
        "name_en": "Neemchak Bathani Degree College",
        "code": "MU-GY-017",
        "type": "new_government_degree",
        "district": "Gaya",
        "block": "Neemchak Bathani",
        "address": "Neemchak Bathani Block Headquarters, Gaya, Bihar 824233",
        "temporary_campus": True,
        "campus_address": "High School Annexe, Neemchak Bathani (temporary campus)",
        "principal_name": "Dr. Prakash Jha",
        "phone": "+91 9000000017",
        "verified": False,
        "courses": [("B.A.", "Undergraduate", 120, 120), ("B.Sc.", "Undergraduate", 60, 60)],
    },
    {
        "name_en": "Sherghati Minority Women's College",
        "code": "MU-MC-003",
        "type": "minority",
        "district": "Gaya",
        "block": "Sherghati",
        "address": "Mohanpur Road, Sherghati, Gaya, Bihar 824211",
        "principal_name": "Dr. Naseem Akhtar",
        "phone": "+91 9000000021",
        "email": "sherghati-wc@example.edu.in",
        "verified": False,
        "courses": [("B.A.", "Undergraduate", 180, 24)],
    },
    {
        "name_en": "Arwal College of Vocational Studies",
        "code": "MU-VC-004",
        "type": "vocational",
        "district": "Arwal",
        "block": "Arwal",
        "address": "NH-139, Arwal, Bihar 804401",
        "principal_name": "Dr. Deepak Ranjan",
        "phone": "+91 9000000031",
        "email": "arwal-voc@example.edu.in",
        "verified": False,
        "courses": [("B.Voc. Retail Management", "Undergraduate", 50, 10)],
    },
    {
        "name_en": "Jehanabad B.Ed. College",
        "code": "MU-BE-005",
        "type": "bed",
        "district": "Jehanabad",
        "block": "Jehanabad",
        "address": "Kako Road, Jehanabad, Bihar 804408",
        "principal_name": "Prof. Shabnam Ara",
        "phone": "+91 9000000041",
        "email": "jehanabad-bed@example.edu.in",
        "verified": False,
        "courses": [("B.Ed.", "Undergraduate", 100, 6)],
    },
    {
        "name_en": "Aurangabad Teachers' Training College",
        "code": "MU-BE-006",
        "type": "bed",
        "district": "Aurangabad",
        "block": "Aurangabad",
        "address": "BSIDC Road, Aurangabad, Bihar 824101",
        "principal_name": "Dr. Manoj Tiwari",
        "phone": "+91 9000000051",
        "email": "aurangabad-bed@example.edu.in",
        "verified": False,
        "courses": [("B.Ed.", "Undergraduate", 100, 12)],
    },
    {
        "name_en": "Nawada Valley Affiliated College",
        "code": "MU-AF-007",
        "type": "affiliated",
        "district": "Nawada",
        "block": "Nawada",
        "address": "Hisua Road, Nawada, Bihar 805110",
        "principal_name": "Prof. Ashok Prasad",
        "phone": "+91 9000000061",
        "email": "nawada-valley@example.edu.in",
        "verified": False,
        "courses": [("B.A.", "Undergraduate", 240, 30), ("B.Com.", "Undergraduate", 120, 18)],
    },
    {
        "name_en": "Nawada Law College",
        "code": "MU-LC-008",
        "type": "law",
        "district": "Nawada",
        "block": "Warsaliganj",
        "address": "NH-20, Warsaliganj, Nawada, Bihar 805104",
        "principal_name": "Dr. Rekha Bharti",
        "phone": "+91 9000000071",
        "verified": False,
        "courses": [("LL.B.", "Undergraduate", 80, 9)],
    },
]

STUDENTS = [
    ("MU-REG-2023-0001", "Aarti Kumari", "आरती कुमारी", "MU-NC-001", "B.A. History", "aarti.kumari@example.edu.in", "+91 9111110001"),
    ("MU-REG-2023-0002", "Rohit Kumar", "रोहित कुमार", "MU-LC-002", "B.A. LL.B.", "rohit.kumar@example.edu.in", "+91 9111110002"),
    ("MU-REG-2024-0003", "Pooja Devi", "पूजा देवी", "MU-GY-011", "B.A.", "pooja.devi@example.edu.in", "+91 9111110003"),
]

SERVICES = [
    ("migration-certificate", "Migration Certificate", "प्रवासन प्रमाणपत्र", "student", 50000, "university", ["university"], "Migration certificate PDF", 15,
     [{"key": "purpose", "label_en": "Purpose", "type": "text", "required": True}],
     ["Last marksheet copy"]),
    ("marksheet", "Marksheet", "अंकसूची", "student", 30000, "university", ["university"], "Marksheet PDF", 15,
     [{"key": "session", "label_en": "Exam session", "type": "text", "required": True}],
     []),
    ("marksheet-correction-slip", "Marksheet Correction Slip", "अंकसूची संशोधन परचा", "student", 20000, "university", ["college", "university"], "Correction slip", 20,
     [{"key": "correction_detail", "label_en": "What needs correcting", "type": "text", "required": True}],
     ["Original marksheet copy"]),
    ("new-registration-new-student", "New Registration (new student)", "नए छात्र पंजीकरण", "student", 100000, "university", ["college", "university"], "Registration certificate", 20,
     [{"key": "course", "label_en": "Course", "type": "text", "required": True}],
     ["Admission receipt", "Photo"]),
    ("new-registration-old-student", "New Registration (old student)", "पुराने छात्र पंजीकरण", "student", 100000, "university", ["college", "university"], "Registration certificate", 20,
     [{"key": "previous_registration_no", "label_en": "Previous registration no.", "type": "text", "required": True}],
     []),
    ("registration-correction", "Registration Correction", "पंजीकरण संशोधन", "student", 20000, "university", ["college", "university"], "Corrected registration certificate", 15,
     [{"key": "correction_detail", "label_en": "What needs correcting", "type": "text", "required": True}],
     ["Registration certificate copy"]),
    ("duplicate-marksheet", "Duplicate Marksheet", "प्रति अंकसूची", "student", 50000, "university", ["university"], "Duplicate marksheet PDF", 20,
     [{"key": "session", "label_en": "Exam session", "type": "text", "required": True},
      {"key": "reason", "label_en": "Reason", "type": "text", "required": True}],
     ["FIR/affidavit copy (if lost)"]),
    ("duplicate-registration-certificate", "Duplicate Registration Certificate", "प्रति पंजीकरण प्रमाणपत्र", "student", 50000, "university", ["university"], "Duplicate registration certificate", 20,
     [{"key": "reason", "label_en": "Reason", "type": "text", "required": True}],
     []),
    ("degree-certificate", "Degree Certificate", "उपाधि प्रमाणपत्र", "student", 100000, "university", ["university"], "Degree certificate", 30,
     [{"key": "convocation_year", "label_en": "Convocation year", "type": "number", "required": True}],
     ["Final marksheet copy"]),
    ("provisional-degree-certificate", "Provisional Degree Certificate", "अंतरिम उपाधि प्रमाणपत्र", "student", 50000, "university", ["university"], "Provisional degree PDF", 10,
     [],
     []),
    ("transcript-of-marks", "Transcript of Marks", "अंक विवरणी", "student", 100000, "university", ["university"], "Transcript PDF", 25,
     [],
     ["All marksheets copies"]),
    ("phd-payments", "Ph.D. payments", "पीएच.डी. भुगतान", "student", 500000, "university", ["university"], None, 5,
     [{"key": "purpose", "label_en": "Purpose (course work / fee)", "type": "text", "required": True}],
     []),
    ("med-exam-fee", "M.Ed. examination fee", "एम.एड. परीक्षा शुल्क", "student", 150000, "university", ["college", "university"], None, 5,
     [{"key": "session", "label_en": "Session", "type": "text", "required": True}],
     []),
    ("bpharm-exam-fee", "B.Pharm examination fee", "बी.फार्म परीक्षा शुल्क", "student", 150000, "university", ["college", "university"], None, 5,
     [{"key": "session", "label_en": "Session", "type": "text", "required": True}],
     []),
    ("other-exam-payments", "Other examination and purpose payments", "अन्य परीक्षा एवं उद्देश्य भुगतान", "student", 10000, "university", ["university"], None, 5,
     [{"key": "purpose", "label_en": "Purpose", "type": "text", "required": True}],
     []),
    ("certificate-verification", "Certificate verification", "प्रमाणपत्र सत्यापन", "student", 20000, "university", ["university"], "Verification report", 10,
     [{"key": "certificate_number", "label_en": "Certificate number", "type": "text", "required": True}],
     ["Certificate copy"]),
    ("college-noc-affiliation", "College NOC / affiliation application", "महाविद्यालय एनओसी / संबद्धता आवेदन", "institution", 1000000, "university", ["university"], "NOC letter", 45,
     [{"key": "request_detail", "label_en": "Request details", "type": "text", "required": True},
      {"key": "contact_email", "label_en": "Contact email", "type": "email", "required": True},
      {"key": "contact_phone", "label_en": "Contact phone", "type": "phone", "required": True}],
     ["College prospectus", "Trust/society documents"]),
]

TENDERS = [
    ("Supply of furniture for university departments", "विश्वविद्यालय विभागों हेतु फर्नीचर आपूर्ति",
     "Sealed tenders invited for supply of furniture. Prototype sample entry.",
     "विश्वविद्यालय विभागों हेतु फर्नीचर आपूर्ति हेतु निविदाएँ आमंत्रित। (प्रोटोटाइप)",
     30),
]


def slugify(value: str) -> str:
    import re
    import unicodedata

    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()


def run(app=None):
    app = app or create_app()
    with app.app_context():
        if db.session.query(College).count() > 0:
            print("Database already seeded; skipping. Drop the database to re-seed.")
            return
        colleges_by_code = {}
        for spec in COLLEGES:
            college = College(
                slug=slugify(spec["name_en"]),
                name_en=spec["name_en"],
                name_hi=spec.get("name_hi"),
                code=spec["code"],
                type=spec["type"],
                district=spec["district"],
                block=spec["block"],
                address=spec["address"],
                temporary_campus=spec.get("temporary_campus", False),
                campus_address=spec.get("campus_address"),
                principal_name=spec.get("principal_name"),
                principal_email=spec.get("principal_email"),
                principal_phone=spec.get("principal_phone"),
                phone=spec.get("phone"),
                email=spec.get("email"),
                website=spec.get("website"),
                established_year=spec.get("established_year"),
                verified=spec.get("verified", False),
                latitude=spec.get("latitude"),
                longitude=spec.get("longitude"),
            )
            db.session.add(college)
            db.session.flush()
            colleges_by_code[spec["code"]] = college
            for course_name, level, seats, vacancies in spec.get("courses", []):
                db.session.add(
                    CollegeCourse(
                        college_id=college.id,
                        name_en=course_name,
                        level=level,
                        seats=seats,
                        vacancies=vacancies,
                    )
                )

        for reg_no, name_en, name_hi, code, course, email, phone in STUDENTS:
            db.session.add(
                StudentRecord(
                    registration_no=reg_no,
                    name_en=name_en,
                    name_hi=name_hi,
                    college_id=colleges_by_code[code].id,
                    course=course,
                    email=email,
                    phone=phone,
                )
            )

        staff_accounts = [
            ("Dr. Vikram Singh", "superadmin@mu-portal.example.edu.in", "super_admin", None),
            ("Smt. Rekha Mishra", "uniadmin@mu-portal.example.edu.in", "university_admin", None),
            ("Prof. Hari Om", "examctrl@mu-portal.example.edu.in", "exam_controller", None),
            ("Sri Nandan Kumar", "finance@mu-portal.example.edu.in", "finance_officer", None),
            ("Dr. Sunita Prasad", "principal.nv@example.edu.in", "college_admin", "MU-NC-001"),
            ("Prof. Ramesh Kumar", "principal.bgl@example.edu.in", "college_admin", "MU-LC-002"),
            ("Shri Rajesh Yadav", "staff.nv@example.edu.in", "college_staff", "MU-NC-001"),
        ]
        users = {}
        for name, email, role, code in staff_accounts:
            secret = DEV_2FA_SECRETS.get(role)
            user = User(
                name=name,
                email=email,
                role=role,
                college_id=colleges_by_code[code].id if code else None,
                password_hash=hash_password(DEV_PASSWORD),
                is_active=True,
                twofa_secret=secret,
                twofa_enabled=bool(secret),
            )
            db.session.add(user)
            users[role] = user

        for i, (reg_no, name_en, _hi, _c, _course, email, phone) in enumerate(STUDENTS, start=1):
            db.session.add(
                User(
                    name=name_en,
                    email=email,
                    phone=phone,
                    role="student",
                    registration_no=reg_no,
                    college_id=colleges_by_code["MU-NC-001"].id if i == 1 else None,
                    password_hash=hash_password(DEV_PASSWORD),
                    is_active=True,
                )
            )

        db.session.add(
            User(
                name="Smt. Kalpana Devi",
                email="cell.officer@mu-portal.example.edu.in",
                role="cell_officer",
                password_hash=hash_password(DEV_PASSWORD),
                is_active=True,
            )
        )

        for slug, name_en, name_hi, category, fee_minor, fee_head, steps, output, days, fields, docs in SERVICES:
            import json as _json

            db.session.add(
                ServiceDef(
                    slug=slug,
                    name_en=name_en,
                    name_hi=name_hi,
                    category=category,
                    fee_minor=fee_minor,
                    fee_head=fee_head,
                    approval_steps=_json.dumps(steps),
                    output_document=output,
                    processing_days=days,
                    fields=_json.dumps(fields, ensure_ascii=False),
                    required_documents=_json.dumps(docs, ensure_ascii=False),
                )
            )

        import datetime as _dt

        from app.models.exams import ExamSession, Tender

        for title_en, title_hi, desc_en, desc_hi, days_open in TENDERS:
            db.session.add(
                Tender(
                    title_en=title_en,
                    title_hi=title_hi,
                    description_en=desc_en,
                    description_hi=desc_hi,
                    opens_at=_dt.datetime.now(_dt.timezone.utc),
                    closes_at=_dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(days=days_open),
                    created_by_user_id=None,
                )
            )

        db.session.add(
            ExamSession(name_en="B.A. Part-I Examination 2026", year=2026, semester="Part-I")
        )

        now = dt.datetime.now(dt.timezone.utc)
        notices = [
            ("Ph.D. course work registration opens", "Ph.D. पाठ्यक्रम पंजीकरण प्रारंभ", "Registration for the Ph.D. course work is open on the student services portal (prototype).", "पीएच.डी. कोर्स वर्क हेतु पंजीकरण छात्र सेवा पोर्टल पर प्रारंभ है (प्रोटोटाइप)।", "academics", 1),
            ("Examination form dates for odd semester", "विषम सेमेस्टर परीक्षा फ़ॉर्म तिथियाँ", "Examination forms will open soon. Dates will be announced by the Examination Controller.", "परीक्षा फ़ॉर्म शीघ्र खुलेंगे। तिथियों की घोषणा परीक्षा नियंत्रक द्वारा की जाएगी।", "examination", 1),
            ("College profile verification drive", "महाविद्यालय प्रोफ़ाइल सत्यापन अभियान", "Principals are requested to verify their college profiles on the college dashboard (prototype).", "प्राचार्यगण से अनुरोध है कि महाविद्यालय डैशबोर्ड पर अपनी प्रोफ़ाइल सत्यापित करें (प्रोटोटाइप)।", "administration", None),
        ]
        for title_en, title_hi, body_en, body_hi, category, code_or_none in notices:
            college = colleges_by_code[code_or_none] if isinstance(code_or_none, str) else None
            db.session.add(
                Notice(
                    college_id=college.id if college else None,
                    title_en=title_en,
                    title_hi=title_hi,
                    body_en=body_en,
                    body_hi=body_hi,
                    category=category,
                    publish_at=now,
                )
            )

        db.session.commit()
        print("Seed complete (all data is fictional).")
        print(f"  Staff login password (dev only): {DEV_PASSWORD}")
        print("  2FA is enabled for staff; base32 secrets (dev only):")
        for role, secret in DEV_2FA_SECRETS.items():
            print(f"    {role}: {secret}")
        print("  Student accounts use the same dev password; sign-up flow uses OTP.")


if __name__ == "__main__":
    run()
