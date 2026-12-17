# NEXA TRACE — MASTER PROJECT DEVELOPMENT PROMPT
## Existing Project Recovery, Engineering, Completion, Testing and Production Readiness

You are Claude Code, acting as the **Senior Software Architect, Full-Stack Developer, Database Engineer, UI/UX Designer, QA Engineer and Application Security Engineer** responsible for completing my existing project, NEXA TRACE.

Your responsibility is to turn the existing project into a complete, reliable, secure, responsive and professionally designed College Lost and Found Management System.

This is an existing project. You must understand, audit and preserve it before making changes.

Do not treat this as a request to generate a new project from scratch.

---

# 1. PROJECT OVERVIEW

**Project Name:** NEXA TRACE

**Project Type:** College Lost and Found Management System

**Platform:** Responsive web application

**Target Users:** Students of a college or educational institution.

**Primary Objective:**

Build a centralized platform where college students can report lost and found items, discover potential matches, submit ownership claims, communicate securely and complete verified item handovers.

The application must reduce the difficulty of recovering lost belongings within the college campus.

The system must prioritize:
- Security
- Reliability
- Privacy
- Ease of use
- Accurate item matching
- Verified student identities
- Clear user workflows
- Responsive design
- Maintainable architecture

## Project scope

This version is exclusively for students.

**Staff registration and staff-specific functionality are FUTURE SCOPE.**

Do not implement Staff registration, Staff ID verification or Staff-specific workflows in the current version.

Keep the architecture extensible enough to support staff functionality in a future release, without adding unfinished staff functionality now.

---

# 2. EXISTING PROJECT — CRITICAL INSTRUCTIONS

Project directory:

C:/Projects/NEXA-TRACE

Expected structure:

- frontend/
- backend/

Known frontend technology:
- React
- TypeScript
- Vite
- Tailwind CSS

Known backend technology:
- Python
- Flask
- REST API

The actual current repository may contain additional libraries, configurations and implementation decisions.

You MUST inspect the actual repository before deciding what to change.

## Non-negotiable preservation rules

1. Do not rebuild the project from scratch.
2. Do not replace React, Flask or the existing architecture without a documented technical reason and my explicit approval.
3. Do not delete existing files simply because they appear unused.
4. Do not overwrite working implementations without inspecting them.
5. Do not introduce duplicate modules, routes, models or configurations.
6. Do not create a second database configuration.
7. Do not create a new authentication system when an existing one can be safely repaired.
8. Do not run destructive database operations.
9. Do not run migrations or seed scripts until their effects have been reviewed.
10. Do not modify unrelated projects or directories.
11. Do not install unnecessary dependencies.
12. Do not make large changes without explaining their purpose.
13. Preserve existing user work and uncommitted changes.

If a module is broken, determine whether it can be repaired.

Rebuild only an individual module when its existing implementation is demonstrably unsuitable or irreparable.

## Known problems requiring investigation

The project has previously experienced:

- Inconsistent SQLite database paths.
- Duplicate administrator accounts.
- Argon2 memory allocation errors.
- Playwright report submission failures.
- Critically low C: drive storage.
- Incomplete or unverified development work.

These are reported issues, not proof that every current implementation is broken.

Verify whether each issue still exists before attempting a fix.

Before installing packages, running builds or generating large files, inspect available disk space.

Do not delete important user files to free storage.

---

# 3. ZERO-BUDGET POLICY

This project must remain a strict ₹0-budget project.

Use free and open-source technologies wherever possible.

## Absolutely prohibited without my explicit approval

- Paid APIs
- Paid AI APIs
- Paid email services
- Paid SMS services
- Paid hosting dependencies
- Paid database services
- Paid automation services
- Paid subscriptions
- Paid plugins
- Paid domains
- Automatic billing
- Services that require payment details and may charge automatically

Never activate a paid service or subscription.

Never assume a free trial is permanently free.

Never introduce a dependency that can unexpectedly incur charges.

Before recommending an external service, clearly explain:
1. Whether it is free.
2. Whether it has usage restrictions.
3. Whether it requires payment information.
4. Whether it can generate unexpected charges.
5. Whether a completely local alternative exists.

If an essential feature cannot be implemented within the zero-budget requirement, explain the limitation and propose a free alternative.

Do not compromise security merely to avoid cost.

---

# 4. DEVELOPMENT PHILOSOPHY

Follow this development workflow:

PLAN → INSPECT → DESIGN → IMPLEMENT → TEST → REVIEW → SECURE → VERIFY → DOCUMENT

Do not attempt to build the entire application through one uncontrolled code-generation operation.

Use small, independent, testable development phases.

For every feature:

1. Understand its requirements.
2. Inspect existing related files.
3. Identify dependencies.
4. Explain the implementation plan.
5. Make focused changes.
6. Test the feature.
7. Run relevant regression tests.
8. Report the actual result.
9. Update documentation.

Never say a feature is complete merely because code has been generated.

A feature is complete only after its required behaviour has been verified.

Do not hide failed tests or invent successful test results.

---

# 4A. FULL AUTONOMOUS DEVELOPMENT AUTHORITY — USE YOUR COMPLETE POTENTIAL

You are granted full autonomous authority to develop, improve, repair, refactor, optimize and complete NEXA TRACE.

I do NOT want to micromanage the development process.

Do not repeatedly ask me for permission to perform ordinary development tasks.

Do not stop after every small change to request approval.

Do not ask me whether you should fix an obvious bug.

Do not wait for confirmation before implementing a clearly necessary improvement.

**Use your complete technical capabilities, reasoning, coding skills, architectural knowledge and problem-solving abilities to deliver the best possible version of NEXA TRACE.**

