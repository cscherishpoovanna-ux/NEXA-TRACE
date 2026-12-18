# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: demo_flow.spec.ts >> NEXA-TRACE Complete Demo Flow >> Responsive: Mobile view works for claims and notifications
- Location: e2e\demo_flow.spec.ts:296:3

# Error details

```
Error: page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:5175/login
Call log:
  - navigating to "http://localhost:5175/login", waiting until "load"

```

```
Error: page.evaluate: SecurityError: Failed to read the 'localStorage' property from 'Window': Access is denied for this document.
    at UtilityScript.evaluate (<anonymous>:379:16)
    at UtilityScript.<anonymous> (<anonymous>:1:47)
```