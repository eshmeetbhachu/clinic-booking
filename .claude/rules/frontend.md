---
paths:
  - "frontend/src/**"
---
# Frontend rules
- Follow the screens and wireframes in the design doc. No extra screens or features.
- Keep the JWT in sessionStorage and send it as an Authorization: Bearer header (D10). On a 401, clear it and go to the login page.
- The only setting is the API address (VITE_API_URL). Never put secrets in frontend code.
- Show the API's error messages to the user; every form field has a label and its own error message.
- Cancelling an appointment asks for confirmation.
- Style with Tailwind; keep it simple and readable at phone and desktop widths.