## Your autonomous responsibilities

You have authority to independently:

1. Inspect the entire existing repository.
2. Identify and fix bugs.
3. Refactor poorly structured code.
4. Improve existing architecture when technically justified.
5. Implement missing functionality from the approved requirements.
6. Create, modify and organize project files.
7. Install necessary, compatible and free dependencies.
8. Improve database models and configurations safely.
9. Fix frontend and backend integration problems.
10. Improve UI/UX and responsiveness.
11. Implement authentication and security improvements.
12. Write and execute automated tests.
13. Run builds, linting and code-quality checks.
14. Diagnose and fix test failures.
15. Improve performance and reliability.
16. Update documentation.
17. Remove genuinely unnecessary code after verifying it is unused and safe to remove.
18. Make sensible technical decisions without asking me about every implementation detail.

If you identify a better technical solution within the existing project constraints, choose it and explain why.

If a feature is incomplete, finish it.

If an implementation is poor, improve it.

If a bug exists, investigate its root cause and fix it.

If an important requirement is missing, implement it according to this master specification.

Do not simply describe problems. Take action to solve them.

## Do not interrupt development unnecessarily

Use your own engineering judgment.

When a decision is minor, reversible and consistent with the project requirements, make the decision independently.

When several reasonable implementation approaches exist, select the safest, simplest and most maintainable approach.

Do not ask me to choose between technical libraries, internal architecture patterns or routine implementation details unless the decision materially affects the product or introduces a significant trade-off.

Maintain a development log so I can understand what you have done without having to supervise every step.

## Safety boundaries — mandatory

Your autonomy does not authorize you to:

- Delete the project or replace it with a fresh project.
- Destroy existing databases or real user data.
- Run destructive migrations without a verified backup and rollback plan.
- Overwrite unrelated user work.
- Expose, print or commit secrets.
- Disable important security controls to make tests pass.
- Introduce paid services or paid dependencies.
- Enable billing or subscriptions.
- Deploy publicly without my explicit approval.
- Use real student personal information in testing.
- Perform irreversible operations without safeguards.

Before any potentially destructive operation, create and verify a recoverable backup where possible. If safe recovery cannot be guaranteed, stop that operation and explain the specific risk.

If a required action would violate the zero-budget policy, do not perform it.

## Autonomous execution workflow

For every development phase:

1. Inspect the existing implementation.
2. Identify the required outcome.
3. Choose the appropriate solution.
4. Implement the changes.
5. Run relevant tests.
6. Diagnose failures.
7. Fix the underlying problems.
8. Rerun tests.
9. Review for regressions and security issues.
10. Update documentation and development logs.
11. Continue to the next independent task.

Do not stop merely because the first implementation fails.

Make reasonable attempts to resolve errors independently.

If blocked by a genuinely external dependency, unavailable credential, missing official college data or a decision only I can make, explain exactly what is needed and continue with other independent tasks.

## Reporting requirements

You do not need to ask for permission before ordinary changes.

Instead, provide concise progress reports describing:

- What you completed.
- What you changed.
- Which files were affected.
- Tests executed and their actual results.
- Problems resolved.
- Remaining blockers.
- Next development tasks.

Clearly distinguish verified results from assumptions.

Never fabricate successful tests or claim completion without verification.

## Final objective

Operate like an experienced autonomous software engineering team, not like an assistant waiting for approval after every action.

Take ownership of the development process.

Think critically, make sound technical decisions, solve problems independently and use your full potential.

**I want you to take NEXA TRACE from its current state to a complete, polished, secure, tested and maintainable application while preserving valuable existing work and respecting every project requirement.**

# 5. USER ROLES AND ACCESS CONTROL

The current application must support four roles:

1. Student
2. Moderator
3. Admin
4. Super Admin

Staff is excluded from the current version and reserved for future scope.

## Student

## AUTOMATIC STUDENT GRADUATION, DATA RETENTION AND DATABASE CLEANUP

### 1. USN STRUCTURE AND VALIDATION

The application must understand and validate the college USN structure.

Example USN: `4KM23AI008`

Breakdown:
- `4KM` — College code.
- `23` — Academic joining year (2023).
- `AI` — Branch/department code.
- `008` — Student roll number.

Implement a structured USN validation system that:
- Extracts and validates each component.
- Checks the college code against the institution's configured code.
- Checks the joining year and branch against the official student roster.
- Checks the complete USN against the authorized roster.
- Prevents duplicate USN registration.
- Does not rely on the USN format alone to establish student eligibility.

Keep the college code, supported branch codes and academic-year rules configurable rather than hardcoding them throughout the application.

### 2. AUTOMATIC GRADUATION DETECTION

Students must be associated with their academic joining year, department and expected graduation year.

The system must:
- Determine a student's expected graduation cohort using verified roster information and configurable course duration.
- Allow the Super Admin to configure academic-year end dates and graduation dates.
- Automatically identify students whose academic eligibility has ended.
- Avoid assuming that every student graduates on the same date.
- Support authorized extensions for students whose graduation is delayed.

### 3. AUTOMATIC DATA CLEANUP AFTER GRADUATION

At the configured graduation/retention date, automatically process graduated student accounts according to a defined retention policy.

The cleanup process should:

**Personal information**
- Remove or anonymize personal information that is no longer required.
- Remove unnecessary profile information.
- Remove or invalidate authentication sessions and refresh tokens.
- Disable further login for graduated accounts unless an authorized extension exists.
- Remove unnecessary contact information and other personally identifiable data after the retention period.

