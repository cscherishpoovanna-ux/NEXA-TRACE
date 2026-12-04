# NEXA TRACE: Requirements Alignment

**College Lost & Found Management System** | VTU 1BCP308, Community Project / Societal Project
**Document status:** Revision 3, awaiting approval. Planning date 4 December 2026; submission deadline Monday 21 December 2026. Individual project, 30 application-development hours. Nothing in it is claimed as implemented or tested.

## How to Read This Document

| Tag | Source document |
|---|---|
| **PR** | Project Proposal |
| **PP** | Planning Package (Stage 1 deliverable) |
| **SY** | NEXA TRACE Synopsis (its title page reads "Community Project Report") |

| Label | Meaning |
|---|---|
| **CONFIRMED** | Explicitly decided by you (D-01 to D-04 and the essential workflow). It does not imply guide approval or implementation |
| **ADOPTED** | Technical default you instructed the document to use |
| **PROPOSED** | My recommendation; takes effect only if you approve this document |
| **PENDING** | Needs information or a ruling from you, your guide or the institution. "PROPOSED, PENDING" means my proposal is awaiting that approval |
| **POSTPONED** | Left out of the 21 December plan. Where the source documents require it, this is a deviation that needs guide approval before the revised acceptance criteria are final |

The three source documents remain the source of truth. Where your decisions differ from them, Section 18 records the difference and the documents that need updating. In requirement tables, "Confirmed" without capitals means the sources agree.

References such as **C-01** point to conflicts in Section 18. References such as **D-01** point to decisions in Section 19.

---

## 1. Project Overview

| Item | Detail | Source |
|---|---|---|
| Project name | NEXA TRACE | SY |
| Descriptive title | College Lost & Found Management System | PR, PP, SY |
| Course | VTU 1BCP308, Community Project / Societal Project; 2025 Scheme, 3rd Semester | PR, PP |
| Syllabus topic | Project Topic 8, Lost and Found Application; PO 6; SDG 11 and SDG 16 | PR (SY states topic and SDGs) |
| Institution | Karavali Institute of Technology, Neerumarga, Mangalore 575029; Department of AI & ML | SY |
| Academic year | 2026-27 | SY |
| Guide | Mr. Skanda K, Assistant Professor | SY |
| Team | **Individual project: one student develops and implements NEXA TRACE** | CONFIRMED (D-01) |
| Product | Single-institution web application, installable as a PWA | All |
| Effort | 30 application-development hours (implementation, integration, testing, technical documentation); one credit. Whether academic deliverables also fall within the limit is PENDING (D-26) | CONFIRMED hours (D-02); PR, PP, SY |
| Deadline | Monday 21 December 2026, 17 days after the planning date | CONFIRMED (D-02) |
| Budget | Zero; no paid service without explicit approval | All |
| Stage | Planning and specification | PR, PP, SY |

### Documentation inconsistency: team list
The synopsis (SY) lists four students (USNs 4KM25AI007 to 4KM25AI010). They are **not** to be presented as the development team. The synopsis must be corrected, or the arrangement confirmed with the project guide, before submission (C-01, D-28). PR also notes that the syllabus CIE section describes batches of 3 to 4, so individual submission needs guide confirmation.

The syllabus itself was not among the uploaded files. Syllabus statements here are as reported by PR, PP and SY.

### Guiding principles (Confirmed)
1. **AI suggests, humans decide.** A score never approves a claim or proves ownership.
2. **Honest evidence.** Survey data, feedback, test results, accuracy and performance figures must come from real activity.
3. **Core first.** A reliable end-to-end journey matters more than many partial features.
4. **Graceful degradation.** Core features work without AI, email or push. The UI shows the true state of optional features.
5. **Labelled demo data.** Demonstrations use synthetic data unless real data use is authorised.

---

## 2. Problem Statement

> Students and staff within a college may find it difficult to report, locate, verify and recover lost belongings because information about lost and found items is fragmented across informal channels. A centralised, secure and searchable digital platform is proposed to organise reports, suggest possible matches, support verified claims and record handovers. (PR, SY)

### Existing situation (to be confirmed by stakeholder study)

| Area | Existing informal approach (SY) | Proposed approach |
|---|---|---|
| Reporting | Verbal, notice board, chat message | Structured Lost and Found forms |
| Search | Asking around or scrolling | Keyword search and filters |
| Matching | Depends on staff memory | Explainable, advisory suggestions |
| Ownership proof | Informal or none | Private questions with human review |
| Communication | Public groups or phone calls | Private, claim-linked chat |
| Handover | Unrecorded | QR token with audit record |
| Item status | Unknown | Tracked lifecycle with expiry |
| Access | None | Login, approval, role-based permissions |

SY states that the actual baseline at the college still has to be confirmed.

---

## 3. Project Objectives

| ID | Objective | Source |
|---|---|---|
| OBJ-1 | One centralised platform for Lost and Found reports in one institution | PR, SY |
| OBJ-2 | Only approved students and staff (USN or Staff ID) create, search and manage reports | PR, SY |
| OBJ-3 | Better discovery through search, filters and explainable match suggestions | PR, SY |
| OBJ-4 | Protected private details and a traceable claim process | PR, SY |
| OBJ-5 | Private communication and a documented, single-use QR handover | PR, SY |
| OBJ-6 | Administrator tools for approval, moderation, reporting and configuration | PR, SY |
| OBJ-7 | Evaluate usability, feasibility, security and societal usefulness through stakeholder feedback and testing | PR, SY |

For planning, private communication in OBJ-5 and the moderation and extended reporting parts of OBJ-6 are postponed (Section 15). These are deviations from the sources, pending guide approval (D-25, C-27).

### Course outcome mapping (PR)

| CO | Level | Evidence from this project |
|---|---|---|
| CO1 | Understand | Observation of current lost-property handling; stakeholder evidence |
| CO2 | Apply | Planning, survey, requirements, implementation, testing, documentation |
| CO3 | Apply | A useful, privacy-conscious service for the college community |
| CO4 | Analyze | Requirements, feedback, baseline, constraints, alternatives |
| CO5 | Evaluate | Feasibility, cost, resources, safety, privacy, sustainability, hosting |
| CO6 | Create | Working application demonstrated with stakeholder feedback incorporated |

---

## 4. Target Users and Roles

**Beneficiaries (PR):** students and staff who lose or find items. Secondary stakeholders are administration, security office, department representatives and staff holding found property.

| Role | Principal capabilities |
|---|---|
| Student | Register with USN; report, search, claim, message, receive notifications, confirm handover, give feedback, manage profile and sessions |
| Staff | Same core workflow using Staff ID; extra permissions may be granted |
| Moderator | Review reported content and suspicious activity; investigate assigned cases; record actions; escalate |
| Admin | Approve accounts; manage users, reports, claims, disputes, categories, locations, announcements, feedback, analytics, assigned investigations |
| Super Admin | Institution settings, administrators, security policies, backups, recovery, critical approvals, system configuration, security operations |

"Finder", "owner" and "claimant" are situations a user is in, not separate roles.

### Permission matrix (from PP; disputed cells are noted)
Y = allowed, C = conditional (own records or granted permission), N = denied.

| Capability | Student | Staff | Moderator | Admin | Super Admin |
|---|---|---|---|---|---|
| Register, log in, own profile and sessions | Y | Y | Y | Y | Y |
| Create Lost and Found reports | Y | Y | N | Y | Y |
| View own reports; edit while active | Y | Y | N | Y | Y |
| Search active reports (public fields) | Y | Y | Y | Y | Y |
| View private verification details (C-12) | C own | C own | N | C dispute | C dispute |
| Submit claim and answer questions | Y | Y | N | N | N |
| Review claims on own found item | Y | Y | N | Y all | Y all |
| Admin decision on claim; resolve dispute | N | C granted | N | Y | Y |
| Message within own claims | Y | Y | N | N | N |
| Read a private conversation, reason required and audited (C-13) | N | N | C reported | C dispute | Y |
| Approve registrations; import official list | N | N | N | Y | Y |
| Manage categories and locations | N | N | N | Y | Y |
| Publish announcements | N | C granted | N | Y | Y |
| Abuse reports, warnings, short suspensions | N | N | Y | Y | Y |
| Permanent ban, sensitive deletion | N | N | N | C request | Y approves |
| Analytics and exports | N | N | C limited | Y | Y |
| Matching weights and AI configuration (C-14) | N | N | N | C propose | Y |
| Security dashboard and incidents | N | N | C assigned | C assigned | Y |
| Manage admins, moderators, institution settings (C-15) | N | N | N | N | Y |
| Backup, restore, security policy changes | N | N | N | N | Y, re-auth; restore needs approval |

### Decisions affecting this matrix

| Point | Position | Status |
|---|---|---|
| Final claim decision | Admin decides after human review | CONFIRMED (essential workflow) |
| Finder's part | Reviews answers and records a recommendation | PROPOSED (D-11) |
| Admin access to private answers | Allowed for a claim under review, audited | PROPOSED (D-15, C-12) |
| Roles needed for the deadline | Student, Staff, Admin, Super Admin (bootstrap and settings). Moderator role defined, with no screens | PROPOSED |
| Messaging, announcements, moderation, analytics export, security and backup rows | Not built for 21 December; deviation pending guide approval (C-27) | POSTPONED |

