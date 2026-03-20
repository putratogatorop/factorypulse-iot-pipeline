# Anomaly Detection Methodology

## Overview

FactoryPulse uses **z-score based statistical anomaly detection** to identify out-of-range sensor
readings in real time. Each incoming sensor value is compared against a rolling window of recent
readings for the same machine and metric, allowing the system to flag deviations without requiring
manual threshold engineering per sensor.

---

## What Is Z-Score Based Anomaly Detection?

A z-score (also called a standard score) measures how many standard deviations a single observation
falls from the mean of a distribution. Applied to sensor data, it answers: *"Is this reading
unusually far from recent normal behavior?"*

### Formula

```
z = (x - μ) / σ
```

Where:
- `x` — the current sensor reading
- `μ` — the rolling mean of the last N readings for this sensor
- `σ` — the rolling standard deviation of the last N readings for this sensor
- `z` — the resulting z-score (signed distance from the mean in units of standard deviation)

A positive z-score means the reading is above the rolling mean; negative means below. The absolute
value `|z|` is used for threshold comparisons.

---

## Why a Rolling Window of 100 Readings?

Global statistics (computed over all historical data) are simple but brittle for manufacturing
sensor streams because:

- **Sensor drift** — Aging equipment naturally shifts its baseline over weeks or months. A global
  mean would classify normal drift as anomalous.
- **Seasonal / shift patterns** — Factory temperature and power draw vary with ambient conditions
  and production schedules. A rolling window naturally adapts to the current operating regime.
- **Cold-start tolerance** — A window of 100 readings (~1.7 hours at 1-minute intervals) is large
  enough to produce stable statistics while remaining small enough to respond to genuine regime
  changes quickly.

A window of 100 was chosen as a practical balance. Smaller windows (e.g., 20) react faster but
produce noisy z-scores; larger windows (e.g., 500) are more stable but slow to adapt.

---

## Severity Threshold Mapping

| Severity    | Condition       | Meaning                                                      |
|-------------|-----------------|--------------------------------------------------------------|
| `normal`    | `|z| <= 2`      | Reading is within expected variation; no action needed       |
| `warning`   | `2 < |z| <= 3`  | Mild deviation; worth logging but not urgent                 |
| `critical`  | `3 < |z| <= 4`  | Significant deviation; operator notification recommended     |
| `emergency` | `|z| > 4`       | Extreme deviation; immediate inspection required             |

These thresholds align with classical statistical interpretation: in a normal distribution, ~95.4%
of readings fall within ±2σ and ~99.7% within ±3σ. Values beyond ±4σ occur with probability
~0.006% under normality, making them strong candidates for genuine faults.

---

## Implementation in Pentaho PDI

The anomaly detection logic is spread across a dedicated PDI transformation
(`trf_anomaly_detection.ktr`) using standard PDI steps:

```
[Table Input]
     |
     |  SELECT sensor readings from staging + compute rolling μ and σ
     v
[Analytic Query]
     |
     |  Partition by machine_key + metric_name, order by reading_timestamp
     |  Compute ROLLING_AVG(100) and ROLLING_STD(100) over the window
     v
[Calculator]
     |
     |  z = (value - rolling_avg) / rolling_std
     |  z_abs = ABS(z)
     v
[Filter Rows]
     |
     |  Keep only rows where z_abs > 2  (warning or above)
     v
[Switch / Case]
     |
     +---> warning   (2 < z_abs <= 3)  --> Insert into fact_anomaly_event (severity='warning')
     |
     +---> critical  (3 < z_abs <= 4)  --> Insert into fact_anomaly_event (severity='critical')
     |
     +---> emergency (z_abs > 4)       --> Insert into fact_anomaly_event (severity='emergency')
                                            + Insert into dead_letter_queue (for alerting)
```

### Step Responsibilities

| PDI Step         | Role                                                                        |
|------------------|-----------------------------------------------------------------------------|
| Table Input      | Reads unprocessed staging rows since last high-water-mark                   |
| Analytic Query   | Computes rolling mean and standard deviation over a 100-row partition window |
| Calculator       | Applies the z-score formula and derives `z_abs`                             |
| Filter Rows      | Discards normal readings (`z_abs <= 2`) to reduce write volume              |
| Switch / Case    | Routes rows to the correct severity branch for insertion                    |

---

## Limitations

1. **Normality assumption** — Z-score analysis assumes sensor readings follow a roughly normal
   (bell-curve) distribution within each window. Sensors with skewed or multimodal distributions
   (e.g., binary on/off states, heavily right-tailed vibration data) will produce misleading scores.

2. **Slow drift is invisible** — If a sensor degrades gradually over many hours, each reading may
   differ from its neighbors by less than 2σ even though the cumulative drift is significant. The
   rolling window adapts alongside the drift, masking it.

3. **No multivariate correlation** — Each metric is evaluated independently. In practice, a faulty
   bearing may produce simultaneous anomalies in temperature, vibration, and current draw; the
   current approach does not exploit these co-occurrences to improve confidence or reduce
   false-positive rates.

4. **Fixed window size** — The window of 100 readings is applied uniformly regardless of metric
   type, machine class, or historical variability patterns.

---

## Future Improvements

| Approach                      | Benefit                                                                  |
|-------------------------------|--------------------------------------------------------------------------|
| **Isolation Forest**          | Tree-based, non-parametric; handles skewed and multimodal distributions  |
| **LSTM Autoencoders**         | Captures temporal sequence patterns; detects drift and slow degradation  |
| **Multivariate Correlation**  | Combines signals across metrics for higher-confidence fault detection    |
| **Adaptive Window Sizing**    | Tune window length per sensor class based on historical variance profile |
| **Changepoint Detection**     | Explicitly identify regime shifts (e.g., PELT, BOCPD algorithms)        |

These approaches would require a dedicated model-serving layer (e.g., MLflow + FastAPI) and are
beyond the scope of the current PDI-centric implementation, but represent a natural evolution path
as the platform matures.
