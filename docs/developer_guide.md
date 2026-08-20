# Cloud Sentinel | Developer Guide

This guide assists software engineers in extending, modifying, and testing the Cloud Sentinel framework.

---

## 1. Codebase Standards

*   **PEP8:** Code must strictly comply with PEP8 guidelines. Sort imports (Standard Library -> Third-Party Libraries -> Local Modules).
*   **Single Responsibility Principle:** Keep services focused. Telemetry parsing belongs in `MonitoringService`; self-healing actions belong in `HealingOrchestratorService`.
*   **Robust Session Management:** Dependencies must yield sessions using context managers (e.g. `SessionLocal` wrapper), guaranteeing cleanup even on request failure.

---

## 2. Adding a New API Endpoints

1.  **Define Schema:** Add Pydantic validation schemas in the appropriate router file (e.g. `backend/routers/dashboard.py`).
2.  **Code the Route:** Build the FastAPI route controller. Use dependency injection to access database sessions and verify user authentication:
    ```python
    @router.post("/new-feature")
    async def run_feature(payload: FeatureSchema, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
        # ... logic ...
    ```
3.  **Register Router:** If creating a new router file, register it in `backend/main.py`:
    ```python
    app.include_router(new_router.router)
    ```

---

## 3. Extending Self-Healing Playbooks

To configure a new automated playbook:
1.  Add the playbook definition inside `get_playbooks()` of `backend/services/healing_orchestrator.py`:
    ```python
    {
        "id": "playbook-04",
        "name": "Prune Logs Playbook",
        "description": "Frees up host storage space by pruning logs.",
        "target_metric": "disk_write_latency"
    }
    ```
2.  Add its trigger execution logic inside `execute_healing()`:
    ```python
    elif "Prune" in workflow_name:
        action_taken = "Cleaned temporary cache folders and pruned syslog logs."
        time_saved = 15
        status = "Success"
        # Reset telemetry metrics values in database
        cls._reset_resource_metrics(db, target_resource, {"disk_write_latency": 1.1})
    ```

---

## 4. Running the Test Suite

We use Python's built-in `unittest` framework to execute tests:
```bash
# Verify all components locally
$env:PYTHONPATH="."
python -m unittest discover -s testing -v
```
When submitting code, ensure that:
1.  All 16 tests pass.
2.  Database connections and session locks are properly cleaned up in the `tearDown` methods.
3.  FastAPI dependency overrides (`app.dependency_overrides.clear()`) are cleared at the end of each test module run.
