# FactoryPulse CDE Dashboard

## Purpose

The FactoryPulse operational dashboard gives factory floor supervisors and maintenance engineers
a real-time view of machine health, active anomalies, sensor trends, and maintenance risk.
It is built using **Pentaho Community Dashboard Editor (CDE)** backed by **Community Data Access
(CDA)** data sources connected to the FactoryPulse PostgreSQL star schema.

---

## Dashboard Panels

### Panel 1 — Machine Health Heatmap

A grid of all active machines color-coded by their current highest anomaly severity
(`normal` / `warning` / `critical` / `emergency`). Supervisors can see the factory-wide
health state at a glance without drilling into individual machines.

**CDA SQL Query:**

```sql
SELECT
    m.machine_name,
    s.metric_name,
    CASE
        WHEN MAX(ae.z_score_abs) > 4 THEN 'emergency'
        WHEN MAX(ae.z_score_abs) > 3 THEN 'critical'
        WHEN MAX(ae.z_score_abs) > 2 THEN 'warning'
        ELSE 'normal'
    END AS severity,
    MAX(ae.z_score_abs) AS max_z_score
FROM dim_machine m
CROSS JOIN (SELECT DISTINCT metric_name FROM dim_sensor) s
LEFT JOIN fact_anomaly_event ae
    ON  ae.machine_key = m.machine_key
    AND ae.metric_name = s.metric_name
    AND ae.detected_at >= NOW() - INTERVAL '1 hour'
WHERE m.is_current = TRUE
GROUP BY m.machine_name, s.metric_name
ORDER BY m.machine_name, s.metric_name;
```

**Chart type:** Heatmap (CCC HeatGrid). Rows: machines. Columns: metric names. Cell color
driven by `severity` value.

---

### Panel 2 — Real-Time Sensor Gauges

Four dial gauges showing the most recent reading for each core metric (temperature, vibration,
pressure, power draw) for a selected machine. Driven by a machine-selector parameter.

**CDA SQL Query:**

```sql
SELECT
    r.metric_name,
    r.value,
    r.unit,
    r.reading_timestamp
FROM fact_sensor_reading r
JOIN dim_machine m ON r.machine_key = m.machine_key
WHERE m.machine_name = ${selected_machine}
  AND m.is_current = TRUE
  AND r.reading_timestamp = (
      SELECT MAX(r2.reading_timestamp)
      FROM fact_sensor_reading r2
      WHERE r2.machine_key = r.machine_key
        AND r2.metric_name = r.metric_name
  )
ORDER BY r.metric_name;
```

**Chart type:** CCC Bullet/Gauge chart. One gauge per metric row. Needle position = `value`.

---

### Panel 3 — Anomaly Timeline

A reverse-chronological log of recent anomaly events across all machines, showing severity,
the raw sensor value, and the computed z-score. Supports drill-down filtering by machine
and severity.

**CDA SQL Query:**

```sql
SELECT
    ae.detected_at,
    m.machine_name,
    ae.metric_name,
    ae.severity,
    ae.value,
    ae.z_score_abs,
    ae.rolling_mean,
    ae.rolling_stddev
FROM fact_anomaly_event ae
JOIN dim_machine m ON ae.machine_key = m.machine_key
ORDER BY ae.detected_at DESC
LIMIT 100;
```

**Chart type:** HTML table with conditional row coloring by `severity`. Refreshes every 60 seconds.

---

### Panel 4 — Temperature Correlation

A dual-axis line chart comparing ambient weather temperature (from the OpenWeatherMap feed)
against internal machine sensor temperature over time. Useful for identifying whether
anomalies are caused by environmental conditions versus internal faults.

**CDA SQL Query:**

```sql
SELECT
    w.reading_timestamp,
    w.ambient_temperature_c,
    r.value AS sensor_temperature_c
FROM weather_readings w
JOIN fact_sensor_reading r
    ON  DATE_TRUNC('hour', r.reading_timestamp) = DATE_TRUNC('hour', w.reading_timestamp)
    AND r.metric_name = 'temperature'
JOIN dim_machine m ON r.machine_key = m.machine_key
WHERE m.machine_name = ${selected_machine}
  AND m.is_current = TRUE
  AND w.reading_timestamp >= NOW() - INTERVAL '24 hours'
ORDER BY w.reading_timestamp;
```

**Chart type:** Dual-axis line chart. Left axis: `sensor_temperature_c`. Right axis:
`ambient_temperature_c`. Both on shared X-axis (`reading_timestamp`).

---