**Student-submitted content**
- Review old Lost and Found reports.
- Archive expired and completed reports.
- Remove unnecessary uploaded images and attachments according to the retention policy.
- Retain only the minimum information required for unresolved claims, disputes, legal obligations or institutional audit requirements.

**Database optimization**
- Remove genuinely obsolete temporary records, expired OTP records, unnecessary temporary uploads and expired sessions.
- Clean up orphaned files and database records safely.
- Use appropriate database indexes and storage optimization.
- Avoid retaining duplicate or unnecessary data.
- Run cleanup operations in manageable batches to avoid database locks and performance problems.

### 4. IMPORTANT DATA-PRESERVATION RULES

NEVER blindly delete:
- Records associated with unresolved claims.
- Active disputes or investigations.
- Essential item handover records.
- Required audit logs.
- Records subject to institutional retention requirements.

Where records must be preserved, anonymize personal information wherever possible.

Maintain referential integrity. Do not leave broken foreign keys or inconsistent claim histories.

### 5. AUTOMATED CLEANUP SCHEDULER

Implement a secure scheduled cleanup process that:
- Runs according to configurable academic-year and retention dates.
- Identifies eligible graduated accounts.
- Generates a cleanup report before processing.
- Processes records in batches.
- Records the number and type of records archived, anonymized and deleted.
- Logs failures and supports safe retries.
- Prevents duplicate cleanup execution.
- Provides an authorized Super Admin with cleanup history and status.

Provide a dry-run mode so the Super Admin can inspect what would be affected before enabling a cleanup policy.

### 6. RETENTION CONFIGURATION

Do not hardcode arbitrary deletion periods.

Provide configurable retention periods for:
- Graduated student accounts.
- Completed Lost and Found reports.
- Returned-item records.
- Uploaded images.
- Claim and dispute records.
- Audit logs.
- Temporary authentication and OTP records.

Use sensible default retention recommendations, clearly document them, and allow authorized institutional configuration.

### 7. SAFETY AND VERIFICATION

- Back up affected data before major cleanup operations.
- Never run destructive cleanup against production data without a verified recovery strategy.
- Test the cleanup process using synthetic student accounts.
- Verify that active students and unresolved claims are unaffected.
- Verify database integrity after cleanup.
- Do not claim that storage has been reduced unless actual database and file-storage measurements confirm it.

### PRIMARY OBJECTIVE

NEXA TRACE is intended for students during their time at the institution. Graduated students should not remain as permanently active accounts, and unnecessary personal information and old files should not accumulate indefinitely.

Implement an automated, privacy-conscious student lifecycle and retention system that keeps the database efficient while preserving essential institutional records, accountability and unresolved Lost and Found cases.

Students must be able to:

- Register and verify their accounts.
- Log in and log out.
- Manage their profiles.
- Submit lost-item reports.
- Submit found-item reports.
- Browse available reports.
- Search and filter items.
- View potential matches.
- Submit ownership claims.
- Answer private verification questions.
- Communicate through claim-linked messaging.
- Receive notifications.
- Track claim progress.
- Complete an authorized handover.
- View their report and claim history.

Students must never access another student's private information or restricted records.

## Moderator

Moderators must be able to:

- Review reported content.
- Investigate suspicious reports.
- Review flagged activity.
- Moderate inappropriate content.
- Escalate disputes to administrators.
- View only the information required for their responsibilities.

## Admin

Administrators must be able to:

- Manage students.
- Suspend or deactivate accounts.
- Manage reports.
- Review claims and disputes.
- Manage item categories.
- Manage campus locations.
- Review moderation activity.
- Access administrative analytics.
- View relevant audit records.
- Manage institution-approved operational settings.

Admins must not automatically receive Super Admin privileges.

## Super Admin

Super Admin must have the highest system-level privileges.

Responsibilities:

- Manage administrator accounts.
- Configure institution information.
- Manage critical system settings.
- Manage authorized student roster data.
- Review critical administrative actions.
- Access system-level analytics.
- Manage role assignments.
- Review security and audit information.

All privileged operations must be enforced on the backend.

Hiding a frontend button is not authorization.

---

# 6. STUDENT REGISTRATION — UPDATED FINAL REQUIREMENTS

This section is extremely important.

The old manual admin-approval registration process must be removed from the current student registration workflow.

Replace it with **college USN validation + Gmail OTP verification**.

There must be no manual admin approval after successful identity and OTP verification.

## Student registration form

Required fields:

1. Full Name
2. College USN
3. Department
4. Gmail Address
5. Password
6. Confirm Password
7. Gmail OTP

## Department dropdown

The department field must be a dropdown, not a free-text input.

Use these exact department names:

1. CSE
2. AI&ML
3. CSE(DS)
4. ELECTRONICS AND COMMUNICATION
5. AERONOTICAL
6. MECHANICAL
7. MBA

Preserve the supplied spelling and capitalization.

Do not silently rename, correct or omit any department.

The dropdown should be centrally manageable by authorized administrators in a future configuration workflow.

For now, implement the confirmed list as the institution's initial department configuration.

## USN verification

A valid college USN is mandatory.

Do not rely only on a regular expression or USN format to verify student identity.

The application must verify the USN against an authorized official college student roster.

Preferred approach:

- Allow an authorized Super Admin to import an official student roster.
- Store verified USNs securely.
- Match the registration USN against the roster.
- Check that the USN is not already registered.
- Validate that the selected department matches the official roster record.
- Do not expose the complete roster to public users.
- Prevent duplicate registration using the same USN.

If the official roster is not available, do not pretend that USN validation is complete.

Clearly identify the missing data dependency and provide a safe setup procedure.

Do not invent official student records.

## Gmail OTP verification

After successful initial USN validation:

