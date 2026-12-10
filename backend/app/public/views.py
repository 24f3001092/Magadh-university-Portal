import datetime as dt

from flask import Blueprint, current_app, g, redirect, render_template, request, session, url_for

from app.extensions import db
from app.models.college import College
from app.models.content import Notice
from app.models.user import User
from app.services import audit
from app.services.auth_flow import (
    AuthError,
    authenticate,
    signup_student,
    start_login_session,
    verify_signup_otp,
    verify_twofa,
)
from app.services.security import rate_limit_clear, rate_limit_hit

public_bp = Blueprint("public", __name__)

STATIC_PAGES = {
    "about": {
        "title_en": "About the University",
        "title_hi": "विश्वविद्यालय परिचय",
        "body_en": [
            "Magadh University, Bodh Gaya, established in 1962, serves students across five districts of the Magadh region of Bihar — Arwal, Aurangabad, Gaya, Jehanabad and Nawada — through its departments and a network of constituent and affiliated colleges.",
            "The university offers programmes in humanities, sciences, commerce, education, law, engineering and vocational studies.",
            "This prototype contains only fictional demonstration content.",
        ],
        "body_hi": [
            "मगध विश्वविद्यालय, बोधगया की स्थापना 1962 में हुई। यह बिहार के मगध क्षेत्र के पाँच ज़िलों — अरवल, औरंगाबाद, गया, जहानाबाद एवं नवादा — के विद्यार्थियों को अपने विभागों तथा संबद्ध महाविद्यालयों के तंत्र द्वारा शिक्षा उपलब्ध कराता है।",
            "विश्वविद्यालय में कला, विज्ञान, वाणिज्य, शिक्षा, विधि, अभियांत्रिकी तथा व्यावसायिक अध्ययन के कार्यक्रम संचालित हैं।",
            "इस प्रोटोटाइप में केवल काल्पनिक प्रदर्शन सामग्री है।",
        ],
    },
    "administration": {
        "title_en": "Administration",
        "title_hi": "प्रशासन",
        "body_en": [
            "The university is led by the Chancellor, the Vice-Chancellor, the Pro Vice-Chancellor and statutory officers.",
            "This prototype shows structure only. Names and designations here are fictional placeholders.",
        ],
        "body_hi": [
            "विश्वविद्यालय का नेतृत्व कुलपति, कुलाधिपति प्रतिनिधि तथा वैधानिक पदाधिकारियों द्वारा किया जाता है।",
            "यह प्रोटोटाइप केवल संरचना दिखाता है। यहाँ दिए नाम व पद काल्पनिक हैं।",
        ],
    },
    "academics": {
        "title_en": "Academics",
        "title_hi": "शैक्षणिक",
        "body_en": [
            "Faculties of Humanities, Social Sciences, Science, Commerce, Education, Law and Engineering offer undergraduate, postgraduate and doctoral programmes.",
            "The academic calendar, syllabi and e-resources will be published here.",
        ],
        "body_hi": [
            "मानविकी, सामाजिक विज्ञान, विज्ञान, वाणिज्य, शिक्षा, विधि तथा अभियांत्रिकी संकाय स्नातक, परास्नातक एवं डॉक्टरेट कार्यक्रम संचालित करते हैं।",
            "शैक्षणिक कैलेंडर, पाठ्यक्रम एवं ई-संसाधन यहीं प्रकाशित होंगे।",
        ],
    },
    "admission-examination": {
        "title_en": "Admission and Examination",
        "title_hi": "प्रवेश एवं परीक्षा",
        "body_en": [
            "Undergraduate and postgraduate admissions are conducted through the official Samarth admission portal. Please apply there; this portal does not collect admission applications.",
            "Official links (we link out and never collect admissions ourselves): Samarth admission portal — magadhuniversityadm.samarth.edu.in; Samarth student portal (certificates, registrations, payments) — sportal.magadhuniversity.ac.in.",
            "Migration certificate applications and their fee payments must be made through the official student portal link only, as per university notices.",
            "Examination forms, admit cards and results services will be provided from this portal as they are built.",
        ],
        "body_hi": [
            "स्नातक एवं परास्नातक प्रवेश आधिकारिक समर्थ प्रवेश पोर्टल के माध्यम से होते हैं। कृपया वहीं आवेदन करें; यह पोर्टल प्रवेश आवेदन एकत्र नहीं करता।",
            "आधिकारिक लिंक (हम केवल लिंक देते हैं, आवेदन स्वयं एकत्र नहीं करते): समर्थ प्रवेश पोर्टल — magadhuniversityadm.samarth.edu.in; समर्थ छात्र पोर्टल (प्रमाणपत्र, पंजीकरण, भुगतान) — sportal.magadhuniversity.ac.in।",
            "विश्वविद्यालय की सूचनानुसार प्रवासन प्रमाणपत्र (माइग्रेशन सर्टिफिकेट) के आवेदन एवं शुल्क भुगतान केवल आधिकारिक छात्र पोर्टल लिंक से ही करें।",
            "परीक्षा फ़ॉर्म, एडमिट कार्ड एवं परिणाम सेवाएँ इस पोर्टल से उपलब्ध होंगी।",
        ],
    },
    "student-cells": {
        "title_en": "Student Cells",
        "title_hi": "छात्र प्रकोष्ठ",
        "body_en": [
            "Dedicated cells support students: OBC, SC/ST, Minority, Placement, Counselling, Anti-ragging, Grievance redressal, Gender sensitisation, Cultural, Research ethics, R&D and Innovation.",
            "Anti-ragging helpline: 1800-180-5522 (national helpline).",
        ],
        "body_hi": [
            "छात्रों के लिए समर्पित प्रकोष्ठ: ओबीसी, अनुसूचित जाति/जनजाति, अल्पसंख्यक, प्लेसमेंट, काउंसलिंग, एंटी-रैगिंग, शिकायत निवारण, जेंडर संवेदनशीलता, सांस्कृतिक, अनुसंधान नैतिकता, अनुसंधान एवं विकास, नवाचार।",
            "एंटी-रैगिंग हेल्पलाइन: 1800-180-5522 (राष्ट्रीय हेल्पलाइन)।",
        ],
    },
    "iqac": {
        "title_en": "IQAC",
        "title_hi": "आईक्यूएसी",
        "body_en": [
            "The Internal Quality Assurance Cell plans, guides and monitors quality assurance activities of the university.",
            "AQAR, ATR, SSR, meeting minutes and audit reports will be published here.",
        ],
        "body_hi": [
            "आंतरिक गुणवत्ता आश्वासन प्रकोष्ठ विश्वविद्यालय की गुणवत्ता आश्वासन गतिविधियों की योजना, मार्गदर्शन एवं निगरानी करता है।",
            "एक्यूएआर, एटीआर, एसएसआर, बैठक विवरण एवं ऑडिट रिपोर्ट यहीं प्रकाशित होंगे।",
        ],
    },
    "nirf": {
        "title_en": "NIRF",
        "title_hi": "एनआईआरएफ़",
        "body_en": [
            "National Institutional Ranking Framework data submissions will be published here with supporting documents.",
        ],
        "body_hi": [
            "एनआईआरएफ़ डेटा प्रस्तुति एवं सहायक दस्तावेज़ यहीं प्रकाशित होंगे।",
        ],
    },
    "nep": {
        "title_en": "NEP",
        "title_hi": "एनईपी",
        "body_en": [
            "National Education Policy implementation: committees, guidelines, Academic Bank of Credits and SAARTHI portal links will be published here.",
        ],
        "body_hi": [
            "राष्ट्रीय शिक्षा नीति क्रियान्वयन: समितियाँ, दिशानिर्देश, अकादमिक बैंक ऑफ़ क्रेडिट्स एवं सारथी पोर्टल के लिंक यहीं प्रकाशित होंगे।",
        ],
    },
    "alumni": {
        "title_en": "Alumni",
        "title_hi": "पूर्व छात्र",
        "body_en": [
            "Alumni of the university can register through the student services portal and participate in alumni activities.",
        ],
        "body_hi": [
            "विश्वविद्यालय के पूर्व छात्र छात्र सेवा पोर्टल से पंजीकरण कर गतिविधियों में भाग ले सकते हैं।",
        ],
    },
    "tenders": {
        "title_en": "Tenders and e-Tenders",
        "title_hi": "निविदाएँ एवं ई-निविदाएँ",
        "body_en": ["Open tenders are listed below with dates and documents."],
        "body_hi": ["खुली निविदाएँ नीचे तिथियों एवं दस्तावेज़ों सहित सूचीबद्ध हैं।"],
    },
    "gallery": {
        "title_en": "Gallery",
        "title_hi": "चित्र गैलरी",
        "body_en": [
            "Photo galleries of convocations, events and campus life will appear here.",
        ],
        "body_hi": [
            "दीक्षांत समारोह, कार्यक्रमों एवं परिसर जीवन की चित्र गैलरी यहाँ दिखाई जाएगी।",
        ],
    },
    "feedback": {
        "title_en": "Feedback",
        "title_hi": "प्रतिक्रिया",
        "body_en": [
            "We welcome your feedback about the university's services. A structured feedback form is planned for the next phase; please use the contact page for now.",
        ],
        "body_hi": [
            "विश्वविद्यालय की सेवाओं पर आपकी प्रतिक्रिया स्वागत योग्य है। संरचित प्रतिक्रिया फ़ॉर्म अगले चरण में आएगा; तब तक कृपया संपर्क पृष्ठ का उपयोग करें।",
        ],
    },
    "contact": {
        "title_en": "Contact",
        "title_hi": "संपर्क",
        "body_en": [
            "Magadh University, Bodh Gaya, Bihar 824234.",
            "Official enquiry emails: contact@magadhuniversity.ac.in · info@magadhuniversity.ac.in",
            "Registrar's office: registrar-mu-bih@nic.in · Examination wing: muexambodhgaya@gmail.com",
            "Prototype notice: phone numbers and other contact details shown anywhere on this site (other than the official emails above) are fictional.",
        ],
        "body_hi": [
            "मगध विश्वविद्यालय, बोधगया, बिहार 824234।",
            "आधिकारिक जानकारी हेतु ईमेल: contact@magadhuniversity.ac.in · info@magadhuniversity.ac.in",
            "कुलसचिव कार्यालय: registrar-mu-bih@nic.in · परीक्षा अनुभाग: muexambodhgaya@gmail.com",
            "प्रोटोटाइप सूचना: इस साइट पर दिखाए गए फ़ोन नंबर एवं अन्य संपर्क (ऊपर दिए आधिकारिक ईमेल के अतिरिक्त) काल्पनिक हैं।",
        ],
    },
    "privacy": {
        "title_en": "Privacy Policy",
        "title_hi": "गोपनीयता नीति",
        "body_en": [
            "This portal collects only the personal data it needs to provide a service, and shows a clear notice at the point of collection.",
            "Data is processed in line with India's Digital Personal Data Protection Act and Rules.",
            "This prototype does not collect real personal data.",
        ],
        "body_hi": [
            "यह पोर्टल केवल वही व्यक्तिगत डेटा एकत्र करता है जो सेवा देने के लिए आवश्यक है, तथा संग्रह के समय स्पष्ट सूचना देता है।",
            "डेटा की प्रक्रिया भारत की डिजिटल व्यक्तिगत डेटा सुरक्षा अधिनियम एवं नियमों के अनुसार होती है।",
            "यह प्रोटोटाइप वास्तविक व्यक्तिगत डेटा एकत्र नहीं करता।",
        ],
    },
    "terms": {
        "title_en": "Terms of Use",
        "title_hi": "उपयोग की शर्तें",
        "body_en": [
            "This is a prototype website. It is not an official Magadh University website and content here is for demonstration only.",
        ],
        "body_hi": [
            "यह एक प्रोटोटाइप वेबसाइट है। यह मगध विश्वविद्यालय की आधिकारिक वेबसाइट नहीं है और यहाँ की सामग्री केवल प्रदर्शन हेतु है।",
        ],
    },
    "refund-policy": {
        "title_en": "Refund and Cancellation Policy",
        "title_hi": "रिफ़ंड एवं रद्दीकरण नीति",
        "body_en": [
            "Fees paid for certificates and examinations follow the university's published refund rules. Duplicate payments will be reconciled and refunded after verification.",
            "In this prototype, payments run only in the payment gateway's test mode.",
        ],
        "body_hi": [
            "प्रमाणपत्रों एवं परीक्षाओं हेतु भुगतान विश्वविद्यालय के प्रकाशित रिफ़ंड नियमों के अनुसार होंगे। दोहरे भुगतान सत्यापन के बाद वापस किए जाएँगे।",
            "इस प्रोटोटाइप में भुगतान केवल गेटवे के टेस्ट मोड में होते हैं।",
        ],
    },
}

