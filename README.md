# Explainable AI-Driven Self-Healing Cloud Optimization Framework (Cloud Sentinel)

An autonomous, transparent, and carbon-aware cloud infrastructure optimization and AIOps predictive management system. 

Cloud Sentinel utilizes a Scikit-Learn Random Forest Classifier combined with SHAP (SHapley Additive exPlanations) values to forecast and explain host-level failures (such as JVM memory leaks) before they trigger downtime. It then executes autonomous self-healing playbooks (restarts, cache clears, resources scale-ups) and recommends carbon-aware cloud migrations.

---

## 1. Architectural Architecture

The framework consists of:
1. **Dynamic Frontend Templates:** Stored in `frontend/templates/`. They leverage vanilla JS to fetch live telemetry matrix metrics, health statuses, predictive alert cards, and carbon statistics, updating the DOM dynamically while preserving high-contrast dark NOC aesthetics.
2. **FastAPI REST Service:** Written in `backend/main.py`. Houses dependency injection, requests logger middleware, CORS configurations, page templates routing, and REST endpoints.
3. **Relational Storage Layer:** SQLite engine defined in `database/connection.py`.
4. **Machine Learning Pipeline:** Anomaly training script (`machine_learning/trainer.py`) and explainability engine (`machine_learning/explainability.py`).
5. **Background Simulator Task:** Generates live metrics for the region-node matrices every 10 seconds, creating real-time visual variance in the dashboard.

```mermaid
graph TD
    User([SRE / Cloud Operator]) -->|Browser HTTP| API[FastAPI Web Gateway]
    API -->|Serve Pages| Frontend[Vanilla HTML5 + JS DOM Updater]
    Frontend -->|Ajax Pings /api/v1| API
    
    API -->|Services Query| Services[Business Logic Layer]
    Services -->|Database Sessions| DB[(SQLite Database)]
    Services -->|Run Inference| ML[ML Inference & SHAP Explainer]
    
    subgraph Machine Learning Pipeline
        ML -->|Scaler & Classifier| ModelAsset[anomaly_detector.joblib]
        ML -->|Local Explainability| SHAP[SHAP TreeExplainer Engine]
        DataGen[dataset_generator.py] -->|Simulated Logs| CSV[training_data.csv]
        CSV -->|Trainer fit| ModelAsset
    end
    
    subgraph Background Daemons
        Simulator[Async Telemetry Tick] -->|Simulates CPU/Heap| DB
    end
```

---

## 2. Reorganized Folder Structure

The project has been organized into a professional enterprise-level layout:

```text
/stitch_aura_cloud_guardian
├── backend/
│   ├── main.py                     # FastAPI application entry point & root endpoints
│   ├── config.py                   # Configuration and settings loader
│   ├── middleware.py               # Custom CORS and Request-Response Logging middleware
│   ├── dependencies.py             # SQLAlchemy session dependency injection
│   ├── routers/
│   │   ├── pages.py                # Router to serve static HTML pages as Jinja2 templates
│   │   ├── dashboard.py            # API router for global health and metrics
│   │   ├── predict.py              # API router for ML predictions & explanations
│   │   ├── healing.py              # API router for self-healing playbook executions
│   │   └── carbon.py               # API router for carbon intensity and services
│   └── services/
│       ├── monitoring.py           # Logic for telemetry collection and matrix states
│       ├── healing_orchestrator.py # Orchestrates playbook commands & resets resource states
│       ├── carbon_optimizer.py     # Logic for CO2 footprint audit and queue migrations
│       └── reporter.py             # Logic for generating JSON audit reports
├── database/
│   ├── connection.py               # SQLAlchemy connection factory
│   ├── models.py                   # Declarative mappings (Metrics, Alerts, Healing logs, etc.)
│   ├── seed.py                     # Seeds database with 24 hours of telemetry history
│   └── cloud_sentinel.db           # SQLite database file (created on startup)
├── machine_learning/
│   ├── dataset_generator.py        # Generates synthetic telemetry logs for training
│   ├── trainer.py                  # Random Forest Classifier training script
│   ├── explainability.py           # Generates SHAP local feature contribution percentages
│   └── models/
│       ├── anomaly_detector.joblib # Persistent serialized model
│       └── scaler.joblib           # Preprocessing standard scaler
├── dataset/
│   └── training_data.csv           # Telemetry dataset CSV
├── frontend/
│   ├── templates/                  # Integrated HTML templates (dashboard, xai, workflows, sustainability)
│   └── assets/                     # Screenshot captures and visual logos
├── reports/                        # Compiled JSON audit reports
├── testing/
│   ├── test_db.py                  # Database insert/delete model tests
│   ├── test_ml.py                  # ML model scoring and SHAP attribution tests
│   └── test_api.py                 # FastAPI client routing & API validation tests
├── docs/                           # Architecture guidelines & DESIGN.md
├── logs/                           # System application logging outputs
├── requirements.txt                # Python backend dependencies
└── README.md                       # High-level developer walkthrough
```