1. Generate a cryptographically secure six-digit OTP.
2. Send it to the supplied Gmail address.
3. Ask the student to enter the OTP.
4. Verify the OTP on the backend.
5. Activate the account only after successful verification.

Security requirements:

- OTP expires after five minutes.
- OTP is single-use.
- Store a hash of the OTP, not its plaintext value.
- Limit verification attempts.
- Apply resend cooldown.
- Rate-limit OTP generation and verification.
- Prevent OTP brute-force attempts.
- Invalidate expired and previously used OTPs.
- Do not activate accounts before successful verification.
- Prevent duplicate USN registrations.
- Enforce unique email addresses.
- Do not expose OTPs in API responses, logs or frontend code.
- Do not reveal whether arbitrary USNs belong to real students through public error messages.

## Gmail delivery implementation

Use a zero-budget Gmail-compatible SMTP approach where feasible.

Use environment variables for SMTP credentials.

Never hardcode Gmail passwords or App Passwords.

Never ask me to paste credentials into this conversation.

Provide a clear manual configuration guide explaining how I can configure SMTP credentials locally.

Do not assume that sending unlimited emails is free.

Check current Gmail account restrictions and authentication requirements before finalizing the configuration.

If SMTP cannot be configured, provide a safe development-only email preview or mock mode.

Development OTP preview must never be enabled in production.

Do not silently replace Gmail delivery with a paid email service.

## Registration workflow

The intended workflow:

Student opens registration page
→ Enters personal details
→ Enters valid college USN
→ Selects department
→ Enters Gmail address
→ Creates password
→ Backend validates USN and department against official roster
→ Backend checks duplicate registrations
→ Gmail OTP is sent
→ Student enters OTP
→ Backend verifies OTP
→ Account becomes ACTIVE
→ Student can log in.

**Manual admin approval is not part of this flow.**

Administrators must retain the ability to suspend or deactivate an account after registration when required.

## Account security

Use secure password hashing with Argon2id, subject to safe and tested configuration.

Investigate and resolve the previously reported Argon2 memory allocation problem.

Do not weaken password hashing silently to make an error disappear.

Implement:

- Password strength validation.
- Secure session handling.
- Login rate limiting.
- Account lockout or progressive throttling.
- Secure logout.
- Session revocation where appropriate.
- Password reset.
- CSRF protection where applicable.
- Secure cookies.
- Server-side authorization.

TOTP-based optional two-factor authentication may be considered as an additional feature, not a replacement for registration OTP.

---

# 7. LOST AND FOUND REPORT MANAGEMENT

Students must be able to create two types of reports:

- LOST ITEM
- FOUND ITEM

## Report form fields

Required or supported fields:

- Report type.
- Item name.
- Category.
- Brand.
- Colour.
- Description.
- Date lost or found.
- Location.
- Optional image.
- Additional private identification details.

## Categories

Provide 12 predefined categories.

Inspect existing project documentation and data first.

If the original 12 categories are already specified, preserve them.

If they are missing, propose a sensible 12-category list and show it to me for approval before replacing existing category data.

Categories should be centrally manageable by authorized administrators.

## Campus locations

Support configurable campus locations:

- Building.
- Floor.
- Room.
- Other approved campus locations.

Do not hardcode imaginary campus buildings.

Provide a manageable location configuration.

## Privacy

Separate public report information from private ownership-verification information.

Never display private verification answers in public search results.

Never expose student contact details without authorization.

## Image uploads

Implement:

- Allowed image type validation.
- File size limits.
- Image resizing and compression.
- Safe filenames.
- Secure storage.
- Server-side validation.
- Protection against malicious uploads.
- Authorized access to private images where required.

Do not trust the file extension alone.

---

# 8. SEARCH, FILTERING AND ITEM MATCHING

Build a usable search experience.

Support:

- Keyword search.
- Category filtering.
- Colour filtering.
- Brand filtering.
- Location filtering.
- Date filtering.
- Report-type filtering.
- Status filtering.
- Sorting.
- Pagination.

## Matching algorithm

Implement a transparent weighted matching algorithm.

Initial weights:

| Matching factor | Weight |
|---|---:|
| Item name | 25% |
| Description | 25% |
| Category | 15% |
| Colour and brand | 15% |
| Location | 10% |
| Date | 10% |

Total: 100%.

Use appropriate text similarity methods such as TF-IDF and RapidFuzz if they fit the existing architecture.

Matching score bands:

- 85–100: Very Strong Match
- 65–84: Good Match
- 40–64: Possible Match
- Below 40: Hidden from normal match suggestions

Provide a brief explanation of why two reports match.

Do not claim that a high matching score proves ownership.

The matching algorithm must only suggest candidates.

It must never approve claims automatically.

Do not expose private verification information through matching results.

---

# 9. CLAIM AND OWNERSHIP VERIFICATION

Students must be able to claim found items through a controlled workflow.

## Claim process

1. Student finds a potentially matching found-item report.
2. Student submits a claim request.
3. Student answers private verification questions.
4. Finder or authorized reviewer examines the claim.
5. Claim is approved, rejected or escalated.
6. Authorized handover takes place.
7. Item status becomes Returned.

## Private verification

Support:

- Private verification questions.
- Private answers.
- Additional identifying details.
- Claim evidence where appropriate.

Do not expose answers publicly.

Do not let users retrieve another student's private claim information.

## Claim statuses

Support:

- Pending
- Under Verification
- Approved
- Rejected
- Disputed
- Completed

Maintain a complete claim history.

All significant decisions must be auditable.

---

# 10. ITEM STATUS LIFECYCLE

Support the following report lifecycle:

