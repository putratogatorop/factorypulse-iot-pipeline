"""Push real-time sensor events to Kafka for streaming ingestion."""

import json
import random
import time
import sys
from datetime import datetime

import numpy as np
from kafka import KafkaProducer

from sensor_simulator import generate_reading, METRIC_PROFILES

KAFKA_BOOTSTRAP = 'localhost:9093'
TOPIC = 'factorypulse-sensors'
NUM_MACHINES = 20
ANOMALY_RATE = 0.003

RATE = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0


def main():
    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP,
        value_serializer=lambda v: json.dumps(v).encode('utf-8'),
    )

    print(f"Producing sensor data to {TOPIC} at ~{RATE}/sec. Press Ctrl+C to stop.")
    count = 0
    try:
        while True:
            machine_id = f"MCH-{random.randint(1, NUM_MACHINES):03d}"
            metric = random.choice(list(METRIC_PROFILES.keys()))
            now = datetime.now()
            inject = random.random() < ANOMALY_RATE
            value = generate_reading(machine_id, metric, now, inject)

            event = {
                'machine_id': machine_id,
                'metric_name': metric,
                'reading_timestamp': now.strftime('%Y-%m-%d %H:%M:%S'),
                'value': value,
            }
            producer.send(TOPIC, value=event)
            count += 1
            if count % 100 == 0:
                print(f"  Sent {count} readings...")
            time.sleep(1.0 / RATE)
    except KeyboardInterrupt:
        print(f"\nStopped. Total readings sent: {count}")
    finally:
        producer.flush()
        producer.close()


if __name__ == '__main__':
    main()