QUICK_LINKS = (
    ("link_admission", "/admission-examination"),
    ("link_exam_form", "/admission-examination"),
    ("link_results", "/admission-examination"),
    ("link_student_services", "/student-cells"),
    ("link_colleges", "/colleges"),
    ("link_calendar", "/academics"),
)

NAV_ITEMS = (
    ("nav_home", "/"),
    ("nav_about", "/about"),
    ("nav_administration", "/administration"),
    ("nav_academics", "/academics"),
    ("nav_colleges", "/colleges"),
    ("nav_admission", "/admission-examination"),
    ("nav_student_cells", "/student-cells"),
    ("nav_iqac", "/iqac"),
    ("nav_alumni", "/alumni"),
    ("nav_tenders", "/tenders"),
    ("nav_contact", "/contact"),
)


@public_bp.app_context_processor
def nav_globals():
    return {"nav_items": NAV_ITEMS, "quick_links": QUICK_LINKS}


def published_notices(limit=6):
    now = dt.datetime.now(dt.timezone.utc)
    notices = (
        db.session.query(Notice)
        .filter(Notice.status == "published")
        .order_by(Notice.publish_at.desc())
        .limit(limit * 2)
        .all()
    )
    visible = []
    for n in notices:
        publish = n.publish_at.replace(tzinfo=dt.timezone.utc) if n.publish_at else None
        expiry = n.expiry_at.replace(tzinfo=dt.timezone.utc) if n.expiry_at else None
        if publish and publish > now:
            continue
        if expiry and expiry < now:
            continue
        visible.append(n)
        if len(visible) >= limit:
            break
    return visible