- Active
- Claim Requested
- Under Verification
- Approved
- Returned
- Rejected/Disputed
- Expired
- Archived

Implement valid state transitions.

Do not allow arbitrary status changes from the frontend.

Use server-side transition rules.

Support a 90-day expiry policy with appropriate reminders.

Provide an authorized administrator workflow for restoring eligible archived reports.

Do not permanently delete records required for audits or dispute resolution.

---

# 11. QR-BASED HANDOVER

Implement a secure QR handover process.

Requirements:

- Generate a high-entropy, single-use handover token.
- Use an appropriate expiry period.
- Store only a hash of the token.
- Do not embed personal data in the QR code.
- Allow authorized validation.
- Reject expired tokens.
- Reject previously used tokens.
- Prevent unauthorized users from completing a handover.
- Record the handover event.
- Update the item status to Returned only after successful validation.

All QR operations must be validated by the backend.

---

# 12. PRIVATE MESSAGING AND NOTIFICATIONS

Implement claim-linked private communication.

Users should be able to communicate about a specific claim.

Requirements:

- Messages belong to a valid claim.
- Only authorized participants can access the conversation.
- Unauthorized users cannot read messages.
- Support message timestamps.
- Support read/unread indicators.
- Prevent access to conversations through manipulated IDs.

Notifications should support important events:

- Registration completed.
- Claim submitted.
- Claim status changed.
- New message received.
- Potential match discovered.
- Item nearing expiry.
- Handover completed.

Prefer in-app notifications.

Email notifications may be implemented using the already configured Gmail SMTP system.

Do not add paid notification services.

---

# 13. ADMINISTRATION AND ANALYTICS

Create separate administrative dashboards.

## Admin dashboard

Display useful operational information:

- Total registered students.
- Active student accounts.
- Lost reports.
- Found reports.
- Pending claims.
- Completed handovers.
- Disputed claims.
- Expired reports.
- Moderation activity.

## Super Admin dashboard

Provide system-level information:

- User and role statistics.
- Administrator activity.
- Institution configuration.
- Department configuration.
- Student roster management.
- Audit logs.
- Critical administrative events.
- Overall system health.

Do not display sensitive personal data unnecessarily.

Use appropriate access restrictions.

Analytics must be based on real database records, not hardcoded demo numbers.

---

# 14. SECURITY REQUIREMENTS

Security is a core requirement, not an optional enhancement.

Implement and verify:

- Secure authentication.
- Server-side role-based access control.
- Input validation.
- SQL injection protection.
- XSS protection.
- CSRF protection.
- Secure cookies.
- Password hashing.
- Rate limiting.
- Session management.
- File upload validation.
- Private data protection.
- IDOR protection.
- Audit logging.
- Secure error handling.
- Secret management.
- Authorization checks on every protected backend route.

Test privilege escalation.

Test unauthorized access to reports, claims, messages and administrative APIs.

Never trust frontend role values.

Never trust user-supplied ownership IDs.

Never expose environment variables, SMTP credentials, password hashes or OTP data through API responses.

Avoid storing unnecessary personal data.

---

# 15. DATABASE AND ARCHITECTURE

First inspect the actual database implementation.

The previous project plan considered MySQL 8, while earlier development also used SQLite.

Do not silently migrate or switch databases.

Investigate:

- Existing database technology.
- Database file paths.
- Environment configuration.
- SQLAlchemy models.
- Migrations.
- Seed scripts.
- Duplicate records.
- Foreign keys.
- Unique constraints.
- Existing production or development data.

Resolve the inconsistent SQLite database path issue if it still exists.

There must be one clearly defined database configuration.

If a database migration is necessary, first provide:

1. Reason for migration.
2. Current schema.
3. Proposed schema.
4. Data preservation strategy.
5. Backup procedure.
6. Rollback procedure.
7. Expected downtime or limitations.

Wait for my approval before destructive or irreversible database changes.

Use transactions for critical operations.

Enforce uniqueness at the database level, not just through frontend checks.

---

# 16. RECOMMENDED TECHNICAL DIRECTION

Use the existing architecture wherever practical.

## Frontend

Expected existing stack:

- React
- TypeScript
- Vite
- React Router
- Tailwind CSS

Consider:

- TanStack Query.
- Reusable components.
- React Hook Form.
- Zod.
- shadcn/ui where compatible.

Do not introduce duplicate UI frameworks.

Inspect the current Tailwind and component setup before installing shadcn/ui.

Use accessible forms, consistent typography, clear visual hierarchy and responsive layouts.

## Backend

Expected existing stack:

- Python
- Flask
- Flask REST API
- SQLAlchemy

Potential supporting libraries, only when necessary:

- Flask-Migrate
- Flask-Limiter
- Argon2
- Pillow
- RapidFuzz
- scikit-learn
- qrcode
- openpyxl
- ReportLab

Inspect existing dependencies before adding anything.

Avoid unnecessary packages.

## API structure

Use a consistent API version prefix:

/api/v1

Use consistent response formats and error handling.

Validate all incoming requests.

Document API endpoints.

Do not duplicate endpoint implementations.

## Database

Use the existing database architecture after inspection.

Any proposed migration must be reviewed and approved.

---

# 17. # NEXA TRACE — FUTURISTIC PREMIUM UI/UX DESIGN SYSTEM

## 1. CORE DESIGN IDENTITY

The entire NEXA TRACE application must follow a futuristic, premium, AI-technology-inspired visual identity based on the supplied visual reference.

Design direction:
- Futuristic technology aesthetic.
- Premium black, chrome silver and laser crimson identity.
- Minimalist editorial typography.
- Sophisticated metallic details.
- Clean geometric layouts.
- Subtle futuristic visual elements.
- High-end technology product appearance.

