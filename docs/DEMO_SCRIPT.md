# NEXA-TRACE Demo Script

Prerequisites: backend running on port 5000, frontend on port 5175, one admin account created through the BOOTSTRAP_SUPERADMIN_* variables in backend/.env (see README).

1. Introduce NEXA-TRACE: a college Lost and Found management system with matching, claims and handover, for students and administrators.
2. Student registration: open /register. Enter USN, display name and email. A 6-digit code is sent by email (or printed in the backend console when SMTP is not configured). Enter the code, then choose a password and confirm it.
3. Log in as the new student at /login. Show the student dashboard and the student navigation.
4. Lost item: Report Lost, fill in the form and submit. Open My Reports and show the new report.
5. Found item: log in as a second student, Report Found, submit.
6. Matching: open the lost report and show the suggested matches with their scores.
7. Claim: as the first student, open the matching found item and submit a claim. Show the claim status in My Claims.
8. Admin: log in as the administrator. Show the admin dashboard, then the Review Queue with the pending claim.
9. Approve the claim. Show the claim status change.
10. Notifications: as each student, open the notification bell and show the claim and approval notifications.
11. Handover: generate the handover token, confirm the handover, and show the item status RETURNED.
12. Role separation: log in as a student again and show that Review Queue, registration approvals and admin pages are not available, and that opening an admin URL redirects to the dashboard.
