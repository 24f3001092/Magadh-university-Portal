# SPEC.md — Magadh University unified portal (prototype)

Build prompt source of truth. Work phase by phase.

## Your role

You are a senior full-stack engineer. Build a multi-college university portal for
Magadh University, Bodh Gaya (Bihar). It replaces a scattered set of websites with one
platform. Work phase by phase. At the end of each phase, run the tests, show how to run
the app, list what is unfinished, and wait for approval.

## Prototype rules (always apply)

- Every page shows a banner: "Prototype. Not an official Magadh University website."
- Use a placeholder emblem. Do not copy the university logo, images or page code.
- Seed students, staff, phone numbers and emails are fictional.
- Payments run only in the gateway's test mode.
- Never ask for real passwords, Aadhaar numbers or bank details.
- College names may be imported from a CSV. Each record has a verified flag, false by
  default. Unverified contact details are hidden from the public.

## Stack

Backend: Python, Flask, SQLAlchemy, Alembic, REST API under /api/v1.
Frontend: Vue 3, Vite, Pinia, Vue Router, Bootstrap 5, vue-i18n.
Data: PostgreSQL (SQLite only for local quick start), Redis for cache and rate limits.
Background jobs: Celery (emails, SMS stubs, PDF generation, imports).
Files: S3-compatible private storage with short-lived signed links.
Deployment: Docker Compose, Nginx, HTTPS.
Build one application. Do not build a separate app or database per college.

## Roles

| Role | Can do | Limit |
|---|---|---|
| Super admin | Users, roles, settings | 2FA required |
| University admin | Colleges, content, approvals, reports | 2FA required |
| Examination controller | Exam forms, admit cards, results | 2FA required |
| Finance officer | Fee heads, reconciliation, refunds | 2FA required |
| College admin / principal | Own college profile, notices, student verification | Own college only |
| College staff | Tasks the principal assigns | Own college only |
| Student / alumnus | Own profile, applications, payments, documents | Own records only |
| Public | Published pages | Read only, plus enquiry and verification forms |

Enforce permissions on the server for every request. Write tests proving that College A
cannot read or change College B's data, and that a student cannot open another student's
record by changing an ID.

## Public website

Hindi and English, mobile first, WCAG 2.1 AA, following GIGW 3.0. Test at 360 px width
and on slow connections. Public pages are server-rendered or prerendered, so text loads
without JavaScript.

Home: notice ticker, quick links (Admission, Exam form, Results, Student services,
Colleges, Calendar), news, events. About: university, VC message, vision and mission,
Kulgeet. Administration: Chancellor, Vice-Chancellor, Pro VC, officials, principals,
deans, statutory bodies. Academics: faculties, departments, courses, academic calendar,
e-resources, Ph.D. and research. Colleges: directory and profile pages. Admission and
examination: notices, schedules, links to the official portals. Student cells: OBC,
SC/ST, minority, placement, counselling, anti-ragging, grievance, gender sensitisation,
cultural, research ethics, R&D, innovation. IQAC (vision, members, AQAR, ATR, SSR,
meetings, audit, best practices), NIRF, NEP (committees, guidelines, Academic Bank of
Credits, SAARTHI). Alumni, tenders and e-tenders, galleries, newsletter, feedback,
contact. Privacy, terms, refund and cancellation policy.

## College directory

Types: constituent, affiliated, minority, new government degree, B.Ed., law,
vocational. Search by name, code or principal; filter by type, district, block and
course. Every college gets a page at /colleges/{slug}, even with no website of its own:
address and map, principal, courses, seats and vacancies, fees, faculty, facilities,
notices, gallery, contact, external website if any. Include these new Gaya colleges as
unverified records: Atri, Banke Bazar, Dumaria, Konch, Mohanpur, Mohra, Neemchak
Bathani. A "setup checklist" on each college dashboard shows what is still missing.
Colleges with no permanent building can show a "temporary campus" address. CSV/Excel
import with preview, row-level errors, duplicate detection and rollback. Validate phone
numbers, emails and web addresses. Warn when two colleges share a principal or phone.

## College dashboard