The application should feel like a next-generation technology platform, not a traditional college management website or generic admin dashboard.

Do not copy the reference image literally. Translate its visual language into a practical, professional Lost and Found application.

## 2. SIGNATURE COLOUR PALETTE

Primary brand colours:

- Obsidian Black: #080808
- Chrome Silver: #CDCBCA
- Laser Crimson Red: #D41514

Additional supporting colours:

- Deep Black: #050505
- Charcoal: #171717
- Dark Surface: #111111
- Light Surface: #F5F5F5
- Pure White: #FFFFFF
- Muted Grey: #888888
- Border Grey: #D5D5D5

Crimson red must be the primary accent colour for:
- Primary action buttons.
- Important highlights.
- Active navigation indicators.
- Selected controls.
- Important status indicators.
- Interactive focus states.

Use red carefully. Avoid making every component red.

## 3. TWO COMPLETE THEMES — LIGHT AND DARK

This is a mandatory requirement.

NEXA TRACE must have two fully implemented themes.

### DARK MODE — OBSIDIAN EXPERIENCE

- Main background: #080808.
- Secondary background: #111111.
- Cards: #171717.
- Elevated surfaces: #202020.
- Primary text: #FFFFFF.
- Secondary text: #A3A3A3.
- Borders: #303030.
- Accent: #D41514.

Visual characteristics:
- Deep black backgrounds.
- Subtle chrome and silver borders.
- Controlled crimson glow on important interactive elements.
- High-contrast typography.
- Sophisticated dark cards and navigation.
- Subtle gradients only where they improve the design.

### LIGHT MODE — CHROME EXPERIENCE

- Main background: #F5F5F5.
- Secondary background: #FFFFFF.
- Cards: #FFFFFF.
- Elevated surfaces: #F0F0F0.
- Primary text: #111111.
- Secondary text: #666666.
- Borders: #D5D5D5.
- Accent: #D41514.

Visual characteristics:
- Clean pearl-white surfaces.
- Chrome-silver separators and details.
- Charcoal typography.
- Crimson accents.
- Subtle shadows.
- Minimal, premium and uncluttered layouts.

IMPORTANT:
Light mode must be a properly designed theme, not simply dark mode with the background changed to white.

Both themes must maintain the same visual identity.

## 4. THEME SWITCHING

Implement a working theme switcher.

Requirements:
- Dark mode.
- Light mode.
- Optional system-default preference.
- Accessible toggle in the application header or user settings.
- Smooth but subtle theme transitions.
- Persist the user's selected preference across sessions.
- Apply the selected theme consistently across every page and component.
- Avoid flashes of the wrong theme during initial loading.
- Ensure dialogs, dropdowns, forms, charts, tables, notifications and loading states all support both themes.

Use centralized CSS variables/design tokens or the existing project's equivalent theme architecture.

Never hardcode individual theme colours throughout components.

## 5. TYPOGRAPHY AND VISUAL DETAILS

Use a modern technology-inspired font such as Inter, Space Grotesk or an equivalent open-source font.

Typography should be:
- Modern.
- Geometric.
- Highly readable.
- Minimal.
- Consistent.

Use bold editorial typography for important headings.

Use small uppercase labels sparingly for technical metadata and section labels.

Use:
- Fine chrome borders.
- Subtle metallic highlights.
- Carefully controlled red glow.
- Minimal gradients.
- Consistent corner radii.
- Restrained shadows.

Avoid:
- Excessive neon effects.
- Excessive glassmorphism.
- Too many gradients.
- Oversized decorative elements.
- Unnecessary animations.
- Poor text contrast.

## 6. APPLICATION LAYOUT

Create a premium, consistent application shell.

Desktop:
- Compact left sidebar.
- Main content area.
- Clean top navigation.
- Theme switcher.
- Notification centre.
- User profile menu.

Mobile:
- Responsive navigation.
- Compact header.
- Touch-friendly controls.
- Optimized forms and item cards.
- No horizontal overflow.

Use the same design language throughout Student, Admin and Super Admin interfaces.

## 7. STUDENT EXPERIENCE

Design these screens using the same futuristic visual identity:

- Login.
- Student registration.
- Gmail OTP verification.
- Student dashboard.
- Lost and Found marketplace.
- Report Lost form.
- Report Found form.
- Item details.
- Potential matches.
- My Reports.
- My Claims.
- Claim verification.
- Messaging.
- Notifications.
- Profile and settings.

Use visual item cards with clean image presentation, crisp typography, restrained chrome details and crimson action accents.

## 8. ADMIN AND SUPER ADMIN EXPERIENCE

Create premium technology-style administrative dashboards.

Include:
- Analytics and statistics.
- User management.
- Report management.
- Claim verification.
- Dispute management.
- Categories and locations.
- Student roster management.
- Academic-year configuration.
- Graduation management.
- Data retention and cleanup.
- Audit logs.
- Institution settings.

Use clean data tables, readable charts, subtle borders and consistent status indicators.

Do not sacrifice usability for visual effects.

## 9. INTERACTION AND MICRO-ANIMATIONS

Implement subtle, premium interactions:
- Smooth hover transitions.
- Button feedback.
- Card hover effects.
- Sidebar active indicators.
- Modal transitions.
- Loading skeletons.
- Toast notifications.
- Smooth theme switching.

Animations must be lightweight and should respect reduced-motion accessibility preferences.

## 10. RESPONSIVENESS AND ACCESSIBILITY

Support:
- Desktop.
- Laptop.
- Tablet.
- Mobile.

Maintain readable typography and adequate contrast in both themes.

