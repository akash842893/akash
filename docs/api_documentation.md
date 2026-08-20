# Cloud Sentinel | API Documentation

This document specifies the REST API contracts, request payloads, response schemas, and rate-limiting limits for the Cloud Sentinel platform.

---

## 1. Global API Standards

*   **Prefix:** All versioned endpoints are prefixed with `/api/v1`.
*   **Authentication:** Session cookie (`access_token` containing a signed HS256 JWT) or header (`Authorization: Bearer <token>`).
*   **Rate Limiting:** Capped at 100 requests per minute per IP. Exceeding this triggers an `HTTP 429 Too Many Requests` error.
*   **Format:** All request and response bodies must use UTF-8 encoded JSON.

---

## 2. Authentication Endpoint

### POST `/login`
SRE operator authentication gateway. Issues HTTPOnly session cookies.
*   **Request Format:** `application/x-www-form-urlencoded`
*   **Parameters:**
    *   `username` (string, required) - SRE operator username (`admin` or `viewer`).
    *   `password` (string, required) - SRE operator password (`admin123` or `viewer123`).
*   **Responses:**
    *   `200 OK`: `{"status": "Success", "role": "admin"}` (Sets HTTPOnly cookie `access_token`).
    *   `401 Unauthorized`: `{"detail": "Authentication failed. Invalid username or password."}`

### POST `/logout`
Clears access token cookie.
*   **Responses:**
    *   `200 OK`: `{"status": "Success", "message": "Logged out successfully"}`

---

## 3. Monitoring & Telemetry APIs

### GET `/api/v1/dashboard/health`
Retrieves uptime percentage, average latency, and health scores.
*   **Responses:**
    *   `200 OK`:
        ```json
        {
          "health_score": 100,
          "health_status": "Optimal",
          "uptime": "100.00%",
          "latency": "1.8ms"
        }
        ```

### GET `/api/v1/metrics/latest`
Returns region-node health and telemetry matrix.
*   **Responses:**
    *   `200 OK`:
        ```json
        {
          "EU-West-02": {
            "N-01": {
              "status": "Healthy",
              "CPU": 24.5,
              "ERR": null,
              "heap_growth": 8.4,
              "gc_dev": 0.2,
              "threads": 1204,
              "swap": 0.05,
              "disk_latency": 1.2
            }
          }
        }
        ```

---

## 4. Machine Learning & XAI APIs

### POST `/api/v1/predict-failure`
Evaluates telemetry vectors against the Random Forest classifier.
*   **Request Schema:**
    ```json
    {
      "resource_id": "EU-West-02-N-02",
      "heap_memory_growth_rate": 88.4,
      "gc_frequency_deviation": 12.4,
      "active_thread_count_overflow": 8402,
      "memory_swap_usage": 2.4,
      "cpu_usage": 82.0,
      "disk_write_latency": 5.8
    }
    ```
*   **Responses:**
    *   `200 OK`:
        ```json
        {
          "alert_id": "#SENT-8432",
          "is_anomaly": true,
          "probability": 0.95,
          "explanation": {
            "heap_memory_growth_rate": { "shap_value": 0.42, "weight_pct": 32.5, "direction": "positive" }
          }
        }
        ```

---

## 5. Self-Healing & Remediation APIs

### POST `/api/v1/self-heal`
Triggers an automated self-healing playbook script in the background. Requires **admin** role.
*   **Request Schema:**
    ```json
    {
      "workflow_name": "Restart Container Playbook",
      "target_resource": "EU-West-02-N-02"
    }
    ```
*   **Responses:**
    *   `200 OK`:
        ```json
        {
          "status": "Success",
          "workflow": "Restart Container Playbook",
          "target": "EU-West-02-N-02",
          "action": "Triggered in background. Re-establishing normal states.",
          "time_saved": "45m"
        }
        ```
    *   `403 Forbidden`: `{"detail": "Access denied. Insufficient administrative privileges."}`