**Access rules (Confirmed):** login is required for all application functions. Registration and password recovery are the necessary pre-login exceptions. The backend enforces permissions and object ownership on every protected operation, and denies by default.

---

## 5. Functional Requirements

The FR1 to FR23 numbering follows PP. The bracketed tier in each heading is the **source** tier. The table below is the planning scope for 21 December and overrides the tier for scheduling. Postponed source requirements are deviations pending guide approval (D-25, C-27). The detailed lists that follow keep the full source requirement.

| FR | In scope for 21 December | Postponed part | Status |
|---|---|---|---|
| FR1 | Student/staff registration, identity check using a synthetic CSV, manual review, admin approval | Import history screens; real list import until permitted | Workflow CONFIRMED; CSV detail PROPOSED; real data, email rule and ID formats PENDING |
| FR2 | Login, logout, Argon2id, server sessions, CSRF, rate limit and lockout, generic errors | Self-service password reset and change (stretch; admin-run reset script meanwhile) | Login CONFIRMED; sessions, CSRF, Argon2id ADOPTED; lockout detail and reset deferral PROPOSED, PENDING (D-25) |
| FR3 | TOTP for Super Admin only | User 2FA, recovery code screens | PROPOSED (D-16) |
| FR4 | Session expiry, inactivity timeout, logout revokes session | Session list, device limits, login history | Basic session protection PROPOSED detail of ADOPTED server sessions; listed parts POSTPONED |
| FR5 | Lost and Found forms, private details, image upload, view own reports | Rich editing | CONFIRMED |
| FR6 | 12 seeded categories, seeded placeholder locations, minimal admin add/disable | Full management screens | PROPOSED |
| FR7 | Keyword search, filters, pagination | Relevance sort | CONFIRMED |
| FR8 | Rule-based **and** NLP semantic matching, explainable hybrid result | Image similarity, tuning UI, match analytics, nightly recompute | CONFIRMED (D-03) |
| FR9 | Claim, private answers, human review, admin decision; finder review and a simple dispute flag | Escalation chains | Claim, private answers, admin decision CONFIRMED; finder role and dispute flag PROPOSED |
| FR10 | None | All messaging | POSTPONED; guide approval PENDING (D-25) |
| FR11 | Validated statuses, status history, expiry date stored | Expiry job, reminders, restore screens | PROPOSED |
| FR12 | QR handover with a documented camera fallback | None | QR and documented fallback CONFIRMED (D-04); fallback method and token lifetime PROPOSED, PENDING (D-04a, D-04b) |
| FR13 | Basic in-app notices (match, claim, decision, handover) | Email delivery, preferences, push | PROPOSED |
| FR14, FR15 | None | Announcements, feedback | POSTPONED |
| FR16 | Basic dashboard with real counts | Trends, exports | CONFIRMED (basic) |
| FR17 | Approvals, claim decisions, basic reference data | Institution settings UI (use configuration) | PROPOSED |
| FR18 to FR20 | None | Moderation, security operations, policies | POSTPONED |
| FR21 | Documented manual backup and one restore test | Backup management interface, automation | PROPOSED (C-20) |
| FR22 | Core privacy protections | Export and deletion workflows | POSTPONED (workflows only) |
| FR23 | Responsive, accessible forms | PWA, dark mode, multiple languages | PROPOSED |

### FR1 Registration and identity (Core)
- Student registration with USN; staff registration with Staff ID.
- Restricted to institutional email (PP, SY; PR does not state this, C-16). **Conditional:** enforced only after confirmation that all users have one and the domain is supplied; until then it is a configuration setting left unset.
- Admin imports the official list as CSV. **Conditional:** a real list is imported only with written or otherwise confirmed institutional permission (D-21); until then only synthetic data is used.
- A match marks identity as matched; final admin approval is still required.
- Non-matches go to manual review.
- Import history and duplicate/invalid row reporting (PP).
- The official list is never visible to ordinary users.

### FR2 Authentication (Core)
- Secure password hashing (C-07), secure cookie-based login (C-08).
- Password change; reset with single-use, time-limited token.
- Rate limiting, lockout (PP, SY), no account enumeration (PP).

### FR3 Two-factor authentication (Advanced)
- TOTP optional for users and **mandatory for Super Admin** (PR, PP).
- Recovery codes; re-authentication for critical actions.

### FR4 Sessions (basic Core; limits and risk levels Advanced)
- Active sessions with device/browser details, remote logout, logout-all.
- Configurable inactivity timeout and concurrent-device limit.
- Login history; report an unfamiliar login.
- In-app and email alerts for important security events.

### FR5 Reports (Core)

| Lost report fields (PR) | Found report fields (PR) |
|---|---|
| Item name, category | Item, category |
| Brand, colour | Known brand, colour |
| Distinguishing features, description | Description |
| Date and time lost | Date and time found |
| Last-seen location | Found location |
| Optional photograph | Photograph (mandatory or not: D-12) |
| Private notes | Current custody location, notes |

- Public fields are separated from private verification details.
- Images are validated, resized and compressed.
- Users manage their own reports; editing while active.

### FR6 Categories and locations (Core)
- 12 initial categories: (1) Electronics and gadgets, (2) Mobile phones and accessories, (3) Wallets and money, (4) ID cards and documents, (5) Bags and luggage, (6) Books and stationery, (7) Keys, (8) Watches and jewellery, (9) Clothing and accessories, (10) Sports equipment, (11) Water bottles and lunch boxes, (12) Other.
- Admin-managed categories and locations (building, floor, room), with safe deletion rules.

### FR7 Search (Core)
- Keyword; filters for category, Lost/Found type, date range, building/location, brand, colour, status.
- Sort by newest, oldest, relevance.
- Server-side pagination and indexes.

### FR8 Matching (rule-based and NLP CONFIRMED; image similarity POSTPONED)
- See Section 10.

### FR9 Claims (Core)
- Submit a claim; answer private verification questions.
- Finder review; admin intervention; approve, reject, escalate (final authority: C-11).
- Disputes with audit trail.

### FR10 Messaging (Advanced)
- Claim- or item-linked one-to-one chat; text and optional image.
- Timestamps, history, read/unread status, report message.
- Block user (PP, SY). Admin access only with authorisation, recorded reason and audit entry.

### FR11 Lifecycle (Core)
- Validated status transitions and status history.
- Default expiry 90 days, configurable; reminders; admin restore and archive.
- Expiry never silently erases records. Returned items accept no new claims.

### FR12 QR handover (source tier Advanced; CONFIRMED compulsory)
- Unique, single-use, time-limited token for approved claims only.
- Server-side validation of an authorised scan; no personal data in the QR.
- Records handover, sets Returned, writes audit entry.
- Reused or expired tokens fail. Camera fallback required (Section 13).

### FR13 Notifications (in-app and email Core; push Optional)
- In-app centre with unread count and preferences.
- Configurable SMTP email; failures logged and never block core use.

### FR14 Announcements (Advanced)
- Title, description, images or attachments, priority (Normal, Important, Urgent).
- Publication and expiry dates; audience (all, students, staff, selected groups).
- Read receipts, editing, archive, history.

### FR15 Feedback (Advanced)
- After a completed return: 1 to 5 stars, written feedback or problem report (PR).
- One per participant per transaction (assumption on "per participant", D-13); admin moderation.

### FR16 Dashboards and analytics (basic Core; trends and exports Advanced)
- Role-specific dashboards using real database data.
- Metrics (PR): registrations, Lost/Found reports, returns, pending claims, disputes, category and location patterns, monthly trends, return rate, average time to return, matching outcomes, user activity.
- Filters; PDF and Excel export.

### FR17 Administration (Core)
- User management and approvals, reports, claims, categories, locations.
- Configurable institution name, logo, departments, locations, contact details, registration rules. **Conditional:** real values, logo and rules are used only once confirmed and permitted (D-20); until then marked placeholders.

### FR18 Moderation (Advanced, simplified)
- Abuse reports, warnings, suspensions, bans, appeals; Super Admin approval for critical actions.

### FR19 Security operations (tier disputed, C-06)
- Five incident levels (PR): Informational, Low, Medium, High, Critical.
- Assign, investigate, document, escalate, resolve; timeline.
- Predefined **reversible** automated protections; humans approve sensitive decisions.

### FR20 Security policy management (Optional)
- Database-backed policies with version history and approval.

### FR21 Backup and recovery (Advanced)
- Daily and manual backups, retention, history, integrity check.
- Controlled restore with Super Admin approval. "Successful" only after verification.

### FR22 Privacy (Advanced)
- Profile edit, notification preferences, export of eligible data, deactivation.
- Deletion request: review pending disputes, retain only operationally necessary records, anonymise or delete the rest.

### FR23 User experience (responsive Core; PWA and dark mode Advanced)
- Responsive layout, sidebar and bottom navigation (PP).
- PWA manifest and offline fallback; no unnecessary personal data cached.
- Dark mode and i18n-ready strings (PP; SY mentions both).

---

## 6. Non-Functional Requirements

