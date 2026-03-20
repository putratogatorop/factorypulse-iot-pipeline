#!/bin/bash
set -e

echo "=== FactoryPulse IoT Pipeline Setup ==="

echo "[1/5] Starting PostgreSQL and Kafka..."
docker-compose up -d
echo "Waiting for PostgreSQL..."
until docker exec factorypulse-postgres pg_isready -U etl_user -d factorypulse > /dev/null 2>&1; do
    sleep 2
done

echo "[2/5] Installing Python dependencies..."
pip install -r data-generators/requirements.txt

echo "[3/5] Generating machine metadata..."
cd data-generators
python generate_machines.py
cd ..

echo "[4/5] Creating database schema..."
for f in sql/01_create_schema.sql sql/02_create_dimensions.sql sql/03_create_facts.sql sql/04_create_partitions.sql sql/05_create_dead_letter.sql; do
    docker exec -i factorypulse-postgres psql -U etl_user -d factorypulse < "$f"
done

echo "[5/5] Generating sensor sample data (24h history)..."
cd data-generators
python sensor_simulator.py --mode csv --hours 24 --interval 60
cd ..

echo ""
echo "=== Setup Complete ==="
echo "Next steps:"
echo "  1. Open Pentaho Spoon"
echo "  2. Run pentaho/jobs/job_initial_setup.kjb"
echo "  3. Run pentaho/jobs/job_anomaly_scan.kjb (to detect anomalies in sample data)"
echo "  4. (Optional) Start streaming: python data-generators/kafka_sensor_producer.py"
echo "  5. (Optional) Run pentaho/jobs/job_stream_ingest.kjb"
