SET search_path TO factorypulse;

CREATE TABLE IF NOT EXISTS dim_machine (
    machine_key SERIAL PRIMARY KEY,
    machine_id VARCHAR(20) NOT NULL UNIQUE,
    machine_name VARCHAR(100) NOT NULL,
    machine_type VARCHAR(50) NOT NULL,
    location VARCHAR(50) NOT NULL,
    install_date DATE,
    last_maintenance_date DATE,
    status VARCHAR(20) DEFAULT 'active'
);

CREATE TABLE IF NOT EXISTS dim_sensor_type (
    sensor_type_key SERIAL PRIMARY KEY,
    metric_name VARCHAR(50) NOT NULL UNIQUE,
    unit VARCHAR(20) NOT NULL,
    normal_min DECIMAL(10,4),
    normal_max DECIMAL(10,4),
    warning_threshold DECIMAL(6,3) DEFAULT 2.0,
    critical_threshold DECIMAL(6,3) DEFAULT 3.0,
    emergency_threshold DECIMAL(6,3) DEFAULT 4.0
);

CREATE TABLE IF NOT EXISTS dim_maintenance_schedule (
    schedule_key SERIAL PRIMARY KEY,
    machine_key INT REFERENCES dim_machine(machine_key),
    scheduled_date DATE NOT NULL,
    maintenance_type VARCHAR(50) NOT NULL,
    is_completed BOOLEAN DEFAULT FALSE,
    actual_date DATE
);

INSERT INTO dim_sensor_type (metric_name, unit, normal_min, normal_max, warning_threshold, critical_threshold, emergency_threshold) VALUES
    ('temperature', '°C', 20.0, 85.0, 2.0, 3.0, 4.0),
    ('pressure', 'PSI', 30.0, 150.0, 2.0, 3.0, 4.0),
    ('vibration', 'mm/s', 0.0, 10.0, 2.5, 3.5, 4.5),
    ('humidity', '%RH', 20.0, 80.0, 2.0, 3.0, 4.0)
ON CONFLICT (metric_name) DO NOTHING;