Edit profile, courses, seats and faculty; publish notices and gallery items; verify
student applications; enter internal and practical marks; view application and payment
counts; respond to grievances. Public changes follow draft, submitted, approved or
returned, published. Keep every version with who changed it.

## Student services

One login and one dashboard for all requests.

Services: migration certificate; marksheet; marksheet correction slip; new registration
(new student); new registration (old student); registration correction; duplicate
marksheet; duplicate registration certificate; degree certificate; provisional degree
certificate; transcript of marks; Ph.D. payments; M.Ed. examination fee; B.Pharm
examination fee; other examination and purpose payments; certificate verification;
college NOC / affiliation application (for institutions, not students). Also U.L.C./
U.T.C., compassionate (Anukampa), hostel and registration forms, online where possible
and downloadable otherwise.

Build one configurable service engine, not 17 hand-coded forms. Each service defines
its fields, required documents, fee, approval steps, output document and expected
processing days.

Application states: Draft, Submitted, Payment pending, Paid, College verification,
University review, Returned for correction, Approved, Ready or Dispatched, Closed,
Rejected. Every change is logged and notifies the student.

## Accounts and security

Student sign-up matches registration number, then verifies mobile or email by OTP.
Never build passwords from names, dates of birth or roll numbers. Imported accounts get
a one-time activation link or OTP and must set their own password. Argon2 or bcrypt
hashing; login and OTP rate limits; secure cookies; CSRF protection. Account recovery
through OTP, with a staff-assisted route that is logged. Uploads: type and size checks,
malware scan hook, private storage. Audit log for logins, record changes, approvals,
marks and payments. Collect only needed personal data, with a clear notice and consent,
in line with India's DPDP Act and Rules. Daily backups with a tested restore.

## Payments

Gateway behind an interface, with a mock and one test-mode provider (UPI, card, net
banking). Never store card data. Each fee head names its receiving account: university
or a specific college. Confirm payment only from a signature-verified server webhook;
make it idempotent. Handle "money debited but no receipt": automatic status check,
reconciliation screen, support ticket. Receipts carry a QR code that opens a
verification page showing minimal details.

## Examinations and results

Exam forms (regular, back, ex-student), eligibility checks, college verification.
Admit cards and seat/centre data. Marks upload by CSV with validation, two-person
approval, then publication. Statuses include Pass, Fail, Absent, Promoted, Pending,
with the reason shown. Correction and re-evaluation requests tracked to closure. Result
pages are cached and rate limited for result-day traffic. A student sees only their own
session; there are no per-session portals.

## Grievances

Ticket with category, college, attachments, assignee, deadline and escalation.
Anti-ragging and sexual harassment complaints are visible only to the designated
committee and link to the national helplines. Do not place them in the general queue.

## Existing systems

Admissions stay on the Samarth portal. Link to it clearly; do not collect admission
applications again. Do not assume a Samarth or magadhonline API exists. Do not scrape
them. Write an adapter interface with CSV import now, so an official API can be added
later.

## Quality rules

No dead links: reject #, empty and shortened URLs in the content editor; run a
scheduled link check. Notices have publish and expiry dates. No placeholder phone
numbers or demo text outside development. Loading, empty and error states on every
screen. Load test public pages and result lookup. Report the numbers; do not claim a
capacity you did not measure. Tests for permissions, the application state machine,
payment webhooks and imports. README with setup, environment variables, seed command,
backup and restore.

## Phases

| Phase | Build | Done when |
|---|---|---|
| 1 | Setup, auth, roles, public pages, college directory, CSV import | A visitor finds any college on a phone, in Hindi or English |
| 2 | College dashboards and approval workflow | A principal edits only their college and an admin approves it |
| 3 | Service engine, three services (migration, duplicate marksheet, correction slip), test payments | One student applies, pays, tracks and verifies a receipt |
| 4 | Remaining services, grievances, affiliation applications | All services are configured and tested |
| 5 | Exam forms, admit cards, results | One full sample exam cycle runs end to end |
| 6 | Alumni, tenders, IQAC, reports, hardening, load and accessibility tests, deployment | Checklist passes and open issues are listed |