### Panel 5 — Hourly Trends

A line chart showing the hourly average, minimum, and maximum for a selected metric on a
selected machine. Backed by the pre-aggregated `fact_hourly_rollup` table for fast rendering.

**CDA SQL Query:**

```sql
SELECT
    hr.hour_timestamp,
    hr.avg_value,
    hr.min_value,
    hr.max_value
FROM fact_hourly_rollup hr
JOIN dim_machine m ON hr.machine_key = m.machine_key
WHERE m.machine_name = ${selected_machine}
  AND m.is_current = TRUE
  AND hr.metric_name = ${selected_metric}
  AND hr.hour_timestamp >= NOW() - INTERVAL '7 days'
ORDER BY hr.hour_timestamp;
```

**Chart type:** Line chart with shaded band between `min_value` and `max_value`. Center line
represents `avg_value`.

---

### Panel 6 — Maintenance Prediction

A ranked table of machines ordered by anomaly event count in the last 7 days. High counts
indicate elevated wear or recurring faults and should be prioritized for inspection. Intended
as a leading indicator, not a definitive maintenance recommendation.

**CDA SQL Query:**

```sql
SELECT
    m.machine_name,
    m.machine_type,
    m.location,
    COUNT(ae.anomaly_event_id)                                       AS anomaly_count_7d,
    COUNT(CASE WHEN ae.severity = 'emergency' THEN 1 END)            AS emergency_count_7d,
    COUNT(CASE WHEN ae.severity = 'critical'  THEN 1 END)            AS critical_count_7d,
    MAX(ae.detected_at)                                              AS last_anomaly_at
FROM dim_machine m
LEFT JOIN fact_anomaly_event ae
    ON  ae.machine_key = m.machine_key
    AND ae.detected_at >= NOW() - INTERVAL '7 days'
WHERE m.is_current = TRUE
GROUP BY m.machine_name, m.machine_type, m.location
ORDER BY anomaly_count_7d DESC
LIMIT 15;
```

**Chart type:** HTML table. Color-code `anomaly_count_7d` column using thresholds (green < 5,
amber 5–15, red > 15).

---

### Panel 7 — Alert Log

A concise log of the 20 most recent emergency- or critical-severity anomaly events across all
machines. Intended as a first-response reference for the on-call maintenance technician.

**CDA SQL Query:**

```sql
SELECT
    ae.detected_at,
    m.machine_name,
    m.location,
    ae.metric_name,
    ae.severity,
    ae.value,
    ae.z_score_abs
FROM fact_anomaly_event ae
JOIN dim_machine m ON ae.machine_key = m.machine_key
WHERE ae.severity IN ('emergency', 'critical')
  AND m.is_current = TRUE
ORDER BY ae.detected_at DESC
LIMIT 20;
```

**Chart type:** HTML table with severity badge column. Auto-refreshes every 30 seconds.

---

## CDE Setup Instructions

1. **Deploy the BA Server** — Ensure Pentaho BA Server 9.x is running. The FactoryPulse
   PostgreSQL database must be reachable from the BA Server host.

2. **Create a JNDI data source** — In the BA Server web console, define a JNDI connection
   named `FactoryPulseDW` pointing to the PostgreSQL `factorypulse` database with credentials
   for `etl_user`.

3. **Create CDA data sources** — In CDE, create a new CDA file (`factorypulse_dashboard.cda`).
   For each panel above, add a SQL-over-JNDI data source using the `FactoryPulseDW` connection
   and paste the corresponding query. Parameterize `${selected_machine}` and `${selected_metric}`
   as CDA parameters.

4. **Build the dashboard layout** — In CDE Layout, create a responsive grid. Row 1: Machine
   Health Heatmap (full width). Row 2: Sensor Gauges (left) + Anomaly Timeline (right). Row 3:
   Temp Correlation (left) + Hourly Trends (right). Row 4: Maintenance Prediction (left) +
   Alert Log (right).

5. **Wire parameters** — Add a machine-selector drop-down component bound to `selected_machine`.
   Add a metric-selector drop-down bound to `selected_metric`. Wire both to the relevant panels.

6. **Configure auto-refresh** — Set `refreshPeriod = 30` (seconds) on Panels 3 (Anomaly
   Timeline) and 7 (Alert Log). Set `refreshPeriod = 60` on Panel 2 (Sensor Gauges).

7. **Publish** — Save and publish the dashboard to `/public/FactoryPulse/` on the BA Server
   repository. Share the URL with floor supervisors and the maintenance team.
