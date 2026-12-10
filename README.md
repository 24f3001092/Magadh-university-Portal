# Magadh University unified portal — Phase 1 (prototype)

> **Prototype. Not an official Magadh University website.**
> All students, staff, phone numbers, emails and institutions in the seed data are fictional.
> Payments will run only in the gateway's test mode. No real passwords, Aadhaar numbers or
> bank details are ever requested.

One application for Magadh University, Bodh Gaya: public website, college directory,
college dashboards, student services, examinations, grievances and payments.
This repository currently implements **Phase 1**: setup, auth, roles, public pages,
college directory and CSV import.

## Stack

- **Backend**: Python 3.12, Flask, SQLAlchemy, Alembic, REST API under `/api/v1`
- **Public pages**: server-rendered Jinja2 (text loads without JavaScript), Bootstrap 5
- **Frontend (dashboards)**: Vue 3 + Vite + Pinia + Vue Router + vue-i18n
- **Data**: PostgreSQL in deployment, SQLite for local quick start
- **Auth**: Argon2 password hashing, TOTP 2FA for staff roles, OTP account verification,
  rate-limited login/OTP, CSRF protection, audit log

## Quick start (local, SQLite)

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export DATABASE_URL=sqlite:///magadh.db
python -m alembic upgrade head
python -m app.seed.seed          # fictional demo data

flask --app wsgi run --port 5000
# Public website: http://127.0.0.1:5000/
# API:            http://127.0.0.1:5000/api/v1/colleges
```

The Vue dashboard (staff shell):

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173 (proxies /api to :5000)
npm run build    # verified working
```

## Seeded accounts (fictional, development only)

All staff and student seed accounts use the password `ChangeMe#2024`.
Staff roles (super admin, university admin, exam controller, finance officer) have
TOTP 2FA enabled; the seed command prints the dev base32 secrets (e.g.
`JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP` for super admin) to add to an authenticator app.

| Account | Role |
|---|---|
| `superadmin@mu-portal.example.edu.in` | super admin |
| `uniadmin@mu-portal.example.edu.in` | university admin |
| `examctrl@mu-portal.example.edu.in` | exam controller |
| `finance@mu-portal.example.edu.in` | finance officer |
| `principal.nv@example.edu.in`, `principal.bgl@example.edu.in` | college admins |
| `staff.nv@example.edu.in` | college staff |
| Student accounts | linked to seeded registration numbers |

Student sign-up: `/signup` — validates the registration number against the registry,
verifies mobile/email with an OTP (shown in the page in dev mode), then logs in.

## Environment variables

| Name | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy URL (SQLite default, Postgres in Compose) |
| `SECRET_KEY` | Session signing key — set a long random value in production |
| `REDIS_URL` | Cache / rate-limit backend (rate limits currently DB-backed) |
| `SESSION_COOKIE_SECURE` | `1` in production (HTTPS-only cookies) |
| `DEBUG_OTP_ECHO` | Dev only: return OTP in the signup response |
| `FLASK_ENV` | `development` / `production` / `test` |

## CSV import (college directory)

University admins can import colleges from CSV with preview, row-level errors,
duplicate detection, commit and rollback:

```bash
curl -b cookies.txt -X POST localhost:5000/api/v1/admin/imports/preview \
  -H "X-CSRF-Token: $TOKEN" -F file=@backend/app/seed/data/colleges_import_sample.csv
curl -b cookies.txt -X POST localhost:5000/api/v1/admin/imports/<id>/commit ...
curl -b cookies.txt -X POST localhost:5000/api/v1/admin/imports/<id>/rollback ...
```

Rules enforced: required columns (`name_en, code, type, district, address`), Indian
phone format, email format, full `https?://` website URLs (`#`, placeholders and
shorteners like bit.ly are rejected), within-file and against-DB duplicate detection
by code/name. Imported records are unverified; unverified colleges hide contact
details from the public. Rows sharing a principal or phone raise warnings.

## Backup and restore (Postgres)

```bash
docker compose exec db pg_dump -U magadh magadh > backup_$(date +%F).sql
cat backup_2026-01-01.sql | docker compose exec -T db psql -U magadh magadh
```

For SQLite: stop the app, copy `backend/magadh.db`, restart. Test restores regularly.

## Tests

```bash
cd backend
python -m pytest -q
# 28 passed: permissions (college A vs B, student ID tampering), auth (signup OTP,
# weak-password rejection, rate limits, 2FA gate, CSRF), CSV import (errors,
# duplicates, commit, rollback, hidden contacts), public pages (hi/en, 360px-first
# markup, empty states, unverified-contact hiding, Samarth link)
```

## Docker Compose

```bash
cp .env.example .env   # then edit values
docker compose up --build
```

