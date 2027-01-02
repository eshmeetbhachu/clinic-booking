# Frontend conventions

- The API accepts requests only from `FRONTEND_ORIGIN`, so the dev server is fixed to port 5173 (`strictPort`). If the port is taken, free it; don't switch ports.
- CORS in `backend/app/main.py` allows only GET, POST, PUT and PATCH, and only the `Authorization` and `Content-Type` headers. A call that needs anything else fails in the browser until that list changes.