@public_bp.route("/")
def home():
    return render_template("public/home.html", notices=published_notices())


@public_bp.route("/colleges")
def colleges():
    query = db.session.query(College)
    search = (request.args.get("q") or "").strip()
    filters = {}
    if search:
        like = f"%{search.lower()}%"
        from sqlalchemy import func, or_

        query = query.filter(
            or_(
                func.lower(College.name_en).like(like),
                func.lower(College.name_hi).like(like),
                func.lower(College.code).like(like),
                func.lower(College.principal_name).like(like),
            )
        )
        filters["q"] = search
    for field in ("type", "district", "block"):
        value = (request.args.get(field) or "").strip()
        if value:
            query = query.filter(getattr(College, field) == value)
            filters[field] = value
    colleges_list = query.order_by(College.name_en).all()
    districts = [
        row[0]
        for row in db.session.query(College.district).distinct().order_by(College.district).all()
        if row[0]
    ]
    from app.models.college import COLLEGE_TYPES

    return render_template(
        "public/colleges.html",
        colleges=colleges_list,
        districts=districts,
        college_types=COLLEGE_TYPES,
        filters=filters,
        total=len(colleges_list),
    )


@public_bp.route("/colleges/<slug>")
def college_detail(slug):
    college = db.session.query(College).filter(College.slug == slug).first()
    if college is None:
        return render_template("public/error.html", code=404, message="College not found."), 404
    notices = (
        db.session.query(Notice)
        .filter(Notice.college_id == college.id, Notice.status == "published")
        .order_by(Notice.publish_at.desc())
        .limit(10)
        .all()
    )
    return render_template("public/college_detail.html", college=college, notices=notices)