Nginx terminates at port 80; put HTTPS in front (e.g. Certbot/Let's Encrypt) before
any real deployment.

## Context (from the university audit)

- Jurisdiction: five districts — Arwal, Aurangabad, Gaya, Jehanabad, Nawada (est. 1962).
- Scale: roughly 200–300k students after the 2018 bifurcation; directory must absorb
  19 constituent + 39 affiliated colleges plus B.Ed./law/minority/vocational lists via
  CSV import with verification workflow.
- Integration: admissions stay on the Samarth portal (magadhuniversityadm.samarth.edu.in)
  and current certificate services sit on sportal.magadhuniversity.ac.in — this portal
  links to them and never re-collects those applications, and never scrapes them.
- Official contact emails shown on `/contact`: contact@magadhuniversity.ac.in,
  info@magadhuniversity.ac.in, registrar-mu-bih@nic.in, muexambodhgaya@gmail.com.
- Compliance: DPDP Act 2023/Rules 2025 (notice + consent, minimisation), RBI 2FA for
  payments via a certified gateway, GIGW 3.0 / WCAG 2.1 AA accessibility.
Full details: see the "Context update" section of SPEC.md.

## In-process throughput benchmark (NOT a network load test)

`DATABASE_URL=sqlite:////tmp/seed.db PYTHONPATH=. python3 scripts/benchmark.py`
measures the Flask app through its WSGI test client in a single process against the
seeded SQLite database:

| Page | Throughput | p50 | p95 |
|---|---|---|---|
| Home | 763 req/s | 1.2 ms | 1.5 ms |
| Colleges directory (filtered) | 565 req/s | 1.7 ms | 1.9 ms |
| College profile | 466 req/s | 2.1 ms | 2.4 ms |
| API /colleges | 818 req/s | 1.2 ms | 1.4 ms |

These numbers say nothing about real capacity behind gunicorn + nginx + PostgreSQL.
A real network load test (target: result-day spike) remains an open item for
production deployment; do not quote these figures as capacity.

## Phase status (all phases built)

- **Phase 2 — College dashboards & approvals**: profile edits flow draft → submitted →
  approved/returned with version history; setup checklist; college notices; tests
  prove College B cannot touch College A.
- **Phase 3 — Service engine & payments**: 17 services configured by data (fields,
  documents, fees, steps, output, processing days); application state machine with
  logged transitions and invalid-transition rejection; mock gateway + signed,
  idempotent webhook; QR-coded receipts with public minimal-details verification page.
- **Phase 4 — Grievances & affiliation**: ticketing with categories, escalation,
  deadlines; anti-ragging/sexual-harassment complaints restricted to the designated
  committee (tests prove university/college admins cannot see them); NOC/affiliation
  applications as institution services.
- **Phase 5 — Examinations**: exam sessions, forms (regular/back/ex-student) with
  eligibility checks, college verification, controller approval → admit card with roll
  number; CSV marks upload with validation; two-person approval (uploader excluded,
  two distinct approvers enforced); publication writes results with Pass/Fail/Absent
  + reason; `/api/v1/results/me` rate limited and strictly own-results.
- **Phase 6 — Alumni, tenders, IQAC, reports, hardening**: opt-in alumni directory;
  tenders (API + public page, hi/en); admin summary report; audit log; security
  headers; accessibility basics (skip link, lang, labels) covered by tests; in-process
  benchmark reported above.

## What is done in Phase 1

- App factory, config, Alembic baseline migration, seed command (fictional)
- Roles and server-enforced permissions; 2FA gate for staff; audit log
- Public pages (home, about, administration, academics, admission/exam with Samarth
  link, student cells, IQAC, NIRF, NEP, alumni, tenders, gallery, feedback, contact,
  privacy, terms, refund policy) in Hindi and English with the prototype banner
- College directory with search/filters, college profile pages, 7 new Gaya colleges
  seeded as unverified with temporary-campus addresses
- CSV import with preview/errors/duplicates/rollback
- Vue 3 dashboard shell (login, dashboard placeholder)

## Hardening additions (post-Phase-6)

- **Celery wiring**: `backend/app/celery_app.py` + `backend/app/tasks.py`
  (email/SMS/notification/PDF stubs). Workers start with
  `celery -A app.celery_app worker` once `CELERY_BROKER_URL` (Redis) is set.
- **Redis-backed rate limiting**: `backend/app/services/rate_limiter.py` uses
  Redis when `RATE_LIMIT_BACKEND=redis` (auto-detected), falling back to the DB
  bucket table.
- **Storage abstraction**: `backend/app/services/storage.py` — local disk by
  default, S3-compatible private storage via `STORAGE_BACKEND=s3` +
  `S3_*` settings.
- **Vue portal screens**: student services (dynamic service-engine forms),
  my applications (upload/submit/pay/track with receipt + timeline), my results,
  college dashboard (checklist + pending verifications), grievances — routed in
  the Vue app with en/hi strings.
- **Network load test**: `python3 scripts/loadtest.py --base-url http://127.0.0.1:5000 --threads 16 --seconds 8`.
  Measured against the single-threaded Flask dev server on loopback: 279 req/s,
  p50 41 ms, p95 150 ms, 0 errors. This is a **dev-server measurement**, not a
  gunicorn/production capacity claim.

## Not done yet (planned phases)

- Phase 2: college dashboards, draft→published approval workflow
- Phase 3: service engine (migration, duplicate marksheet, correction slip), test payments
- Phase 4: remaining 17+ services, grievances, affiliation applications
- Phase 5: exam forms, admit cards, results
- Phase 6: alumni modules, tenders module, IQAC documents, load & accessibility
  testing, hardening, HTTPS automation, Celery workers (email/SMS stubs, PDF),
  Redis-backed rate limiting and caching, S3 file storage
- Known gaps in Phase 1: rate limiting is DB-backed (Redis adapter pending),
  no Celery workers yet, link-check scheduler pending, no published load-test numbers
