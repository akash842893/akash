# Cloud Sentinel | Architecture Guide

This guide explains the architectural patterns, component separation, and interaction flows governing the Cloud Sentinel AIOps framework.

---

## 1. Clean Architecture Model

The project follows a modular, decoupled architecture inspired by Clean Architecture principles:

```text
  +-------------------------------------------------------------+
  |                   Presentation Layer                        |
  |  (Vanilla HTML5, Javascript DOM Updater, Tailwind, NOC CSS) |
  +-------------------------------------------------------------+
                                |  AJAX Fetch
                                v
  +-------------------------------------------------------------+
  |                   Web Gateway / Controllers                 |
  |  (FastAPI REST Endpoints, Routing Controllers, Middleware)   |
  +-------------------------------------------------------------+
                                |  Dependency Injection (Sessions)
                                v
  +-------------------------------------------------------------+
  |                   Business Services Layer                   |
  |   (Monitoring, HealingOrchestrator, CarbonOptimizer, Rep)  |
  +-------------------------------------------------------------+
             |                                     |
             v                                     v
  +-----------------------+               +---------------------+
  |   Data Models Layer   |               |  Machine Learning   |
  | (SQLAlchemy schemas)  |               | (Random Forest, XAI)|
  +-----------------------+               +---------------------+
             |
             v
      SQLite Database
```

*   **Presentation Layer:** Dynamic views served via FastAPI from `frontend/templates/`. Vanilla JS performs asynchronous DOM updates.
*   **Web Gateway:** FastAPI controllers (`backend/routers/`) map paths, parse schemas, validate requests, and enforce JWT authentication and CORS guards.
*   **Business Services:** Housed in `backend/services/`. Implements the orchestrations logic for SRE monitoring, self-healing triggers, and carbon-aware metrics calculations.
*   **Data Models:** Mapped via SQLAlchemy ORM in `database/models.py`.
*   **Machine Learning Pipeline:** Anomaly prediction models and SHAP explainability.

---

## 2. Sequence Diagrams

### Telemetry & Inference Sequence
```mermaid
sequenceDiagram
    autonumber
    SRE Operator->>Frontend: Load Dashboard
    Frontend->>API Gateway: GET /api/v1/metrics/latest
    API Gateway->>MonitoringService: Query Latest Metrics
    MonitoringService->>Cache: Fetch in-memory (TTL 4s)
    alt Cache Miss
        Cache-->>MonitoringService: Expired / Missing
        MonitoringService->>Database: Query SQL tables
        MonitoringService->>Cache: Save to in-memory cache
    else Cache Hit
        Cache-->>MonitoringService: Return Cached Data
    end
    MonitoringService-->>API Gateway: Node metrics matrix dict
    API Gateway-->>Frontend: HTTP 200 JSON
    Frontend->>Frontend: Render gauge and alerts UI
```

### Self-Healing Workflows Sequence
```mermaid
sequenceDiagram
    autonumber
    SRE Operator->>Frontend: Click "Apply Fix"
    Frontend->>API Gateway: POST /api/v1/self-heal
    Note over API Gateway: Validate JWT (Role = Admin)
    API Gateway->>BackgroundTasks: Add run_healing_task
    API Gateway-->>Frontend: HTTP 200 "Success - Triggered in background"
    BackgroundTasks->>HealingService: execute_healing(db, playbook, node)
    Note over HealingService: 1. Create In-Progress DB Log
    Note over HealingService: 2. Clear Critical DB Alarm
    Note over HealingService: 3. Reset DB Metrics to Normal
    Note over HealingService: 4. Update DB Log to Success
    Frontend->>API Gateway: GET /api/v1/self-heal/history (Polling)
    API Gateway->>Database: Query healing logs
    Database-->>API Gateway: Healing history list
    API Gateway-->>Frontend: HTTP 200 JSON (Status shows Success)
    Frontend->>Frontend: Render success checks in history table
```

---

## 3. Communication Patterns

*   **REST APIs:** Communication between frontend clients and backend services is primarily JSON-over-HTTP requests.
*   **Asynchronous Processing:** Long-running SRE operations (like container restarts and thread pool scale-ups) are offloaded to FastAPI `BackgroundTasks` to keep the HTTP response times under 10ms.
*   **In-Memory Telemetry Cache:** Telemetry data is cached in memory for 4 seconds to protect SQLite against transaction locks when multiple operators are active.
