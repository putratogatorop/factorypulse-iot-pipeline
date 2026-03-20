# FactoryPulse — IoT Sensor Monitoring & Anomaly Detection Pipeline

`Pentaho PDI` | `PostgreSQL` | `Apache Kafka` | `Docker` | `Python`

---

## Business Case

FactoryPulse is a fictional mid-size manufacturer operating three production facilities. Each
facility runs dozens of CNC machines, conveyor systems, and HVAC units — all instrumented with
sensors capturing temperature, vibration, pressure, and power draw every minute.

**The problem:** The operations team was relying on manual spot-checks and reactive maintenance.
Equipment failures were costing an estimated $40K per unplanned downtime event. The goal was to
build a data pipeline that could:

1. Ingest high-frequency sensor readings from a Kafka stream in near real-time
2. Detect statistical anomalies automatically and route alerts to a dead-letter queue
3. Roll up raw readings to hourly aggregates for trend analysis
4. Correlate sensor data with ambient weather conditions from an external API
5. Surface all of this through an operational CDE dashboard visible to floor supervisors

---

## Architecture

```
+------------------+     +-------+     +-------------------+     +------------+
| Sensor Simulator |---->| Kafka |---->| PDI: stream_ingest|---->|            |
| (Python)         |     | Topic |     | (KTR)             |     |            |
+------------------+     +-------+     +-------------------+     | PostgreSQL |
                                                                  |            |
+------------------+     +-------------------+                   | staging    |
| CSV Batch Files  |---->| PDI: batch_ingest |------------------>| fact_*     |
| (24h history)    |     | (KTR)             |     +------------>| dim_*      |
+------------------+     +-------------------+     |             |            |
                                                   |             +-----+------+
+------------------+     +-------------------+     |                   |
| OpenWeather API  |---->| PDI: weather_fetch|-----+                   |
| (REST/JSON)      |     | (KTR)             |                         |
+------------------+     +-------------------+                         |
                                                                        v
                         +-------------------+                   +------------+
                         | PDI: anomaly_     |                   |    CDE     |
                         | detection (KTR)   |<------------------| Dashboard  |
                         +-------------------+     reads         +------------+
                                  |
                                  v
                         dead_letter_queue (alerts)
```

---

## Tech Stack

| Layer              | Technology                  | Purpose                                    |
|--------------------|-----------------------------|--------------------------------------------|
| Message Broker     | Apache Kafka 3.x            | Real-time sensor event streaming           |
| ETL Orchestration  | Pentaho PDI (Spoon) 9.x     | Transformations, jobs, scheduling          |
| Database           | PostgreSQL 15               | Star schema, partitioned fact tables       |
| Data Generation    | Python 3.x + numpy          | Simulated sensor streams and CSV batches   |
| Weather Source     | OpenWeatherMap API (free)   | Ambient temperature and humidity readings  |
| Containerization   | Docker + Docker Compose     | Reproducible local environment             |
| Dashboard          | Pentaho CDE (BA Server)     | Operational monitoring UI                  |

---

## Prerequisites

- **Docker Desktop** (with Compose v2)
- **Python 3.9+** with `pip`
- **Pentaho PDI 9.x** (Community Edition) — Spoon on local machine
- **numpy**, **kafka-python**, **requests** (installed via `requirements.txt`)
- An **OpenWeatherMap API key** (free tier, set as `OWM_API_KEY` env variable)

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/yourname/factorypulse-iot-pipeline.git
cd factorypulse-iot-pipeline

# 2. Run the automated setup (starts Docker, creates schema, seeds 24h of data)
chmod +x setup.sh
./setup.sh

# 3. Open Pentaho Spoon and run the initial load job
#    File → Open → pentaho/jobs/job_initial_setup.kjb → Run

# 4. Scan for anomalies in the seeded data
#    File → Open → pentaho/jobs/job_anomaly_scan.kjb → Run

# 5. (Optional) Start the live Kafka stream
python data-generators/kafka_sensor_producer.py