| ID | Area | Requirement | Verification |
|---|---|---|---|
| NFR-1 | Security | OWASP ASVS-aligned controls (PP); server-side RBAC | Security and negative authorisation tests |
| NFR-2 | Privacy | Private data never returned by public endpoints; configurable retention | Leakage tests |
| NFR-3 | Reliability | Core works without AI, email, push | Tests with each disabled |
| NFR-4 | Performance | **Design target:** p95 under 500 ms for indexed list/search at a few hundred concurrent users | Load test; report measured values |
| NFR-5 | Scalability | Designed for 5,000+ registered accounts; this is not concurrent capacity | Schema and index review |
| NFR-6 | Maintainability | Layered backend, linting, formatting, migrations, tests | CI and review |
| NFR-7 | Accessibility and usability | WCAG AA contrast, labels, keyboard use, clear errors, loading and empty states | Manual audit; user tasks |
| NFR-8 | Portability | Docker support; environment-driven configuration; replaceable storage and email | Clean-machine setup |
| NFR-9 | Cost | Open-source and free tiers only | Dependency and service review |
| NFR-10 | Auditability | Critical actions and private access are logged | Audit log tests |
| NFR-11 | Honesty | Documentation describes only verified features | Final checklist |

**Within the deadline:** NFR-1, 2, 3, 9, 10 and 11 are checked for the essential workflow, including a run with the NLP model disabled. NFR-4 and NFR-5 remain design targets: no load test is scheduled, so no performance or capacity result may be claimed. NFR-7 gets a short manual check. NFR-8 is met by documented local setup.

---

## 7. Technology Stack

| Layer | Technology | Source | Status |
|---|---|---|---|
| Frontend | React with JavaScript and JSDoc | All; PP | ADOPTED |
| Build and routing | Vite, React Router | PP, SY | PROPOSED |
| Other frontend libraries | TanStack Query, react-i18next, vite-plugin-pwa | PP, SY | POSTPONED |
| Backend | Python Flask REST API, `/api/v1` | All | ADOPTED |
| Python / Node | Python 3.11+, Node.js 20+ | PP, SY | PROPOSED; installed versions PENDING (D-22) |
| Database | MySQL 8, InnoDB, utf8mb4 | All | ADOPTED |
| ORM and migrations | Flask-SQLAlchemy, Flask-Migrate | PP, SY | ADOPTED |
| Authentication | Server-side cookie sessions with CSRF protection | SY; one of two PP options | ADOPTED (C-08) |
| Password hashing | Argon2id | PP, SY; allowed by PR | ADOPTED |
| Validation | Marshmallow | PP option | PROPOSED (D-07); generated OpenAPI postponed |
| Rate limiting, 2FA | Flask-Limiter, pyotp | PP, SY | PROPOSED |
| Jobs | APScheduler; no Celery or Redis. Added only when a scheduled job is built | PP, SY | ADOPTED |
| Rule matching | Weighted rules (approach); TF-IDF (e.g. scikit-learn) and RapidFuzz (libraries) | PP, SY | Approach CONFIRMED; libraries PROPOSED |
| NLP | Lightweight pretrained semantic similarity; sentence-transformers with all-MiniLM-L6-v2, run locally | PP, SY | Approach CONFIRMED; library and model PROPOSED pending the feasibility checkpoint |
| Image similarity | Not used | | POSTPONED |
| Images and QR | Pillow, qrcode; a maintained browser QR scanning library (to be chosen) | PP, SY (generation) | PROPOSED |
| Exports | openpyxl, ReportLab | PP, SY | POSTPONED |
| File storage | Local, behind a storage abstraction | PR, PP | ADOPTED |
| Email | Console/file logging; Gmail SMTP later | PR, PP, SY | PROPOSED (D-19) |
| Deployment | Local demonstration; online optional | PP, SY | ADOPTED |
| Testing | pytest for backend and appropriate frontend tests; Vitest, React Testing Library and a manual end-to-end script | PP, SY | pytest and frontend testing ADOPTED; named frontend tools PROPOSED |
| Heavier test tools | Playwright, Locust, OWASP ZAP | PP, SY | POSTPONED |
| Security checks | pip-audit, npm audit, Bandit if available | PP, SY | PROPOSED |
| Containers | Docker Compose | PR, PP, SY | PROPOSED optional |

### Hardware and platform (SY, planning figures)
64-bit Core i3 / Ryzen 3 or better; 8 GB RAM recommended; 10 GB free disk; 1366 x 768 display; network access; Windows 10/11, Ubuntu or macOS; latest Chrome, Edge or Firefox; camera-equipped device for QR scanning; optional college lab server or free-tier host.

### Deployment candidates (PP; current terms **not verified**)

| Component | Candidates | Check before use |
|---|---|---|
| Frontend | Netlify, Vercel, Cloudflare Pages, GitHub Pages | Build and bandwidth limits |
| Backend | Render, Railway, Fly.io, PythonAnywhere, lab machine or VPS | Sleep, RAM, disk, cost |
| MySQL | Aiven, TiDB Cloud (compatible), Clever Cloud, self-hosted | Storage, connections, inactivity, compatibility |
| Files | Local; Cloudflare R2, Backblaze B2, Supabase Storage | Quotas, card requirement |
| Email | Gmail SMTP, Brevo | Send limits |

---

## 8. System Architecture

```mermaid
flowchart LR
  U[Browser / PWA: React] -->|HTTPS, /api/v1| API[Flask REST API]
  API --> SVC[Services]
  SVC --> REPO[Repositories]
  REPO --> DB[(MySQL)]
  SVC --> FS[Storage adapter]
  SVC --> MAIL[Email adapter]
  SVC --> MATCH[Matching module]
  MATCH -->|semantic similarity, rules-only fallback| ML[Local NLP model]
  JOBS[APScheduler] --> SVC
```

- **Layering (PP):** routes, services, repositories, models; shared auth, storage, notifications, audit and error handling.
- **Folder structure (PP):** `frontend/`, `backend/` (with `app/`, `migrations/`, `tests/`), `ai/`, `database/`, `docs/`, `scripts/`, `deployment/`, plus environment example, ignore file, Compose file and README. This is a proposal; no repository was inspected.
- **Jobs (PP):** expiry sweep, reminders, daily backup, match recomputation, notifications. All are postponed; matching runs when a report is created or edited (PROPOSED).
- **Email adapter:** logs to console or file for the deadline.

### Module dependency order (PP)

| Module | Depends on |
|---|---|
| Auth and RBAC | Configuration, database, migrations |
| Registration; reference data | Auth |
| Reports, images, storage | Registration, reference data |
| Search, lifecycle, matching | Reports |
| Claims and verification | Matching (a match link is optional) |
| Handover, messaging | Claims |
| Feedback | Handover |
| Notifications, moderation, backup, privacy | Auth |
| Security operations | Moderation |
| Analytics | Reports, claims |
| Audit logging, errors | Cross-cutting; build early |

### API plan (PP, representative; prefix `/api/v1`)

This is the full source plan. For the deadline build only Auth (without `refresh`; password reset is stretch), Registration, Users (approval status), Reference, Reports, Matching (read), Claims, Handover, Notifications (list, read), a dashboard overview, audit log read and Files.

| Module | Endpoints |
|---|---|
| Auth | `POST /auth/{register,login,logout,forgot-password,reset-password,change-password,reauth}` (`refresh` dropped under server sessions), `POST /auth/2fa/{setup,verify}` |
| Sessions | `GET /me/sessions`, `DELETE /me/sessions/{id}`, `POST /me/sessions/logout-all`, `GET /me/login-history`, `POST /me/login-history/{id}/report` |
| Users | `GET,PATCH /me`, `GET /me/export`, `POST /me/deletion-request`, `GET /admin/users`, `PATCH /admin/users/{id}/status` |
| Registration | `GET,POST /admin/identity-imports`, `GET /admin/registrations`, `POST /admin/registrations/{id}/{approve,reject}` |
| Reference | `GET /categories`, `GET /locations`, admin create/update/delete |
| Reports | `GET,POST /reports`, `GET,PATCH /reports/{id}`, `POST /reports/{id}/{images,archive}`, `GET /me/reports` |
| Matching | `GET /reports/{id}/matches`, `POST /matches/{id}/feedback`, `GET,PUT /admin/matching/config`, `POST /admin/matching/config/reset`, `GET /admin/matching/analytics` |
| Claims | `POST /claims`, `GET /claims/{id}`, `POST /claims/{id}/{answers,decision,escalate}`, `GET /admin/claims`, `POST /admin/claims/{id}/resolve` |
| Handover | `POST /claims/{id}/handover-token`, `POST /handover/scan`, `GET /claims/{id}/handover` |
| Messaging | `GET /claims/{id}/conversation`, `POST /conversations/{id}/messages`, `POST /messages/{id}/{read,report}`, `POST /users/{id}/block` |
| Notifications | `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all`, `GET,PUT /me/notification-preferences` |
| Announcements | `GET /announcements`, `POST /announcements/{id}/read`, admin CRUD |
| Feedback | `POST /claims/{id}/feedback`, `GET /me/feedback`, `GET /admin/feedback` |
| Moderation | `POST /abuse-reports`, `GET /moderation/reports`, `POST /moderation/actions`, `POST /appeals`, `GET /admin/approvals`, `POST /admin/approvals/{id}/decide` |
| Security | `GET,POST /security/incidents`, `PATCH /security/incidents/{id}`, `GET /security/policies`, `PUT /security/policies/{key}` |
| Analytics | `GET /analytics/{overview,trends,export}` |
| Operations | `GET,POST /admin/backups`, `POST /admin/backups/{id}/{verify,restore-request}`, `GET /admin/audit-logs`, `GET,PUT /admin/institution` |
| Files | `GET /files/{id}` (authorised streaming) |