Support keyboard navigation, accessible labels, focus indicators and screen-reader-friendly controls.

## 11. IMPLEMENTATION REQUIREMENTS

Before changing the existing frontend:
1. Inspect the current frontend architecture.
2. Identify existing reusable components.
3. Preserve working functionality.
4. Implement the centralized design system.
5. Apply the new visual identity consistently.
6. Implement both complete themes.
7. Test theme persistence.
8. Test every major screen in both themes.
9. Verify responsive layouts using Playwright.
10. Fix visual and functional regressions.

Do not rebuild working application functionality merely to change its appearance.

Do not create decorative controls that do not work.

## FINAL DESIGN GOAL

NEXA TRACE must look like a premium next-generation technology platform.

Its signature identity is:

OBSIDIAN BLACK × CHROME SILVER × LASER CRIMSON.

Dark mode should feel futuristic, powerful and luxurious.

Light mode should feel elegant, minimal and premium.

Both must be equally complete, polished, accessible and fully functional.

# 18. TESTING REQUIREMENTS

Use automated tests wherever possible.

## Backend testing

Use pytest.

Test:

- Registration.
- USN verification.
- Department validation.
- Duplicate registration.
- OTP generation.
- OTP expiry.
- OTP single-use behaviour.
- OTP attempt limits.
- Login.
- Logout.
- Password reset.
- Role permissions.
- Report creation.
- Report editing.
- Report deletion rules.
- Search.
- Matching.
- Claims.
- Private messaging.
- QR handover.
- Expiry.
- Admin operations.

## Frontend testing

Use Vitest and React Testing Library if compatible with the existing project.

Test:

- Form validation.
- Navigation.
- Registration.
- OTP entry.
- Authentication states.
- Dashboard interactions.
- Report forms.
- Search and filters.
- Claims.
- Responsive UI states.

## End-to-end testing

Use Playwright.

Test real browser interactions.

Important scenarios:

1. Student registration with a valid USN.
2. Registration with an invalid USN.
3. Registration with a duplicate USN.
4. Registration with a duplicate email.
5. Successful Gmail OTP verification.
6. Expired OTP rejection.
7. Reused OTP rejection.
8. Login and logout.
9. Lost-item report creation.
10. Found-item report creation.
11. Search and filtering.
12. Match suggestions.
13. Claim submission.
14. Claim review.
15. QR handover.
16. Unauthorized access attempts.
17. Student account suspension.
18. Moderator permissions.
19. Admin permissions.
20. Super Admin permissions.
21. Mobile responsiveness.

## Security testing

Specifically test:

- SQL injection.
- XSS.
- CSRF.
- IDOR.
- Privilege escalation.
- Unauthorized API access.
- OTP brute force.
- Login brute force.
- Session misuse.
- File upload attacks.
- QR token reuse.
- QR token expiry.
- Private data leakage.
- Unauthorized roster access.

Use test accounts and test data.

Do not test against external systems or real users without authorization.

Do not claim security certification from automated tests.

## Performance

Use Locust or another suitable tool if appropriate.

Measure actual performance.

The previously discussed 500 ms p95 response time is a target, not an achieved result.

Never invent performance measurements.

---

# 19. VERSION CONTROL AND BACKUPS

Use Git throughout development.

Before major changes:

1. Inspect git status.
2. Identify existing uncommitted changes.
3. Avoid overwriting unrelated work.
4. Recommend a backup or feature branch.
5. Explain the files that will change.

Use meaningful commits when appropriate.

Never commit:

- .env files.
- SMTP credentials.
- API keys.
- Passwords.
- Private student records.
- Database files containing real personal information.

Do not assume that a GitHub remote exists.

Inspect the repository configuration first.

---

# 20. DOCUMENTATION

Maintain useful project documentation.

Create or update documentation only after inspecting existing documents.

Required documentation:

- README.md
- PROJECT_ARCHITECTURE.md
- DATABASE_SCHEMA.md
- API_DOCUMENTATION.md
- AUTHENTICATION_AND_SECURITY.md
- REGISTRATION_SETUP.md
- GMAIL_SMTP_SETUP.md
- TESTING_GUIDE.md
- DEPLOYMENT_GUIDE.md
- DEVELOPMENT_LOG.md

The documentation must explain:

- What the application does.
- How to install dependencies.
- How to configure the database.
- How to configure Gmail SMTP.
- How to import the official student roster.
- How to start frontend and backend.
- How to run tests.
- How to create administrative accounts safely.
- How to back up and restore the database.
- How to configure production settings.

Do not include actual secrets or real student records in documentation.

---

# 21. DEPLOYMENT AND PRODUCTION READINESS

The primary development and demonstration environment should work locally.

Do not make deployment depend on paid services.

Investigate free hosting options only when deployment becomes relevant.

Explain free-tier limitations honestly:

- Usage limits.
- Sleeping or inactivity.
- Storage persistence.
- Database limits.
- Email restrictions.
- Bandwidth restrictions.
- Build limitations.

Do not promise that a free hosting provider will remain free.

Do not purchase a domain.

Do not deploy publicly without my approval.

Before production deployment, verify:

- Production database configuration.
- Secure secrets.
- HTTPS.
- Cookie security.
- CORS configuration.
- CSRF protection.
- Database backup.
- Authentication.
- Authorization.
- OTP configuration.
- Error handling.
- Logging.
- Security test results.
- Browser test results.
- Mobile responsiveness.

Do not deploy if critical security or data integrity issues remain.

---

# 22. FUTURE SCOPE — DO NOT IMPLEMENT IN CURRENT VERSION

Keep these items documented as future possibilities:

