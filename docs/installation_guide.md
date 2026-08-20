# Cloud Sentinel | Installation Guide

This guide describes how to install, configure, and initialize the Cloud Sentinel framework locally on a developer workspace.

---

## 1. System Requirements

*   **Runtime:** Python 3.10+
*   **Operating Systems:** Linux, Windows 10/11, macOS
*   **Compiler Libraries:** `gcc`, `g++` (required for compiling/loading python standard C++ libraries like `numba` and `shap`).

---

## 2. Step-by-Step Installation

### 1. Clone the Codebase
Navigate to your workspace directory and verify project layout:
```bash
cd stitch_aura_cloud_guardian
```

### 2. Create Virtual Environment
Isolate Python dependencies using `venv`:
*   **Windows (PowerShell):**
    ```powershell
    python -m venv venv
    .\venv\Scripts\Activate.ps1
    ```
*   **macOS / Linux:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

### 3. Install Package Dependencies
Install Python requirements. Use trusted host flags if behind corporate proxy restrictions:
```bash
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org --trusted-host pypi.python.org -r requirements.txt
```

### 4. Set Environment Configuration
Create a `.env` file in the root folder (or copy `.env.development` to `.env`):
```bash
copy .env.development .env
```

---

## 3. Database Initialization & Model Seeding

Run the database setup and data seeding pipeline (this creates tables via Alembic and seeds historical database metrics):
```bash
# Set PYTHONPATH to root directory
$env:PYTHONPATH="."  # PowerShell
export PYTHONPATH="."  # Bash

# Apply Alembic schema migrations
python -m alembic upgrade head

# Run seed script
python database/seed.py
```

---

## 4. Run Application locally

Start the web daemon locally using Uvicorn:
```bash
python -m uvicorn backend.main:app --reload --port 8000
```
Open your browser and navigate to:
*   Dashboard View: [http://localhost:8000/dashboard](http://localhost:8000/dashboard) (Log in with `admin`/`admin123` or `viewer`/`viewer123`).
*   Interactive API Playground: [http://localhost:8000/docs](http://localhost:8000/docs)