**Conventions:** JSON, consistent error envelope with machine-readable code, `page` and `page_size` pagination.

---

## 9. Database Requirements

### Design rules (PP)
- InnoDB, utf8mb4 (ADOPTED); BIGINT keys (PROPOSED, D-08).
- Foreign keys RESTRICT by default; CASCADE only for owned child rows.
- `created_at` and `updated_at`; soft delete for users and reports.
- Indexes on (`report_type`, `status`, `category_id`, `created_at`) and (`location_id`, `status`); FULLTEXT on name and description.
- Append-only audit log, using a database user without UPDATE/DELETE on it.
- Migrations, constraints and transactions; same schema locally and in cloud.

### Tables for the 21 December build (PROPOSED, D-08)

| Group | Tables |
|---|---|
| Identity | users, user_profiles, official_identity_records, registration_approvals, active_sessions |
| Reference | categories, buildings, locations |
| Items | reports, report_private_details, item_images, item_embeddings, item_status_history |
| Matching | match_suggestions |
| Claims | claims, verification_questions, verification_answers, claim_decisions, handover_tokens, handover_records |
| Support | notifications, audit_logs |

That is 22 tables. Login lockout counters and the Super Admin TOTP secret are columns on `users`. Matching weights live in configuration for this release. Other source tables are added only with their postponed features.

### Proposed entities (PP, full list)

| Group | Tables | Count |
|---|---|---|
| Identity | users, user_profiles, official_identity_records, identity_import_batches, registration_approvals, active_sessions, login_history, password_reset_tokens, recovery_codes | 9 |
| Institution | institution_settings, departments, courses, buildings, locations, categories | 6 |
| Items | reports, report_private_details, item_images, item_embeddings, item_status_history | 5 |
| Matching | match_suggestions, matching_config_versions | 2 |
| Claims | claims, verification_questions, verification_answers, claim_decisions, handover_tokens, handover_records | 6 |
| Messaging | conversations, conversation_participants, messages, message_attachments, user_blocks | 5 |
| Engagement | notifications, notification_preferences, announcements, announcement_reads, feedback | 5 |
| Governance | abuse_reports, moderation_actions, appeals, approval_requests, audit_logs, security_incidents, incident_events, security_policies, security_policy_versions | 9 |
| Operations | backups, backup_events, privacy_requests, data_exports, job_runs | 5 |
| **Total** | | **52** |

PP says "roughly 30" tables, but its own list totals 52 (C-09).

**Key relationships:** users 1:1 user_profiles; reports belong to a user, category and location; reports 1:1 report_private_details; match suggestions are unique per (lost, found) pair; claims link reports and optionally a match; conversations belong to claims; locations belong to buildings.

**PR versus PP modelling:** PR expects separate Lost and Found report entities and student/staff profiles. PP merges each pair using a type field (C-10).

### Report lifecycle

| Status (PR) | Meaning |
|---|---|
| Reported / Active | Created and visible to eligible users |
| Claim Requested | At least one claim submitted |
| Under Verification | Finder and/or admin checking |
| Approved | Claim accepted; handover can be arranged |
| Returned | Handover completed; no new claims |
| Rejected / Disputed | Rejected or needs review |
| Expired / Archived | Active period passed or archived |

**PROPOSED transitions (D-09, C-17):**

| Object | Transitions |
|---|---|
| Report | Active → Claim Requested → Under Verification → Approved → Returned. Rejection of the last open claim returns the report to Active. Active → Expired / Archived |
| Claim | Submitted → Finder reviewed (optional) → Approved or Rejected; Rejected → Disputed → Approved or Rejected (admin) |

Report and claim status are kept separate. Only a successful handover can set Returned.

---

## 10. AI-Assisted Matching Requirements

**CONFIRMED (D-03):** the final demonstration shows both rule-based weighted matching and NLP semantic similarity, combined into an explainable hybrid result. No large model is trained. Image similarity is not implemented for this deadline.

### Pipeline
1. Candidate filter: opposite type, eligible status, category, found date on or after lost date within a configurable gap.
2. Rule-based score. Built first; always available.
3. NLP semantic similarity on item name and description using a lightweight pretrained model (all-MiniLM-L6-v2 recommended).
4. Hybrid combination.
5. Output: score, band, per-attribute contributions, semantic similarity, explanation, disclaimer.

Runs on report creation and edit. Nightly recompute (PP) is postponed.

### Hybrid formula (PROPOSED, PENDING YOUR APPROVAL, D-27)

| Component | Calculation |
|---|---|
| Item name (25%) | Average of fuzzy/TF-IDF similarity and semantic similarity |
| Description (25%) | Average of TF-IDF similarity and semantic similarity |
| Category, colour and brand, location, date (50%) | Rules only |
| Model unavailable | Name and description use rules only; the result is labelled "rules only" |

PP says embeddings "replace or blend with" TF-IDF. The 50:50 blend is a proposed starting formula. It has not been tested or validated. Cosine values are limited to the range 0 to 1 before scaling.

### First-session NLP feasibility checkpoint (Session 1, 5 December)

| Check | What is done | Passes when | Record |
|---|---|---|---|
| Installation | Install the NLP library and dependencies on the development/demo machine | Library imports without error | Versions, errors, time taken |
| Model download | Download all-MiniLM-L6-v2 once (internet needed; free) | Model files are saved locally | Size and location |
| Offline loading | Disconnect the network and load the model from local files | Loads with no network request succeeding or needed | Load result and time |
| Memory usage | Measure process memory before and after loading and during inference, with the app's other services running | Fits the machine's available RAM without instability | Measured values and total RAM |
| Sample semantic similarity | Compare synthetic pairs, e.g. "black leather wallet" with "dark leather purse", and with "steel water bottle" | The related pair scores clearly higher than the unrelated pair | Actual scores |

**If any check fails or looks infeasible: stop, report the finding with the recorded evidence, and wait for your decision.** Work does not continue to the next session on an assumed fix, a substitute model or rules alone. This one sample is a smoke test, not an accuracy result.

If the checkpoint cannot be finished within Session 1's 2 hours, that is also reported.

### Running conditions

- Embed public text fields only. Private verification details are never used in explanations.
- Store embeddings with the model version; recompute only when text changes.
- Rule-based matching must keep working if the model is missing. The UI shows NLP as unavailable.
- The rules-only fallback protects a running system; it does not satisfy the confirmed demo requirement for NLP, which is never dropped or simulated without your decision.

### Initial weights (consistent across PR, PP, SY)

| Attribute | Weight |
|---|---|
| Item name | 25% |
| Description | 25% |
| Category | 15% |
| Colour and brand | 15% |
| Location | 10% |
| Date | 10% |

### Bands (consistent)

| Score | Label |
|---|---|
| 85 to 100 | Very strong match |
| 65 to 84 | Good match |
| 40 to 64 | Possible match |
| Below 40 | Hidden by default |

### Rules
- Weights and thresholds are configurable, versioned and resettable; weights normalise to 100%. For the deadline they live in configuration; versioning, reset and tuning screens are postponed (deviation, C-27).
- Show score, band, matching, conflicting and missing attributes, and an explanation.
- Mandatory disclaimer: "AI-generated matches are suggestions only and do not establish ownership."
- No automatic approval, retraining or live configuration change.
- Reports without photographs are matched normally.
- Unavailable models are shown as unavailable; rule-based matching continues.
- Record claim outcomes for suggestions. Dismissal, timing and distribution analytics (PR) are postponed.
- Report accuracy only from a documented labelled evaluation set, stating whether it is synthetic or real.

### Details (PROPOSED, D-10)
Colour 7.5% and brand 7.5%; equal category passes the filter, and "Other" may match any category with a zero category score; 30-day configurable date gap; scores rounded to integers. With an equal-category filter, the category weight mainly separates the "Other" cases.

---

## 11. Authentication and Security Requirements

