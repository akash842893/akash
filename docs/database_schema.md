# Cloud Sentinel | Database Schema Guide

This document describes the ERD database tables, data types, constraints, indexes, and migrations for the SQLite repository.

---

## 1. Entity Relationship Mapping

```text
    +--------------------------------+       +-------------------------------+
    |            metrics             |       |       prediction_history      |
    +--------------------------------+       +-------------------------------+
    | id (PK, Int)                   |       | id (PK, Int)                  |
    | timestamp (DateTime) [Index]   |       | timestamp (DateTime) [Index]  |
    | resource_id (Str) [Index]      |       | alert_id (Str) [Unique, Index]|
    | metric_name (Str) [Index]      |       | resource_id (Str) [Index]     |
    | value (Float)                  |       | predicted_failure_time (DT)   |
    | region (Str) [Index]           |       | probability (Float)           |
    +--------------------------------+       | explanation_json (Text)       |
                                             | status (Str) [Index]          |
    +--------------------------------+       +-------------------------------+
    |             alerts             |
    +--------------------------------+       +-------------------------------+
    | id (PK, Int)                   |       |       self_healing_logs       |
    | severity (Str)                 |       +-------------------------------+
    | status (Str) [Index]           |       | id (PK, Int)                  |
    | message (Str)                  |       | timestamp (DateTime) [Index]  |
    | resource_id (Str) [Index]      |       | workflow_name (Str)           |
    | created_at (DateTime) [Index]  |       | target_resource (Str) [Index] |
    +--------------------------------+       | action_taken (Str)            |
                                             | status (Str) [Index]          |
    +--------------------------------+       | error_message (Text)          |
    |       carbon_optimization      |       | time_saved_minutes (Int)      |
    +--------------------------------+       +-------------------------------+
    | id (PK, Int)                   |
    | timestamp (DateTime) [Index]   |       +-------------------------------+
    | resource_id (Str) [Index]      |       |         system_events         |
    | service_name (Str) [Index]     |       +-------------------------------+
    | wattage (Float)                |       | id (PK, Int)                  |
    | intensity_g_kwh (Float)        |       | timestamp (DateTime) [Index]  |
    | carbon_impact_g_h (Float)      |       | event_type (Str) [Index]      |
    | efficiency_class (Str)         |       | description (Str)             |
    +--------------------------------+       | severity (Str)                |
                                             +-------------------------------+
```

---

## 2. Table Schemas & Data Dictionary

### 1. `metrics`
Stores high-frequency system telemetry from cloud resource daemons.
*   `id` (INTEGER, Primary Key, Autoincrement)
*   `timestamp` (DATETIME, NOT NULL, Index: `ix_metrics_timestamp`)
*   `resource_id` (VARCHAR, NOT NULL, Index: `ix_metrics_resource_id`)
*   `metric_name` (VARCHAR, NOT NULL, Index: `ix_metrics_metric_name`)
*   `value` (FLOAT, NOT NULL)
*   `region` (VARCHAR, NOT NULL, Index: `ix_metrics_region`)

### 2. `prediction_history`
Stores outcomes from the ML anomaly classifier and SHAP attributions.
*   `id` (INTEGER, Primary Key)
*   `timestamp` (DATETIME, Index: `ix_prediction_history_timestamp`)
*   `alert_id` (VARCHAR, Unique, Index: `ix_prediction_history_alert_id`)
*   `resource_id` (VARCHAR, Index: `ix_prediction_history_resource_id`)
*   `predicted_failure_time` (DATETIME, NOT NULL)
*   `probability` (FLOAT, NOT NULL)
*   `explanation_json` (TEXT, NOT NULL)
*   `status` (VARCHAR, Index: `ix_prediction_history_status`)

---

## 3. Database Migrations with Alembic

We manage schema revisions using Alembic to support seamless updates:
*   **Generate Revision:**
    ```bash
    python -m alembic revision --autogenerate -m "Add new column"
    ```
*   **Apply Migrations:**
    ```bash
    python -m alembic upgrade head
    ```
*   **Rollback Migration:**
    ```bash
    python -m alembic downgrade -1
    ```