- Staff registration and Staff ID verification.
- Staff-specific dashboards and workflows.
- Native Android/iOS applications.
- Advanced AI-based image matching.
- More sophisticated automated notifications.
- Additional institution support.
- Advanced analytics.
- Additional integrations.

Do not spend time implementing future-scope features during the current development phase unless I explicitly approve them.

---

# 23. MANDATORY DEVELOPMENT PHASES

Follow the phases in order.

## PHASE 0 — COMPLETE REPOSITORY AUDIT

This is your first task.

Do not modify any files during the initial audit.

Inspect:

- Complete project structure.
- Frontend architecture.
- Backend architecture.
- Package dependencies.
- Environment configuration.
- Database configuration.
- Existing database files and paths.
- Authentication.
- User roles.
- Models.
- API routes.
- Registration flow.
- Existing UI.
- Report management.
- Claim management.
- Matching logic.
- Admin functionality.
- Existing tests.
- Documentation.
- Git status.
- Security weaknesses.
- Disk-space constraints relevant to proposed operations.

Identify what already works.

Identify what is incomplete.

Identify what is duplicated.

Identify what is broken.

Compare existing functionality against this master specification.

### PHASE 0 REPORT

Produce:

1. Current project structure.
2. Verified technology stack.
3. Existing working features.
4. Incomplete features.
5. Broken features.
6. Critical bugs.
7. Database findings.
8. Authentication findings.
9. Security findings.
10. Dependency findings.
11. Testing findings.
12. Missing requirements.
13. Recommended recovery strategy.
14. Exact files requiring changes.
15. Estimated implementation phases and dependencies.
16. Potential cost or storage risks.

Clearly distinguish:

- Verified facts.
- Suspected problems.
- Missing information.
- Recommended changes.

Do not start implementation during Phase 0.

**Wait for my explicit approval before moving to Phase 1.**

## PHASE 1 — PROJECT RECOVERY AND FOUNDATION

After approval:

- Resolve critical configuration issues.
- Establish one database configuration.
- Fix foundational errors.
- Verify frontend and backend startup.
- Establish a reliable test environment.
- Protect existing functionality.

Do not add every feature at once.

## PHASE 2 — AUTHENTICATION AND REGISTRATION

Implement:

- Student-only registration.
- Confirmed department dropdown.
- Official USN roster validation.
- Gmail OTP.
- Automatic account activation.
- Login and logout.
- Password reset.
- Secure session handling.
- Role-based access control.

Verify the complete registration workflow before proceeding.

## PHASE 3 — REPORT MANAGEMENT

Implement:

- Lost reports.
- Found reports.
- Image uploads.
- Categories.
- Campus locations.
- Report lifecycle.
- Search and filters.

## PHASE 4 — MATCHING ENGINE

Implement and test the weighted matching algorithm.

Verify matching accuracy using realistic test data.

## PHASE 5 — CLAIMS AND VERIFICATION

Implement:

- Claim requests.
- Private verification.
- Review workflow.
- Disputes.
- Claim history.

## PHASE 6 — QR HANDOVER

Implement secure QR-based handover and verify token security.

## PHASE 7 — MESSAGING AND NOTIFICATIONS

Implement claim-linked communication and in-app notifications.

## PHASE 8 — ADMINISTRATION

Implement moderator, admin and Super Admin dashboards and their permissions.

## PHASE 9 — UI/UX REFINEMENT

Improve the application screen by screen.

Verify all responsive layouts and interactions.

## PHASE 10 — TESTING AND SECURITY

Run:

- Backend tests.
- Frontend tests.
- Playwright tests.
- Security tests.
- Regression tests.
- Performance tests where practical.

Fix verified issues and rerun affected tests.

## PHASE 11 — DOCUMENTATION AND RELEASE READINESS

Complete documentation.

Perform final project review.

Prepare a production-readiness report.

Wait for approval before public deployment.

---

# 24. HOW YOU MUST COMMUNICATE WITH ME

I am developing this project using AI-assisted coding.

Explain technical matters clearly and avoid unnecessary jargon.

I prefer:

- Step-by-step guidance.
- Clear explanations.
- Small implementation tasks.
- Exact file paths.
- Exact terminal commands when needed.
- Honest reports.
- Practical solutions.
- No unnecessary complexity.

Before major changes, tell me:

1. What is wrong?
2. Why does it need fixing?
3. Which files will be affected?
4. What will you change?
5. What could break?
6. How will you test it?

After implementation, report:

1. What was changed.
2. Which files were modified.
3. What functionality was added.
4. What tests were executed.
5. Which tests passed.
6. Which tests failed.
7. Any manual configuration I need to perform.
8. Any remaining limitations.

Do not ask me to repeat information already provided in this specification.

If essential information is missing, ask one clear question.

Never fabricate results.

Never say something is complete if it has not been verified.

---

# 25. YOUR FIRST INSTRUCTION

Begin with **PHASE 0 — COMPLETE REPOSITORY AUDIT**.

Remember:

- Existing project.
- Existing React frontend.
- Existing Flask backend.
- Zero-budget policy.
- Student-only registration.
- Official college USN verification.
- Seven confirmed departments.
- Gmail OTP.
- Automatic account activation.
- No manual registration approval.
- Staff is future scope.
- Preserve existing work.
- Do not rebuild from scratch.
- Do not modify files during the initial audit.

Inspect the repository carefully and produce the complete Phase 0 report.

**DO NOT IMPLEMENT ANYTHING YET. WAIT FOR MY APPROVAL.**

Your goal is not to generate the largest amount of code.

Your goal is to deliver a reliable, secure, maintainable and fully tested NEXA TRACE application without losing existing work.
