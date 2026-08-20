# Cloud Sentinel | Deployment Guide

This document describes how to deploy the Cloud Sentinel platform to a containerized production environment.

---

## 1. Containerized Architecture (Docker Compose)

Production Gunicorn/Uvicorn runtime processes are containerized using standard Dockerfiles, packing all scientific compile headers and exposing port `8000`.

### Persistent Data Volumes
The `docker-compose.yml` mounts 3 persistent volumes to prevent data loss across container lifecycles:
*   `sqlite_db_data` (mapped to `/app/database`) - stores the SQLite data file `cloud_sentinel.db`.
*   `app_logs_data` (mapped to `/app/logs`) - records log dumps.
*   `app_reports_data` (mapped to `/app/reports`) - saves compiled SRE reports.

---

## 2. Production Deployment Steps

### 1. Configure Production Environment Keys
Create or copy the production variables settings:
```bash
copy .env.production .env
```
Ensure that you modify the secrets in `.env`:
*   `SECRET_KEY` - Change this to a cryptographically strong random string (e.g. `openssl rand -hex 32`).
*   `DEBUG` - Must be set to `False`.
*   `CORS_ORIGINS` - Set this to the allowed domain address of your SRE UI panel (e.g., `https://sentinel.corp.net`).

### 2. Run Container Build & Launch
Build the Docker image and start the container in detached background mode:
```bash
docker-compose up -d --build
```
This automatically handles:
1. Running system updates inside the Python 3.10 image.
2. Installing dependency modules.
3. Applying Alembic DDL migrations (`alembic upgrade head`).
4. Running the seeder script (`seed.py`) if the SQLite database is fresh.
5. Initiating Gunicorn/Uvicorn serving on port `8000`.

---

## 3. Monitoring Container Health & Dumps

*   **View Container logs:**
    ```bash
    docker-compose logs -f web
    ```
*   **Execute Shell Command Inside Container:**
    ```bash
    docker-compose exec web sh
    ```
*   **Validate Endpoint Health via cURL:**
    ```bash
    curl -f http://localhost:8000/health
    ```
*   **Backup Database:**
    To backup your SQLite database file without interrupting container uptime:
    ```bash
    docker-compose exec web sqlite3 /app/database/cloud_sentinel.db ".backup '/app/database/backup.db'"
    ```