@public_bp.route("/<page_slug>")
def static_page(page_slug):
    page = STATIC_PAGES.get(page_slug)
    if page is None:
        return render_template(
            "public/error.html", code=404, message="The page you were looking for does not exist."
        ), 404
    lang = g.lang
    items = []
    if page_slug == "tenders":
        from app.models.exams import Tender

        now = dt.datetime.now(dt.timezone.utc)
        for tender in db.session.query(Tender).order_by(Tender.id.desc()).limit(50).all():
            closes = tender.closes_at.replace(tzinfo=dt.timezone.utc) if tender.closes_at else None
            if closes and closes < now:
                continue
            items.append(
                {
                    "title": tender.title_hi if lang == "hi" and tender.title_hi else tender.title_en,
                    "detail": tender.description_hi if lang == "hi" and tender.description_hi else tender.description_en,
                }
            )
    return render_template(
        "public/static_page.html",
        title=page[f"title_{lang}"] or page["title_en"],
        paragraphs=[b for b in (page[f"body_{lang}"] or page["body_en"]) if b],
        items=items,
    )


@public_bp.route("/set-lang")
def set_lang():
    lang = request.args.get("lang", "en")
    if lang in ("en", "hi"):
        session["lang"] = lang
    next_url = request.args.get("next") or url_for("public.home")
    return redirect(next_url)