# 6. (Optional) Start the stream ingest job
#    File → Open → pentaho/jobs/job_stream_ingest.kjb → Run
```

---

## Data Sources

| Source                  | Type         | Ingestion Method                            |
|-------------------------|--------------|---------------------------------------------|
| Sensor Simulator        | Python/CSV   | Batch CSV or Kafka topic `sensor-readings`  |
| OpenWeatherMap API      | REST/JSON    | PDI HTTP Client step, polled every 15 min   |
| Machine Metadata        | CSV seed     | One-time load via `generate_machines.py`    |

---

## Schema Overview

### Fact Tables

| Table                  | Granularity              | Notes                                            |
|------------------------|--------------------------|--------------------------------------------------|
| `fact_sensor_reading`  | One row per reading      | Partitioned by month on `reading_timestamp`      |
| `fact_hourly_rollup`   | One row per machine/hour | Pre-aggregated avg/min/max for dashboard queries |
| `fact_anomaly_event`   | One anomaly per row      | Includes z-score, severity, and detection time   |

### Dimension Tables

| Table             | SCD Type | Description                                       |
|-------------------|----------|---------------------------------------------------|
| `dim_machine`     | Type 2   | Machine metadata with effective date tracking     |
| `dim_sensor`      | Type 1   | Sensor specifications per machine                 |
| `dim_date`        | Static   | Pre-populated calendar table (2020–2030)          |

All fact tables use PostgreSQL **range partitioning** by month, and a `dead_letter_queue` table
captures failed or emergency-severity records for downstream alerting.

---

## Anomaly Detection

Anomaly detection uses a **z-score approach** computed over a rolling window of 100 readings per
sensor. Readings are classified as `warning` (|z| > 2), `critical` (|z| > 3), or `emergency`
(|z| > 4) and written to `fact_anomaly_event`.

For full methodology, formulas, PDI implementation details, and known limitations, see:
[docs/anomaly-detection.md](docs/anomaly-detection.md)

---

## PDI Transformations

| File                              | Description                                                    |
|-----------------------------------|----------------------------------------------------------------|
| `trf_ingest_sensor_batch.ktr`     | Reads CSV sensor files, validates, loads to staging            |
| `trf_ingest_sensor_stream.ktr`    | Consumes Kafka topic, deserializes JSON, loads to staging      |
| `trf_anomaly_detection.ktr`       | Computes rolling z-scores, routes anomalies by severity        |
| `trf_hourly_rollup.ktr`           | Aggregates staging rows to hourly avg/min/max per machine      |
| `trf_dim_machine_scd2.ktr`        | Maintains SCD Type 2 history for machine dimension             |
| `trf_weather_fetch.ktr`           | Calls OpenWeatherMap API, parses JSON, inserts weather readings |
| `trf_dead_letter_reprocess.ktr`   | Retries and reprocesses failed records from dead-letter queue  |

---

## PDI Jobs

| File                        | Schedule              | Description                                           |
|-----------------------------|-----------------------|-------------------------------------------------------|
| `job_initial_setup.kjb`     | Run once              | Creates schema, loads dimensions, seeds data          |
| `job_hourly_etl.kjb`        | Every hour            | Batch ingest → rollup → anomaly scan sequence         |
| `job_anomaly_scan.kjb`      | Every 15 minutes      | Standalone anomaly scan on unprocessed staging rows   |
| `job_stream_ingest.kjb`     | Continuous / on-demand| Runs Kafka consumer transformation in a loop          |
| `job_weather_fetch.kjb`     | Every 15 minutes      | Fetches and stores weather readings from API          |
| `job_maintenance_report.kjb`| Daily at 06:00        | Produces anomaly summary report for operations team   |

---

## Key Techniques

- **Kafka streaming ingestion** — PDI Kafka Consumer step with JSON deserialization and
  configurable consumer group offsets
- **Z-score anomaly detection** — Rolling window statistical analysis using PDI Analytic Query +
  Calculator steps; see [docs/anomaly-detection.md](docs/anomaly-detection.md)
- **Table partitioning** — PostgreSQL range partitioning on `reading_timestamp` with monthly
  child tables for query performance on large fact tables
- **Dead-letter pattern** — Emergency anomalies and parse failures routed to a separate queue
  for retry and alerting without blocking the main pipeline
- **BA Server scheduling** — Jobs registered with Pentaho BA Server for cron-based execution
  without external scheduler dependencies
- **Rolling window analytics** — PDI Analytic Query step computes per-partition window functions
  (rolling mean, rolling stddev) without requiring a database round-trip
- **SCD Type 2** — Machine dimension tracks historical configuration changes with effective
  date ranges and `is_current` flag

---

## CDE Dashboard

The operational dashboard (`dashboards/`) provides floor supervisors with a live view of factory
health. Seven panels are configured:

1. **Machine Health Heatmap** — Color-coded grid of all machines by current anomaly severity
2. **Real-Time Sensor Gauges** — Dial gauges for selected machine (temp, vibration, pressure, power)
3. **Anomaly Timeline** — Scrolling log of recent anomaly events with severity badges
4. **Temperature Correlation** — Dual-axis chart overlaying ambient weather vs. machine sensor temp
5. **Hourly Trends** — Line chart of avg/min/max for a selected metric and machine
6. **Maintenance Prediction** — Ranked list of machines by anomaly frequency (last 7 days)
7. **Alert Log** — Most recent 20 emergency/critical events with machine name and timestamp

See [dashboards/README.md](dashboards/README.md) for CDA query details and CDE setup instructions.

---

## Project Structure

```
factorypulse-iot-pipeline/
├── data-generators/
│   ├── generate_machines.py       # Seeds machine and sensor dimension CSVs
│   ├── sensor_simulator.py        # Generates sensor readings (CSV or Kafka)
│   ├── kafka_sensor_producer.py   # Live Kafka producer for streaming mode
│   └── requirements.txt
├── sql/
│   ├── 01_create_schema.sql
│   ├── 02_create_dimensions.sql
│   ├── 03_create_facts.sql
│   ├── 04_create_partitions.sql
│   └── 05_create_dead_letter.sql
├── pentaho/
│   ├── transformations/
│   │   ├── trf_ingest_sensor_batch.ktr
│   │   ├── trf_ingest_sensor_stream.ktr
│   │   ├── trf_anomaly_detection.ktr
│   │   ├── trf_hourly_rollup.ktr
│   │   ├── trf_dim_machine_scd2.ktr
│   │   ├── trf_weather_fetch.ktr
│   │   └── trf_dead_letter_reprocess.ktr
│   ├── jobs/
│   │   ├── job_initial_setup.kjb
│   │   ├── job_hourly_etl.kjb
│   │   ├── job_anomaly_scan.kjb
│   │   ├── job_stream_ingest.kjb
│   │   ├── job_weather_fetch.kjb
│   │   └── job_maintenance_report.kjb
│   └── config/
│       └── kettle.properties
├── docs/
│   └── anomaly-detection.md
├── dashboards/
│   └── README.md
├── data/
│   ├── sensors/                   # Generated CSV sensor readings (gitignored)
│   ├── machines/                  # Generated machine seed CSVs (gitignored)
│   └── weather/                   # Fetched weather snapshots (gitignored)
├── docker-compose.yml
├── setup.sh
├── .gitignore
└── README.md
```

---

## License

MIT — see [LICENSE](LICENSE) for details.
