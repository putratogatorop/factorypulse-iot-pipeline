SET search_path TO factorypulse;

CREATE TABLE IF NOT EXISTS fact_sensor_reading (
    reading_id BIGSERIAL,
    machine_key INT REFERENCES dim_machine(machine_key),
    sensor_type_key INT REFERENCES dim_sensor_type(sensor_type_key),
    reading_timestamp TIMESTAMP NOT NULL,
    value DECIMAL(10,4) NOT NULL,
    z_score DECIMAL(6,3),
    is_anomaly BOOLEAN DEFAULT FALSE,
    etl_load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) PARTITION BY RANGE (reading_timestamp);

CREATE TABLE IF NOT EXISTS fact_anomaly_event (
    anomaly_id SERIAL PRIMARY KEY,
    machine_key INT REFERENCES dim_machine(machine_key),
    sensor_type_key INT REFERENCES dim_sensor_type(sensor_type_key),
    detected_at TIMESTAMP NOT NULL,
    severity VARCHAR(10) NOT NULL,
    value DECIMAL(10,4) NOT NULL,
    z_score DECIMAL(6,3) NOT NULL,
    rolling_avg DECIMAL(10,4),
    rolling_stddev DECIMAL(10,4),
    acknowledged BOOLEAN DEFAULT FALSE
);

CREATE INDEX idx_anomaly_severity ON fact_anomaly_event(severity);
CREATE INDEX idx_anomaly_detected ON fact_anomaly_event(detected_at);

CREATE TABLE IF NOT EXISTS fact_hourly_rollup (
    rollup_id SERIAL PRIMARY KEY,
    machine_key INT REFERENCES dim_machine(machine_key),
    sensor_type_key INT REFERENCES dim_sensor_type(sensor_type_key),
    hour_timestamp TIMESTAMP NOT NULL,
    avg_value DECIMAL(10,4),
    min_value DECIMAL(10,4),
    max_value DECIMAL(10,4),
    stddev_value DECIMAL(10,4),
    reading_count INT,
    anomaly_count INT DEFAULT 0
);

CREATE INDEX idx_rollup_hour ON fact_hourly_rollup(hour_timestamp);
CREATE UNIQUE INDEX idx_rollup_unique ON fact_hourly_rollup(machine_key, sensor_type_key, hour_timestamp);