@public_bp.route("/logout", methods=["POST"])
def logout():
    from app.services.auth_flow import logout as do_logout

    audit.log("auth.logout", "user", getattr(g.current_user, "id", None))
    do_logout()
    return redirect(url_for("public.home"))


@public_bp.route("/verify/receipt/<token>")
def verify_receipt_page(token):
    from app.api.v1.payments_api import verify_receipt

    return verify_receipt(token)


def _client_ip():
    return request.remote_addr or "unknown"


@public_bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        identifier = (request.form.get("identifier") or "").strip()
        password = request.form.get("password") or ""
        key = f"login:{_client_ip()}:{identifier.lower()}"
        limit = 5, 300
        if not rate_limit_hit(key, limit[0], limit[1]):
            error = "Too many login attempts. Please wait and try again."
        else:
            user = authenticate(identifier, password)
            if user is None:
                error = "Invalid credentials."
            elif user.two_fa_required() and user.twofa_enabled:
                session["pre_2fa_user_id"] = user.id
                return render_template("public/login_2fa.html", error=None)
            elif user.two_fa_required():
                error = "Two-factor authentication must be enabled for staff accounts."
            else:
                rate_limit_clear(key)
                start_login_session(user)
                audit.log("auth.login", "user", user.id)
                return redirect(url_for("public.home"))
    return render_template("public/login.html", error=error)


@public_bp.route("/login/2fa", methods=["POST"])
def login_2fa():
    user_id = session.get("pre_2fa_user_id")
    user = db.session.get(User, user_id) if user_id else None
    code = request.form.get("code") or ""
    if user is None or not verify_twofa(user, code):
        return render_template("public/login_2fa.html", error="Invalid two-factor code.")
    session.pop("pre_2fa_user_id", None)
    start_login_session(user)
    audit.log("auth.login_2fa", "user", user.id)
    return redirect(url_for("public.home"))


@public_bp.route("/signup", methods=["GET", "POST"])
def signup():
    error = None
    if request.method == "POST":
        data = {
            "name": request.form.get("name"),
            "registration_no": request.form.get("registration_no"),
            "email": request.form.get("email"),
            "phone": request.form.get("phone"),
            "password": request.form.get("password"),
        }
        try:
            user, otp, code = signup_student(data)
        except AuthError as exc:
            error = exc.messages[0]
        else:
            return render_template(
                "public/signup_otp.html",
                otp_id=otp.id,
                debug_otp=code if current_app.config.get("DEBUG_OTP_ECHO") else None,
                error=None,
            )
    return render_template("public/signup.html", error=error)


@public_bp.route("/signup/verify", methods=["POST"])
def signup_verify():
    otp_id = request.form.get("otp_id") or ""
    code = request.form.get("code") or ""
    if not otp_id.isdigit():
        return render_template("public/error.html", code=400, message="Invalid verification request.")
    try:
        user = verify_signup_otp(int(otp_id), code)
    except AuthError as exc:
        return render_template(
            "public/signup_otp.html", otp_id=otp_id, debug_otp=None, error=exc.messages[0]
        )
    start_login_session(user)
    audit.log("auth.otp_verified", "user", user.id)
    return redirect(url_for("public.home"))
