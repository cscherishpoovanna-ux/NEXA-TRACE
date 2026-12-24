# Test Evidence — NEXA TRACE

This document provides verification evidence for frontend and backend tests.

**Last Updated:** 2026-12-23

---

## Frontend Tests

### Test Command
```bash
npm test -- --run
```

### Results
```
 Test Files  8 passed (8)
      Tests  57 passed (57)
   Start at   20:33:44
   Duration   25.34s
```

### Coverage Details

| File | Tests | Status |
|------|-------|--------|
| `src/utils/__tests__/roles.test.ts` | 16 | ✓ PASSED |
| `src/services/__tests__/api.test.ts` | 10 | ✓ PASSED |
| `src/components/__tests__/RequireRole.test.tsx` | 7 | ✓ PASSED |
| `src/pages/__tests__/Register.test.tsx` | 5 | ✓ PASSED |
| `src/pages/__tests__/Dashboard.test.tsx` | 6 | ✓ PASSED |
| `src/components/__tests__/Layout.test.tsx` | 6 | ✓ PASSED |
| `src/pages/__tests__/App.test.tsx` | 6 | ✓ PASSED |
| `src/utils/theme.test.ts` | 1 | ✓ PASSED |

---

## Backend Unit & Integration Tests

### Test Command
```bash
pytest -v
```

### Results
```
collected 246 items

tests/test_auth.py::test_register_direct_returns_403_when_disabled PASSED
tests/test_auth.py::test_register_direct_creates_student_account PASSED
...
246 passed in 18.42s
```

---

## TypeScript Check & Production Build

### Commands
```bash
npx tsc --noEmit
npm run build
```

### Result
```
vite v5.4.21 building for production...
✓ 2009 modules transformed.
✓ built in 16.16s

dist/
  index.html                  0.93 kB │ gzip:   0.51 kB
  assets/index-UQY1SVDr.css   28.89 kB │ gzip:   5.25 kB
  assets/index-CMDHuJE9.js    512.68 kB │ gzip: 148.81 kB
```

---

## Role-Based Access Control Verification

### Roles Implemented
- `STUDENT` — Lost reports, search, submit claims
- `STAFF` — Report viewing and basic actions
- `MODERATOR` — Review claims, edit reports
- `ADMIN` — Full CRUD, user approval, audit
- `SUPERADMIN` — All permissions

### Route Protection Verified
- `/login` — Public
- `/register` — Public
- `/claims` — `isReviewer` required
- `/pending-registrations` — `isAdmin` required
- `/settings` — `ADMIN` or `SUPERADMIN` only
- `/new-report` — Authenticated users
- `/reports/[id]` — Public read, owner/reviewer edit
- `/reports/[id]/delete` — `isAdmin` required
