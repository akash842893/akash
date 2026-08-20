# Cloud Sentinel | User Manual

This manual explains how SRE operators, Cloud Engineers, and Admins can interact with the Cloud Sentinel dashboards to monitor resources and resolve predictive anomalies.

---

## 1. Navigating the SRE NOC Dashboard

1.  **Access URL:** Open your browser and navigate to `http://localhost:8000/dashboard`.
2.  **Login:** Enter SRE credentials on the landing screen:
    *   *Administrator Access:* Use username `admin` and password `admin123`.
    *   *Viewer Access:* Use username `viewer` and password `viewer123`.
3.  **Global Metrics Overview:**
    *   **Health Score:** Displays system health as a percentage.
    *   **Uptime:** Shows system reliability based on active alerts.
    *   **Telemetry Grid:** Shows real-time CPU, thread count, GC frequency deviation, and heap growth metrics for hosts across different regions (US-East, EU-West, Asia-South).

---

## 2. Reviewing Explainable AI Insights

1.  **Open Insights Page:** Click **AI Insights** in the left sidebar.
2.  **Identify Anomalies:** The page displays a list of active predictive alarms. Anomaly probability is displayed as a percentage.
3.  **Audit SHAP Feature Weights:**
    *   Click on an alert card to load its detailed explanation.
    *   The **SHAP Local Explanation** chart details the feature contributions. Features with positive weights (red) pushed the model toward predicting a failure, while features with negative weights (green) pulled the model toward predicting a normal state.
    *   Use this list to verify the root cause (e.g. JVM memory leak indicated by a high heap growth rate).

---

## 3. Triggering Self-Healing Remediation

1.  **Open Workflows Page:** Click **Self-Healing** in the left sidebar.
2.  **Manually Run Playbook:**
    *   Ensure you are logged in with the **admin** role.
    *   Locate the playbook (e.g. `Restart Container Playbook` or `Clear Heap Cache Playbook`).
    *   Input the target resource ID (e.g., `EU-West-02-N-02`) and click **Apply Fix**.
3.  **Verify Healing Actions:**
    *   A success toast notification will confirm that the playbook has been triggered.
    *   The playbook execution is offloaded to a background task, and the entry in the **Remediation History** table will display as `Success`.
    *   Navigate back to the main dashboard. You will see that the node's metrics have returned to normal baseline values and the alert has been cleared.

---

## 4. Sustainability & Carbon Auditing

1.  **Open Sustainability Page:** Click **Sustainability** in the left sidebar.
2.  **Review Footprints:** Inspect CO2 emissions statistics and regional grid carbon intensities.
3.  **Authorize Carbon Actions:**
    *   Click **Queue Transition** on carbon suggestions to migrate non-critical compute queues to clean grids (like hydroelectric-powered US-West).
    *   This logs a migration event, reduces service carbon footprints, and increases the global Carbon Score health rating.