| ID | Requirement | Source |
|---|---|---|
| SEC-1 | Argon2id password hashing (ADOPTED) | All |
| SEC-2 | HttpOnly, Secure, SameSite cookies with CSRF protection | PP, SY; secure cookies and CSRF in PR |
| SEC-3 | Server-side revocable sessions; new session ID at login; expiry and inactivity timeout (ADOPTED; replaces PP's refresh-token design) | PP, SY |
| SEC-4 | Single-use, expiring, hashed reset tokens | PR, PP |
| SEC-5 | Per-IP and per-account rate limits, backoff, temporary lock, generic responses | PP |
| SEC-6 | TOTP, recovery codes, mandatory for Super Admin, re-auth for critical actions | PR, PP |
| SEC-7 | Permission registry, route checks, object-level checks, deny by default | PP |
| SEC-8 | Input validation, parameterised queries, output escaping | PR, PP |
| SEC-9 | CSP, HSTS, nosniff, frame protection, Referrer-Policy, CORS allow-list | PP |
| SEC-10 | Upload MIME and magic-byte checks, re-encoding, size limits, random names, storage outside web root, authorised file serving | PR, PP |
| SEC-11 | High-entropy, hashed, single-use, expiring QR token without personal data | PR, PP, SY |
| SEC-12 | Claim-bound chat; reasoned and audited privileged access | PR, PP, SY |
| SEC-13 | Append-only audit log with before/after values; hash chaining optional | PP |
| SEC-14 | Secrets in environment variables, never in source or logs | PR, PP |
| SEC-15 | One-time Super Admin bootstrap; forced password change and 2FA enrolment | PP |
| SEC-16 | Risk signals mapped to notify, step-up, restrict, escalate; location data advisory only | PP |
| SEC-17 | Backup checksum, compression, optional encryption, restore test in scratch database | PP |
| SEC-18 | Dependency and static analysis checks | PP, SY |
| SEC-19 | No real student data, uploads or backups in Git | PP, SY |

### Protections that are not cut to save time
SEC-1, 2, 3, 5, 7, 8, 10, 11, 14 and 19; Super Admin TOTP (SEC-6, SEC-15; source requirement, scheduling PROPOSED under D-16); audit logging of approvals, claim decisions, private-data access and handovers (SEC-13); a manual backup with one restore test (SEC-17, reduced). Recommended headers (SEC-9) are set where they apply locally. SEC-4 applies when password reset is built. SEC-12 and SEC-16 belong to postponed features.

### Test coverage required
SQL injection, XSS, CSRF, brute force, rate limits, lockout, IDOR, privilege escalation, malicious uploads, session revocation, QR reuse and expiry, private-data leakage. For the deadline these are focused tests on the essential workflow, not a full security assessment. Use synthetic data in development; no destructive tests on production records.

---

## 12. Lost and Found Reporting Workflow

| Step | Action | Result |
|---|---|---|
| 1 | User registers with USN or Staff ID | Pending account |
| 2 | Official-list match, or manual review | Identity result |
| 3 | Admin approves or rejects | Active account if approved |
| 4 | User logs in | Role-based access |
| 5 | User submits Lost or Found form | Public and private data stored separately |
| 6 | Image checked and processed | Safe stored file |
| 7 | Report becomes Active immediately (PROPOSED, D-09) | Searchable; expiry date stored |
| 8 | Rule-based and NLP matching run | Explainable hybrid suggestions and in-app notice |
| 9 | Others search and filter | Possible claim |
| 10 | Reminders, then expiry (POSTPONED; deviation pending guide approval, C-27) | Source requirement retained |

Steps 1 and 2 are conditional where they depend on the institution: the email-domain restriction, real identity-list matching and institution-specific ID formats apply only after confirmation and permission (D-20, D-21, C-16). The demo uses synthetic data.

---

## 13. Claim Verification and QR Handover Workflow

```mermaid
flowchart TD
  A[Claim with private answers] --> B[Finder reviews and recommends]
  B --> C{Admin decision}
  C -->|Rejected| E[Optional dispute, admin resolves]
  E -->|Upheld| D[QR token issued]
  C -->|Approved| D
  D --> F[Camera scan, or proposed typed-code fallback]
  F --> G{Server validation}
  G -->|Valid| H[Handover recorded, Returned, audit entry]
  G -->|Used, expired, unauthorised| I[Refused and logged]
```

The finder-recommendation and dispute steps in the diagram, and the typed-code method, are proposals.

### Claim rules

| Rule | Status |
|---|---|
| Private verification answers required | Confirmed |
| Human review and admin decision | CONFIRMED |
| Match score never approves or proves ownership | CONFIRMED |
| Finder writes the verification questions and records a recommendation; admin decides even if the finder does not respond | PROPOSED (D-11) |
| Many claims per item allowed, only one approved; a Lost report is not required to claim | PROPOSED (D-11) |
| Admin cannot decide a claim in which they are a party | PROPOSED |
| Finder and claimant private chat (PR, PP, SY) | POSTPONED (D-25) |

### QR rules

| Rule | Status |
|---|---|
| QR generated only after a claim is approved | CONFIRMED |
| Unpredictable, single-use, expiring token | CONFIRMED |
| Server-side validation | CONFIRMED |
| Successful handover sets the report to Returned | CONFIRMED |
| Reused or expired tokens fail | CONFIRMED |
| No personal or private information in the QR | CONFIRMED |
| A practical camera fallback is documented | CONFIRMED requirement |
| Token lifetime of 24 hours | **PROPOSED, PENDING YOUR APPROVAL** (D-04a). Sources and your decision require expiry; neither approves a duration |
| Token from a cryptographic random generator; only its hash stored; consumed in one atomic transaction | PROPOSED (hash storage per PP, SY) |
| Owner shows the QR; the finder, custodian or admin scans while logged in | PROPOSED (D-11) |
| Issuing a new token cancels the earlier one; only the approved claimant or admin can issue it | PROPOSED |
| Item in office custody: admin scans; any matching Lost report is closed with the Found report | PROPOSED |

### Fallback when camera scanning is unavailable

**Method: PROPOSED, PENDING YOUR APPROVAL (D-04b).** Only the need for a documented fallback is confirmed.
1. The owner's screen shows the same random token as a copyable or typeable code under the QR.
2. The authorised scanner enters it on the handover page.
3. The server applies identical checks: authorisation, approval, expiry and single use.
4. The audit entry records the method as "manual entry".
5. There is no "mark as returned" button that bypasses the token. An expired token is replaced by issuing a new one.

Browsers generally allow camera access only on HTTPS or `localhost`. A phone opening a plain-HTTP laptop address may be refused, so rehearse the demo setup early; a laptop webcam on `localhost` or the proposed typed entry (D-04b) are the backups.

The system records a physical handover; it cannot verify the item itself (SY).

---

## 14. Notifications and Administrative Features

### Notification events (PR)

| Event | In-app | Email |
|---|---|---|
| Possible match | Required | Configurable |
| New claim; approval or rejection | Required | Configurable |
| New message | Required | Configurable |
| Handover confirmation | Required | Configurable |
| Expiry reminder | Required | Configurable |
| Account approval | Required | Configurable |
| Security event | Required | Required by PR security section |
| Announcement | Required | Configurable |

**For the deadline (PROPOSED; email deferral needs guide approval, C-27):** in-app notices for possible match, new claim, decision and handover. Email is written to a log. An unapproved applicant learns the outcome by trying to log in or asking the admin.

### Administrative features

Planned for the deadline (PROPOSED beyond the confirmed approval, decision, audit history and dashboard): accounts, minimal reference data, claim decisions, basic dashboard and a read-only audit history. Everything else below is postponed.

| Area | Features | Tier (PP) |
|---|---|---|
| Accounts | CSV import, approvals, user status | Core |
| Reference data | Categories, locations, institution settings | Core |
| Claims | Review and disputes | Core |
| Dashboard | Real counts: pending approvals, reports by status, pending claims, returns | Core |
| Announcements, feedback | Publishing and moderation | Advanced |
| Moderation | Abuse reports, sanctions, appeals, approvals | Advanced |
| Analytics | Trends, PDF/Excel | Advanced |
| Backups | Create, verify, restore | Advanced |
| Security operations | Incidents | Disputed, C-06 |
| Policies | Versioned configuration | Optional |

---

## 15. Core vs Optional vs Advanced Features

These are **application features**. Academic and report deliverables are listed separately in Section 20.

### Essential workflow (CONFIRMED priority)

| # | Capability | PR | PP | SY |
|---|---|---|---|---|
| 1 | Student/staff registration | P1 | Core | Core |
| 2 | Admin approval | P1 | Core | Core |
| 3 | Secure login and role-based access | P1 | Core | Core |
| 4 | Lost and Found report creation | P1 | Core | Core |
| 5 | Image upload | In forms | Core | Core |
| 6 | Search and filters | P1 | Core | Core |
| 7 | Rule-based matching | Fallback | Core | Core |
| 8 | NLP semantic similarity | P2 | Optional | Optional |
| 9 | Explainable hybrid suggestions | P2 | Part of matching | Part of matching |
| 10 | Claims with private answers | P1 | Core | Core |
| 11 | Human review and admin decision | P1 | Core | Core |
| 12 | QR handover | P2 | Advanced | Advanced |
| 13 | Returned status and audit history | P1 | Core | Core |
| 14 | Basic admin dashboard | P1 | Core | Core |

### Supporting items required with the workflow (PROPOSED; essential protections themselves are CONFIRMED as not to be removed)
Server-side permission checks, CSRF, rate limiting, upload hardening, private-data separation, Super Admin TOTP, basic in-app notices, seeded categories and locations, responsive layout, manual backup and restore test.

### Optional, only if all essentials work
Password reset with logged email; report editing improvements; expiry job; real SMTP email.

### Postponed

Postponed for planning purposes. Your decision sets the build plan; it does not change the source requirements. **Each source requirement below is a deviation, and guide approval is required before the revised acceptance criteria are finalised (D-25, C-27).** "Your decision" means you listed it to be postponed unless all essentials work; other rows are my proposals.

| Feature | Source tier | Reason |
|---|---|---|
| Image similarity | PR P3; PP, SY optional | Your decision |
| Private messaging (basic and advanced) | PR P2; PP, SY advanced | Advanced messaging: your decision. Basic messaging: proposed (D-25) |
| Web push | PP, SY optional | Your decision |
| Full moderation and appeals | PP, SY advanced | Your decision |
| Security operations dashboard | PR P3 | Your decision |
| Security policy versioning | PR P3; PP, SY optional | Your decision |
| Complex analytics, PDF/Excel | PR P2/P3; PP, SY advanced | Your decision |
| Multi-campus | SY future | Your decision; outside current scope |
| Backup management interface and automation | PP advanced | Your decision; manual backup kept |
| Privacy export and deletion workflows | PP advanced | Your decision; core protections kept |
| Expiry job and reminders | PR P2; PP, SY core | Not essential to the demo |
| Email delivery | PR P2; PP, SY core | Not essential to the demo |
| Announcements, feedback | PR P2; PP, SY advanced | Not essential to the demo |
| User 2FA, session management screens | PP, SY advanced | Not essential to the demo |
| PWA, dark mode, multiple languages | PR P2 (PWA); PP, SY advanced | Not essential to the demo |
| Load testing and performance regression | PR P3; PP phase D | No time; no claims made |
| Cloud storage, online deployment | Optional | Local demo first |

### Feasibility assessment
This is my judgment, not a measurement: the essential workflow, including both matchers and QR, is **very tight for 30 hours** from an empty starting point. I have not inspected any existing code, so existing work is not counted. The schedule in Appendix C assumes a prepared machine, established libraries, simple screens and any coding assistance your guide permits.

---

## 16. Project Limitations
- Single institution only.
- Identity matching depends on an accurate, available official list.
- Match quality depends on report quality; no accuracy is validated yet.
- The planned release omits messaging, email delivery, expiry processing, announcements, feedback, PWA and other postponed items. These deviate from the source requirements, including the PR acceptance list, and await guide approval (C-27).
- The NLP model is pretrained and general-purpose; it is not tuned to college item descriptions.
- Optional models may not fit free-host memory.
- Free hosts may sleep, impose quotas, lose files or change terms; jobs and backups may be unreliable.
- Email delivery is limited by the provider.
- QR scanning needs a camera; handover is physical.
- No native app; PWA is postponed.
- Advanced and optional modules may not be completed.
- Performance and capacity figures are targets until measured.
- No stakeholder findings, test results or implementation evidence appear in the three documents.

---

## 17. Future Enhancements

| Enhancement | Source |
|---|---|
| Image similarity, consent-based weight tuning (NLP is now in scope) | SY (optional in PP) |
| Items postponed in Section 15, including messaging, email, expiry, PWA and feedback | PR, PP, SY |
| Web push; native Android and iOS apps | SY (push optional in PP) |
| Multiple languages, including Kannada | SY |
| College ID or ERP integration | SY |
| Full security operations dashboard and policy versioning | SY (PR P3) |
| Cloud object storage for uploads and backups | SY, PR |
| Multi-campus or multi-institution support (changes current scope) | SY |
| Advanced load and performance regression testing | PR |

---

## 18. Conflicts and Inconsistencies Between the Three Documents

Includes conflicts between documents, internal inconsistencies and material gaps. The positions are the sources'. "Current status" records your decisions and my proposals; a decision for the build does not correct the source documents. Recommendations date from the first review; where one differs from the current status, the status governs.

| ID | Issue | Positions | Recommendation |
|---|---|---|---|
| **C-01** | Number of contributors | PR: individual, subject to confirmation. PP: individual. SY: four students. PR also reports that the syllabus objective allows individual or up to four, while CIE describes batches of 3 to 4 | Confirm with Mr. Skanda K. If SY is the submitted team, revise PR and PP wording and assign work |
| **C-02** | Name and document type | SY uses NEXA TRACE; PR and PP use only the descriptive title. SY cover says "Report" but content is proposal-stage | Use "NEXA TRACE: College Lost & Found Management System"; confirm SY's correct label |
| **C-03** | What the primary matcher is | PR: NLP similarity with non-AI fallback. SY abstract: primarily NLP. SY 3.2, 5.5 and PP: weighted rules (TF-IDF, fuzzy), embeddings optional | Build rules and TF-IDF first; add one small embedding model if the guide expects it for AI & ML; align the abstract |
| **C-04** | NLP and image priority | PR: NLP is P2, image P3. PP, SY: both optional | NLP as first stretch goal; image later |
| **C-05** | Core status of QR, messaging, matching, expiry | PR puts all in P2. PP, SY make matching and expiry core; QR and messaging advanced. PR acceptance list requires messaging and QR; PP says QR is needed for acceptance | Make QR demo essential; keep messaging second wave and amend the acceptance list if dropped |
| **C-06** | Security operations tier | PR: P3. PP FR19: Advanced (simplified), but PP roadmap: Phase C. SY: Optional | Treat as Optional |
| **C-07** | Password hashing | PR: Argon2id or bcrypt. PP, SY: Argon2id | Argon2id |
| **C-08** | Session design | PP offers JWT cookies **or** server sessions, then describes rotating refresh tokens. SY says cookie sessions and lists no JWT library | Server-side sessions: simpler revocation. Remove or redefine `/auth/refresh` |
| **C-09** | Table count | PP says 44 reduced to about 30; its list totals 52 | Create tables only as phases need them; correct the claim |
| **C-10** | Data model | PR lists separate Lost and Found reports and profiles. PP merges them | Adopt PP's merged tables |
| **C-11** | Who approves a claim | PR: finder reviews, admin intervenes in problem cases. PP flow and SY diagram: finder **and** admin review. SY 5.6: finder reviews; admin can decide | Finder recommends, Admin gives final approval; or finder approves low-risk items with admin for valuables and disputes |
| **C-12** | Admin access to private details | PP matrix: dispute only. PP Phase A and SY workflow expect admin review of ordinary claims | Allow access to answers for assigned claim review, audited |
| **C-13** | Super Admin chat access | PR: only for reported issue or dispute. PP matrix: Super Admin unconditional, with reason and audit. SY: administrators need only a recorded reason | Require a report or dispute for everyone |
| **C-14** | Matching configuration authority | PR, SY: administrators configure. PP: Admin proposes, Super Admin adjusts | Follow PP |
| **C-15** | Institution settings authority | PR section 3: "authorized administrators"; PR role table and PP matrix: Super Admin | Super Admin only |
| **C-16** | Institutional email restriction | PP, SY require it; PR does not mention it | Confirm every student and staff member has one |
| **C-17** | Status model | PR: "Reported / Active" as one status. PP: Reported then Active after any required moderation. SY lists Active only. Moderation requirement undefined | Publish immediately as Active; moderate after reports of abuse |
| **C-18** | 2FA timing | PP FR3 is Advanced (Phase B), but its Super Admin bootstrap (Phase A) forces 2FA enrolment | Include Super Admin TOTP in Phase A |
| **C-19** | Roadmap structure | PR: nine phases and three priorities. PP: Phases 0 and A to D. SY: three tiers, no phases | Adopt Section 20 |
| **C-20** | Backup expectations | PR ranks advanced automation P3 yet requires tested backup and recovery for acceptance. PP, SY: Advanced | Script a manual backup and one restore test; automate later |
| **C-21** | Deployment emphasis | PR: local plus free-tier online where feasible. PP, SY: local demo primary; online lighter or optional | Local demo mandatory; online optional unless guide requires it |
| **C-22** | Security level schemes | PR: five incident severities. PP: four risk-response levels and unspecified incident severity | Keep as two separate scales if built |
| **C-23** | Features not in all documents | Dark mode, i18n, user blocking, lockout, appeals appear in PP and SY but not clearly in PR | Approve or drop each; keep lockout |
| **C-24** | SY structure | Contents list Methodology, Expected Outcome and Timeline, which have no matching sections; "Block Diagram" appears only as a Workflow Diagram. Existing/Proposed System, Module Description, Limitations and Future Scope are not listed. Page numbers and chapter numbering do not match | Correct before submission; add a real timeline |
| **C-25** | SY requirement omissions | SY 4.3 says optional 2FA without the Super Admin mandate; session management and privacy are only briefly covered | Align SY with the approved version of this document |
| **C-26** | Report form fields and photograph | PR: Lost photo is optional; Found report lists "photograph" without that word, plus time, custody location and notes; Lost report includes distinguishing features and private notes. SY: one common field list with an optional photograph, omitting distinguishing features and custody location | Use PR's fuller field lists; decide the Found photo rule (D-12); update SY |
| **C-27** | Planned scope versus source requirements | PR requires messaging, announcement management, and tested security, backup and recovery controls; PP and SY make expiry and email core. The plan postpones or reduces these and other items in Section 15 | Obtain guide approval before finalising the revised acceptance criteria (Appendix D) |
| **C-28** | Schedule versus academic plan | PR suggests a 15-week activity plan including stakeholder study and demonstration. The available window is 17 days | Ask the guide which evidence is required and whether it counts within the 30 hours |

### Current status of each conflict

| ID | Current status |
|---|---|
| C-01 | Individual CONFIRMED (D-01); SY correction or guide ruling PENDING |
| C-02 | PENDING (guide) |
| C-03 | Resolved for build by D-03: hybrid. Update SY, PP |
| C-04 | NLP required by D-03 (subject to the feasibility checkpoint); image similarity postponed |
| C-05 | QR CONFIRMED; messaging and expiry postponed for planning; guide approval PENDING |
| C-06 | Dashboard POSTPONED by your scope |
| C-07 | ADOPTED: Argon2id |
| C-08 | ADOPTED: server sessions; PP refresh-token text superseded |
| C-09 | PROPOSED: 22 tables for the deadline |
| C-10 | PROPOSED: merged tables |
| C-11 | Admin decision CONFIRMED; finder role PROPOSED |
| C-12 | PROPOSED; open until you approve |
| C-13 | Deferred with messaging; unresolved |
| C-14 | Deferred with configuration UI; unresolved |
| C-15 | PROPOSED: Super Admin only; no settings UI yet |
| C-16 | PENDING (institution confirmation); email restriction conditional |
| C-17 | PROPOSED (Section 9) |
| C-18 | PROPOSED, PENDING: Super Admin TOTP in scope |
| C-19 | Superseded by Section 20 on approval |
| C-20 | Reduced backup scope PROPOSED; guide approval PENDING |
| C-21 | ADOPTED: local first |
| C-22 | Deferred with security operations |
| C-23 | Lockout in scope (PROPOSED); others POSTPONED |
| C-24 | PENDING (SY correction) |
| C-25 | PENDING (SY correction) |
| C-26 | PROPOSED (D-12); SY correction PENDING |
| C-27 | Postponed for planning; guide approval PENDING |
| C-28 | PENDING (guide) |

### Source documents needing correction
- **SY:** team list (C-01); abstract and module text to describe hybrid matching (C-03); contents page and timeline (C-24); security and report fields (C-25, C-26); scope and priority table to match this revision.
- **PP:** NLP marked optional; session design; table count; roadmap.
- **PR:** priorities and acceptance checklist, if the guide agrees.

### Missing reference material
PP cites "sections 29 to 32", "section 44", "section 37" (a 13-step workflow) and a 44-table list. These come from a fuller specification that is **not among the three uploads** (D-05).

---

## 19. Assumptions Requiring My Approval

| ID | Decision | Position | Status |
|---|---|---|---|
| D-01 | Team | Individual; one developer | **CONFIRMED** |
| D-02 | Time | 30 application-development hours; deadline 21 December 2026 | **CONFIRMED** |
| D-03 | Matching | Rule-based and NLP, explainable hybrid; no image similarity | **CONFIRMED** |
| D-04 | QR handover | Compulsory; after approval only; single-use, expiring, server-validated; a documented fallback | **CONFIRMED** |
| D-04a | QR token lifetime | 24 hours | **PROPOSED, PENDING YOUR APPROVAL** |
| D-04b | Camera fallback method | Typed token code with identical server checks | **PROPOSED, PENDING YOUR APPROVAL** |
| D-05 | Fuller specification cited by PP | Until shared, the three documents govern | PENDING |
| D-06 | Frontend language | JavaScript with JSDoc | ADOPTED |
| D-07 | Validation and API docs | Marshmallow; short hand-written API notes | PROPOSED |
| D-08 | Data model and keys | MySQL 8 adopted; 22 merged tables; BIGINT | PROPOSED (database ADOPTED) |
| D-09 | Status transitions | Section 9 | PROPOSED |
| D-10 | Matching details | Section 10 | PROPOSED |
| D-11 | Claim and handover rules | Other proposed rules in Section 13 (admin decision is settled; lifetime and fallback are D-04a, D-04b) | PROPOSED |
| D-12 | Found report photograph | Optional but encouraged | PROPOSED |
| D-13 | Feedback rule | Decide when feedback is built | POSTPONED |
| D-14 | Sessions and hashing | Server sessions with CSRF; Argon2id | ADOPTED |
| D-15 | Privacy and authority | Audited admin access to answers under review; Super Admin owns settings | PROPOSED (source conflict) |
| D-16 | Security timing | Super Admin TOTP in scope; security operations dashboard postponed | TOTP PROPOSED; dashboard POSTPONED |
| D-17 | Jobs | APScheduler, no Celery or Redis | ADOPTED |
| D-18 | Hosting | Local demo (ADOPTED); college lab server availability | PENDING for server; online optional |
| D-19 | Email | Console/file logging; real account later | PROPOSED; account PENDING |
| D-20 | Institution-specific settings: name, logo, departments, locations, contacts, registration rules, USN and Staff ID formats, email domain | Marked placeholders until confirmed and permitted | PENDING |
| D-21 | Real identity-list import | Synthetic CSV only; real import conditional on confirmed permission | PENDING |
| D-22 | Development and demo machine: OS, installed tools, RAM, camera | Needed before the first session | PENDING |
| D-23 | Demo data | `is_demo` marker and visible banner | PROPOSED |
| D-24 | Retention periods and exportable data | Institution or guide ruling; nothing is auto-deleted meanwhile | PENDING |
| D-25 | Deviations from source requirements | Postpone messaging, email delivery, expiry processing, self-service password reset and the other items in Section 15 | Postponed for planning; guide approval PENDING |
| D-26 | What counts within the 30 hours | The 30 hours are application development: implementation, integration, testing, technical documentation. Academic deliverables are not budgeted in them | Development hours CONFIRMED; inclusion of academic deliverables PENDING |
| D-27 | Hybrid formula | 50:50 rule/NLP blend on name and description, as an unvalidated starting formula | **PROPOSED, PENDING YOUR APPROVAL** |
| D-28 | Synopsis team list and individual submission | Correct or confirm before submission | PENDING (guide) |

---

## 20. Recommended Implementation Phases

**No phase starts without your explicit approval.** Hours and dates are in Appendix C.

### Part A: Application development (30 hours)

| Phase | Work | Hours | Target date | Exit condition |
|---|---|---|---|---|
| 0 Foundation | Environment, skeleton, database connection, NLP feasibility checkpoint (Section 10) | 2 | 5 Dec | App and database run and all five NLP checks pass; otherwise stop for your decision |
| 1 Access | Schema, authentication, registration, approval, roles | 6 | 8 Dec | Approved user logs in; student blocked from admin functions |
| 2 Reports | Reports, image upload, search and filters | 4.5 | 11 Dec | Reports created and found |
| 3 Matching | Rules, then NLP and hybrid explanation | 4 | 13 Dec | Hybrid suggestion shown; works with model disabled |
| 4 Recovery | Claims, review, decision, QR, Returned, audit | 6 | 16 Dec | Lost-to-returned journey works |
| 5 Completion | Dashboard, notices, integration, tests, backup check | 4 | 18 Dec | Acceptance checklist run and recorded |
| 6 Documentation | Essential documents and demo script | 2.5 | 19 Dec | Documents match the build |
| Contingency | Defects only | 1 | 20 Dec | Submission package ready |
| **Total** | | **30** | | |

Tests are written within each phase. Submission is on Monday 21 December, with no development hours allocated that day.

### Part B: Academic and report deliverables (not application features)

Only technical documentation is budgeted in the 30 hours. Whether any academic deliverable counts within that limit is PENDING (D-26); none has hours allocated.

| Deliverable | Source | Treatment |
|---|---|---|
| Technical documentation (not an academic deliverable): README, setup steps, schema and API notes, test record, known limitations, demo script | PR, PP | In Session 12's 2.5 hours (document list PROPOSED) |
| Corrected synopsis | This review | PENDING; effort not budgeted |
| Full project report (PP mentions 33 sections, not listed in uploads), presentation, viva questions | PR, PP | PENDING guide requirements (D-26) |
| Stakeholder interviews or survey, baseline and feasibility analysis, feedback forms | PR, PP | PENDING permission and guide; real data only |
| Use-case, DFD, ER, architecture, deployment and state diagrams | PR, PP | PENDING which are required |
| Weekly log, Gantt chart, CO mapping, impact and sustainability discussion | PR, PP | PENDING |
| Installation, environment, security, testing, deployment, backup and troubleshooting guides | PP | Combined briefly; separate guides postponed |

The PR 15-week plan (introduction through final submission) cannot be followed literally in this window (C-28). Weeks already completed are not known.

### Course outcome note
Without genuine stakeholder activity, evidence for CO1, CO4 and CO6 (stakeholder feedback) will be weak. A short permitted interview early in the window is advisable, but no development hours are allocated to it (D-26).

### Stakeholder study (PR)
With guide approval and permission, consult students, teaching and non-teaching staff, security or reception, the person handling found property, and the guide or an administrator. Ask about current recording, storage, proof of ownership, delays, useful and private details, interface needs and acceptability.

---

## 21. Final Requirements Checklist

All boxes are intentionally unchecked.

### Approval gate
- [ ] PROPOSED items approved or amended
- [ ] PENDING items assigned an owner and a date
- [ ] Guide consulted on C-01 and C-28
- [ ] Guide approval obtained for postponed source requirements before acceptance criteria are final (D-25, C-27)
- [ ] D-04a, D-04b and D-27 decided by you
- [ ] This revision explicitly approved

### Functional coverage for 21 December
- [ ] FR1 Registration and approval
- [ ] FR2 Authentication (reset deferred)
- [ ] FR3 Super Admin TOTP (PROPOSED)
- [ ] FR5 Reports and images
- [ ] FR6 Categories and locations (basic)
- [ ] FR7 Search and filters
- [ ] FR8 Rule-based, NLP and hybrid matching
- [ ] FR9 Claims and decisions
- [ ] FR11 Statuses and history (basic)
- [ ] FR12 QR handover and documented fallback
- [ ] FR13 In-app notices (basic)
- [ ] FR16 and FR17 Dashboard and administration (basic)
- [ ] FR21 Manual backup and restore test
- [ ] FR23 Responsive layout

Postponed: FR4 screens, FR10, FR14, FR15, FR18 to FR20, FR22 workflows.

### Quality and evidence
- [ ] Permission tests for protected endpoints in the build
- [ ] Focused security tests from Section 11
- [ ] Matching tests, including missing fields and model unavailable
- [ ] Test outputs saved; only observed results reported
- [ ] No invented findings or figures; no paid services; no real data in the repository

---

# Appendices

## A. Confirmed Decisions

| ID | Confirmed |
|---|---|
| D-01 | Individual project, one developer. SY's four-student list is a documentation inconsistency to correct or confirm |
| D-02 | 30 application-development hours; planning date 4 December 2026; deadline 21 December 2026 |
| D-03 | Rule-based and NLP matching both required in the demo; explainable hybrid; rules work without the model; no large-model training; no image similarity |
| D-04 | QR handover compulsory: after approval only, secure, single-use, expiring, server-validated, sets Returned, no personal data, a practical fallback documented. The lifetime and fallback method are **not** included (D-04a, D-04b) |
| Scope | The 14-step workflow in Section 15 has priority; your listed items are postponed for planning unless all essentials work; essential security, privacy and integrity protections stay. Guide approval of deviations is not yet obtained |

**Adopted technical defaults** (ADOPTED, listed for reference): React with JavaScript and JSDoc; Flask REST API; MySQL 8 (InnoDB, utf8mb4); Flask-SQLAlchemy; Flask-Migrate; server-side cookie sessions with CSRF; Argon2id; APScheduler without Celery or Redis; weighted rules plus lightweight NLP; local storage behind an abstraction; local demo first; pytest and appropriate frontend tests.

## B. Remaining Pending Decisions

| ID | Needed | From | Needed by |
|---|---|---|---|
| D-04a, D-04b | Token lifetime; fallback method | You | With approval of this revision |
| D-27 | Hybrid 50:50 starting formula | You | Before Session 7 (13 Dec) |
| D-22 | Machine, installed tools, RAM, camera | You | Before Phase 0 |
| D-26 | Whether any academic deliverable or fieldwork counts within the 30 development hours | You, guide | Before Phase 0 |
| D-28 | Synopsis team list; individual submission allowed | Guide | As early as possible |
| D-25, C-27 | Approval of postponed source requirements | Guide | Requested by 8 Dec; required before acceptance criteria are final |
| C-28 | Required academic evidence | Guide | 8 Dec |
| D-20 | Confirmed, permitted institution settings | Institution | 8 Dec, else placeholders remain |
| D-21 | Permission for any real identity-list import | Institution | Before any real import; synthetic meanwhile |
| D-05 | Fuller specification, if any | You | Before Phase 0 |
| D-18 | Lab server availability | Institution | Optional |
| D-19 | Email account | You | Optional |
| D-24 | Retention and export rules | Institution, guide | Before real data is used |
| C-02, C-16 | Synopsis label; confirmation of institutional email before restricting registration | Guide, institution | Before submission; before enabling the restriction |

**Proposed items awaiting your approval:** D-04a, D-04b, D-07 to D-12, D-15, D-16 (TOTP), D-23, D-25, D-27, and other items marked PROPOSED.

## C. Realistic 30-Hour Implementation Schedule

Assumes approval by 5 December. If approval is later, hours are lost from the calendar and scope must be reviewed.

| Session | Date (Dec) | Hours | Work | Test or check |
|---|---|---|---|---|
| 1 | Sat 5 | 2 | Setup, skeleton, MySQL, **NLP feasibility checkpoint** | Installation, download, offline load, memory, sample similarity; stop and report if infeasible |
| 2 | Sun 6 | 3 | Migrations, Argon2id, sessions, CSRF, rate limit | Login and CSRF tests |
| 3 | Mon 7 to Tue 8 | 3 | Registration, synthetic CSV match, approval, roles, Super Admin TOTP (if approved) | Permission tests |
| 4 | Wed 9 to Thu 10 | 3 | Categories, locations, reports, private details, image upload | Upload and leakage tests |
| 5 | Fri 11 | 1.5 | Search, filters, pagination | Search tests |
| 6 | Sat 12 | 2 | Rule-based scoring and explanation | Scorer tests |
| 7 | Sun 13 | 2 | NLP similarity and hybrid result | Model-off fallback test |
| 8 | Mon 14 | 3 | Claims, private answers, finder review, admin decision, dispute | Access and transition tests |
| 9 | Tue 15 to Wed 16 | 3 | QR issue, scan, approved fallback method, Returned, audit | Reuse, expiry, unauthorised tests |
| 10 | Thu 17 | 1 | Basic dashboard and in-app notices | Manual check |
| 11 | Thu 17 to Fri 18 | 3 | Integration, end-to-end run, security checks, backup and restore | Appendix D |
| 12 | Sat 19 | 2.5 | README, notes, test record, demo script | Follow own setup steps |
| 13 | Sun 20 | 1 | Contingency; rehearsal | No new features |
| | Mon 21 | 0 | Submit | |
| **Total** | | **30** | | |

### Checkpoints

| Date | Must be true | If not |
|---|---|---|
| 5 Dec | All five NLP checks pass | Stop; report; await your decision |
| 8 Dec | Login, approval and roles work | Drop optional items; reduce screen polish and admin CRUD |
| 13 Dec | Reports, search and both matchers work | Simplify filters and screens; keep both matchers |
| 16 Dec | Full journey including QR works | Stop all other work; finish the journey; discuss shortfall with guide |
| 18 Dec | Feature freeze | Only fixes and documentation |

Compulsory items (both matchers, QR) are not cut. Security and privacy protections are not traded for time.

## D. Final Demonstration Acceptance Checklist

**Provisional.** Not final until the guide approves the deviations (D-25, C-27). Items marked (P) depend on your approval of a proposal.

- [ ] Student and staff register; admin approves; an unapproved account cannot log in
- [ ] (P) Super Admin signs in with TOTP
- [ ] A student is refused an admin function by the server
- [ ] Lost and Found reports are created, with an image upload; an invalid file is rejected
- [ ] Search and filters return the expected synthetic records
- [ ] A suggestion shows rule contributions, semantic similarity, final score, band and disclaimer, using the approved hybrid formula (P)
- [ ] With the NLP model disabled, rule-based matching still works and says so
- [ ] A claimant submits private answers that other users cannot read
- [ ] A claim is reviewed by a human; admin approves one claim and rejects another
- [ ] (P) Finder records a review recommendation
- [ ] No QR exists before approval
- [ ] QR scan succeeds and the report becomes Returned
- [ ] The same token fails a second time; an expired token fails (lifetime per D-04a)
- [ ] The documented camera fallback works with the same checks (P: typed code, D-04b)
- [ ] The QR content is only a random token
- [ ] A Returned item refuses new claims
- [ ] Audit history shows approval, decision and handover
- [ ] Basic dashboard shows counts from the database
- [ ] Demo data is labelled
- [ ] Application starts locally from written instructions
- [ ] Report and presentation claim only what was demonstrated or tested

## E. Risks to Completion by 21 December 2026

| Risk | Likelihood (judgment) | Mitigation |
|---|---|---|
| 30 hours is not enough for the essential scope | High | Checkpoints; simple screens; early escalation to guide |
| Approval or sessions slip in a 17-day window | Medium to high | Fix session dates now |
| Academic report, fieldwork and presentation compete with development time | High | Settle D-26 first |
| NLP install, model download, offline load or memory problems | Medium | Session 1 checkpoint; stop and report for your decision |
| Environment setup (MySQL, Python, Node) overruns 2 hours | Medium | Confirm D-22; prepare installs beforehand |
| Camera blocked or unreliable during demo | Medium | localhost rehearsal; approved fallback method |
| Authentication or permission defects | Medium | Established libraries; negative tests |
| No time buffer: only 1 contingency hour | High | Feature freeze on 18 December |
| Guide rejects individual work or postponements | Unknown | Raise C-01, C-27 and C-28 immediately; rescope with your approval |
| Missing institution data or identity list | Medium | Placeholders and synthetic data |
| Demo machine failure or data loss | Low to medium | Version control, backup, tested restore |
| Developer unavailability (single person) | Unknown | Finish the core journey as early as possible |

---

**STOP:** Implementation, Phase 0 and any inspection or change of application code wait for explicit approval of this document.
