SET search_path TO factorypulse;

CREATE TABLE IF NOT EXISTS dead_letter_sensor (
    id SERIAL PRIMARY KEY,
    raw_message TEXT,
    error_reason VARCHAR(200),
    source_system VARCHAR(50),
    received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_dead_letter_received ON dead_letter_sensor(received_at);

CREATE TABLE IF NOT EXISTS weather_readings (
    weather_id SERIAL PRIMARY KEY,
    reading_timestamp TIMESTAMP NOT NULL,
    ambient_temperature DECIMAL(6,2),
    source VARCHAR(50) DEFAULT 'open-meteo',
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_weather_timestamp ON weather_readings(reading_timestamp);
