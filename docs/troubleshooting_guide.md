# Cloud Sentinel | Troubleshooting Guide

This guide helps SRE operators and developers resolve common issues encountered during the execution, training, and deployment of the Cloud Sentinel platform.

---

## 1. Database Locking Errors

### Problem
SQLite throws `sqlite3.OperationalError: database is locked` during periods of heavy telemetry simulator write ticks.

### Root Cause
SQLite locks the entire database file during writes, which blocks other threads from performing write operations.

### Resolution
*   **Production:** Migrate to PostgreSQL. Update the `DATABASE_URL` in your `.env` file to point to a PostgreSQL instance.
*   **Development:** Set a timeout in the database connection string. Modify `database/connection.py` to include a timeout parameter:
    ```python
    engine = create_engine(settings.DATABASE_URL, connect_args={"timeout": 30})
    ```

---

## 2. Numba & SHAP Import Crashes in Docker

### Problem
The Docker container crashes on startup with `ImportError: libgomp.so.1: cannot open shared object file`.

### Root Cause
Compiled libraries (like `numba` and `shap` used in the ML explainability pipeline) require C++ compiler runtimes and OpenMP libraries, which are missing from lightweight Debian/Ubuntu slim Docker images.

### Resolution
Ensure that the `Dockerfile` installs compiler dependencies on startup:
```dockerfile
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libgomp1 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*
```

---

## 3. JWT Authentication Verification Failures

### Problem
SRE dashboard pages fail to load and redirect operators to `/login`, even after entering valid credentials.

### Root Cause
The `access_token` cookie is missing, expired, or has a signature mismatch due to a secret key rotation.

### Resolution
1.  Verify that your browser has cookies enabled for the dashboard domain.
2.  Clear your browser storage and cookies for `localhost:8000`.
3.  Check the `SECRET_KEY` value in your `.env` file. Ensure that the key remains consistent across system restarts to prevent active session invalidation.

---

## 4. CORS Errors on API Calls

### Problem
The browser console throws `Access-Control-Allow-Origin header is missing` or `credentials mode cannot be wildcard` errors on AJAX requests.

### Root Cause
1.  Wildcard origins (`*`) cannot be used when cookie credentials (`allow_credentials=True`) are enabled.
2.  The browser request domain is not included in the `CORS_ORIGINS` settings list.

### Resolution
1.  Check the `CORS_ORIGINS` value in your `.env` file. It must be set to a specific origin (e.g. `CORS_ORIGINS="http://localhost:8000"`).
2.  Ensure that the origins list includes the request domain:
    ```ini
    CORS_ORIGINS="http://localhost:8000,http://127.0.0.1:8000"
    ```