---

## 3. Database Schema Design

The SQLite database consists of 7 production-level tables:

1. **metrics:** High-frequency telemetry log index.
   - `id` (PK, Integer)
   - `timestamp` (DateTime, indexed)
   - `resource_id` (String, indexed)
   - `metric_name` (String, indexed) (cpu_usage, heap_memory_growth_rate, gc_frequency_deviation, active_thread_count_overflow, memory_swap_usage, disk_write_latency)
   - `value` (Float)
   - `region` (String, indexed) (US-East-01, EU-West-02, Asia-South-03)
   - *Indexes:* Compound indexes on `(resource_id, timestamp)` and `(metric_name, timestamp)`.

2. **prediction_history:** ML classifier log tracker.
   - `id` (PK, Integer)
   - `timestamp` (DateTime, indexed)
   - `alert_id` (String, Unique, indexed) (e.g. #SENT-8842)
   - `resource_id` (String, indexed)
   - `predicted_failure_time` (DateTime)
   - `probability` (Float)
   - `explanation_json` (Text) (Stores local SHAP feature weights)
   - `status` (String, indexed) (Active, Acknowledged, Resolved, Ignored)

3. **alerts:** High-priority operator alert feed.
   - `id` (PK, Integer)
   - `severity` (String) (Critical, Warning, Info)
   - `status` (String, indexed) (Active, Resolved, Acknowledged)
   - `message` (String)
   - `resource_id` (String, indexed)
   - `created_at` (DateTime, indexed)

4. **self_healing_logs:** Audit trail for automated remediation runs.
   - `id` (PK, Integer)
   - `timestamp` (DateTime, indexed)
   - `workflow_name` (String) (Restart Container Playbook, Clear Heap Cache Playbook, Scale Up Resource Pool)
   - `target_resource` (String, indexed)
   - `action_taken` (String)
   - `status` (String, indexed) (Success, Failed, In-Progress)
   - `error_message` (Text)
   - `time_saved_minutes` (Integer)

5. **carbon_optimization:** Power consumption registry.
   - `id` (PK, Integer)
   - `timestamp` (DateTime, indexed)
   - `resource_id` (String, indexed)
   - `service_name` (String, indexed)
   - `wattage` (Float)
   - `intensity_g_kwh` (Float)
   - `carbon_impact_g_h` (Float)
   - `efficiency_class` (String) (High, Medium, Low, Optimal)

6. **system_events:** General tracking log.
   - `id` (PK, Integer)
   - `timestamp` (DateTime, indexed)
   - `event_type` (String, indexed) (Scale-Up, Migration, Remediation, UserAction)
   - `description` (String)
   - `severity` (String)

7. **audit_logs:** SRE operator action tracker.
   - `id` (PK, Integer)
   - `timestamp` (DateTime, indexed)
   - `user_id` (String)
   - `action` (String)
   - `ip_address` (String)

---

## 4. REST API Endpoint Specifications

All endpoints return structured JSON response schemas with proper HTTP status codes:

### System Layer
- `GET /health` - Checks connectivity to SQLite database and validates that the machine learning classifier is initialized.

### Page View Routing (Dynamic templates HTML)
- `GET /` or `GET /dashboard` - Dynamic Executive Dashboard view.
- `GET /ai-insights` - Anomaly details and explainability details page.
- `GET /workflows` - Playbooks lists and remediation histories.
- `GET /sustainability` - Environmental carbon score and power profiles list.

### Telemetry & Dashboard APIs
- `GET /api/v1/dashboard/health` - High level KPIs: global health score, uptime (%), latency (ms).
- `GET /api/v1/metrics/latest` - Telemetry matrix for node hosts.
- `GET /api/v1/metrics/history` - Historical timeline points for sparklines.
- `POST /api/v1/metrics` - Log a new telemetry record.

### ML & Explainability (XAI)
- `GET /api/v1/predict-failure/latest` - Active failure predictions list.
- `GET /api/v1/predict-failure/details/{alert_id}` - Failure probability, estimated time to failure, and local SHAP weights.
- `POST /api/v1/predict-failure` - Post a telemetry record to run ML classification. Returns probability and SHAP local weights.

### Remediation & Playbooks
- `GET /api/v1/self-heal/playbooks` - List of configured playbooks.
- `GET /api/v1/self-heal/history` - Logs of completed recovery script executions.
- `POST /api/v1/self-heal` - Manually triggers a self-healing action. Resets the target node metrics to normal.

### Carbon Optimization
- `GET /api/v1/carbon/overview` - Global carbon scoring and footprint savings index.
- `GET /api/v1/carbon/recommendations` - Carbon-efficient region recommendations.
- `GET /api/v1/carbon/services` - Individual service wattage usage profiles.
- `POST /api/v1/carbon/action` - Instructs the system to execute carbon-aware actions.

---

## 5. Machine Learning & Explainable AI Pipeline

- **Random Forest Classifier:** Trained on a telemetry log dataset (`10,000` samples) modeling CPU load, memory swap percentages, thread counts, JVM heap growth rates, and GC cycles. Standard Scaler transforms inputs. 
- **Predictive Target:** The model is optimized to predict memory leak failure bounds in the next 45 minutes (f1-score: `1.00`).
- **SHAP Local Explanation:** The system queries `shap.TreeExplainer` on the model to calculate localized SHAP values for the anomalous feature vector. It converts raw values to percentage weights matching the visual bar charts.
- **Fail-safe Fallback:** If the `shap` package is unavailable or fails due to environment incompatibilities, a fallback engine calculates the relative deviation in standardized space multiplied by global Random Forest feature importances, guaranteeing robust explanation service.

---

## 6. Installation & Execution Guide

### Prerequisites
- Python 3.10+
- Pip package manager

### Steps

1. **Install Dependencies:**
   Run pip with trusted-host flags if you are behind a corporate proxy/SSL verification firewall:
   ```bash
   pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org --trusted-host pypi.python.org -r requirements.txt
   ```

2. **Initialize and Seed Database:**
   Running the seeder script creates the tables and sets up 24 hours of telemetry history:
   ```bash
   $env:PYTHONPATH="."
   python database/seed.py
   ```

3. **Start the FastAPI Application:**
   Run uvicorn server in developer mode:
   ```bash
   python -m uvicorn backend.main:app --reload --port 8000
   ```
   Open your browser and navigate to:
   - Dynamic Dashboard: [http://localhost:8000/dashboard](http://localhost:8000/dashboard)
   - Interactive API Specs (Swagger UI): [http://localhost:8000/docs](http://localhost:8000/docs)

4. **Run the Test Suite:**
   Run all database, machine learning, and API routing tests:
   ```bash
   $env:PYTHONPATH="."
   python -m unittest discover -s testing
   ```

### Docker Container Deployment (Recommended for Production)

Ensure that you have Docker and Docker Compose installed.

1. **Deploy in Development Mode:**
   To build the image and spin up the containerized workspace (which auto-seeds and trains the model on startup):
   ```bash
   docker-compose up --build
   ```

2. **Access the Framework:**
   Once Uvicorn completes execution, access:
   - Dynamic Dashboard Interface: [http://localhost:8000/dashboard](http://localhost:8000/dashboard)
   - API Swagger Documentation: [http://localhost:8000/docs](http://localhost:8000/docs)

3. **Deploy in Production Mode:**
   Copy the production config to active settings:
   ```bash
   copy .env.production .env
   docker-compose up -d --build
   ```

All metrics databases, logged server reports, and uvicorn runtime telemetry logs are mapped to persistent Docker volumes (`sqlite_db_data`, `app_logs_data`, `app_reports_data`) to prevent data loss across restarts.

