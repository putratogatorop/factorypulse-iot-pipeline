"""Simulate IoT sensor data for 20 machines with 4 metrics each.

Generates realistic time-series data with normal patterns, anomalies, and machine-specific baselines.

Usage:
  python sensor_simulator.py --mode csv --hours 24
"""

import argparse
import csv
import os
import random
import sys
from datetime import datetime, timedelta

import numpy as np

random.seed(42)
np.random.seed(42)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'sensors')
NUM_MACHINES = 20

METRIC_PROFILES = {
    'temperature': {'mean': 55.0, 'std': 8.0, 'unit': '°C'},
    'pressure':    {'mean': 90.0, 'std': 15.0, 'unit': 'PSI'},
    'vibration':   {'mean': 3.5,  'std': 1.2, 'unit': 'mm/s'},
    'humidity':    {'mean': 45.0, 'std': 10.0, 'unit': '%RH'},
}

MACHINE_OFFSETS = {f"MCH-{i:03d}": {
    'temperature': np.random.uniform(-10, 10),
    'pressure': np.random.uniform(-20, 20),
    'vibration': np.random.uniform(-1, 1),
    'humidity': np.random.uniform(-5, 5),
} for i in range(1, NUM_MACHINES + 1)}

ANOMALY_RATE = 0.003


def generate_reading(machine_id, metric, timestamp, inject_anomaly=False):
    profile = METRIC_PROFILES[metric]
    offset = MACHINE_OFFSETS[machine_id][metric]
    base = profile['mean'] + offset
    value = base + np.random.normal(0, profile['std'] * 0.1)

    hour = timestamp.hour
    if metric == 'temperature':
        value += 5.0 * np.sin((hour - 6) * np.pi / 12)

    if inject_anomaly:
        anomaly_type = random.choice(['spike', 'drift', 'drop'])
        if anomaly_type == 'spike':
            value += profile['std'] * random.uniform(3, 6)
        elif anomaly_type == 'drift':
            value += profile['std'] * random.uniform(2, 4)
        elif anomaly_type == 'drop':
            value -= profile['std'] * random.uniform(3, 5)

    return round(value, 4)


def generate_csv(hours=24, interval_sec=60):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_file = os.path.join(OUTPUT_DIR, 'sensor_readings.csv')

    end_time = datetime.now()
    start_time = end_time - timedelta(hours=hours)
    current = start_time

    rows = []
    while current <= end_time:
        for i in range(1, NUM_MACHINES + 1):
            machine_id = f"MCH-{i:03d}"
            for metric in METRIC_PROFILES:
                inject = random.random() < ANOMALY_RATE
                value = generate_reading(machine_id, metric, current, inject)
                rows.append({
                    'machine_id': machine_id,
                    'metric_name': metric,
                    'reading_timestamp': current.strftime('%Y-%m-%d %H:%M:%S'),
                    'value': value,
                })
        current += timedelta(seconds=interval_sec)

    with open(output_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['machine_id', 'metric_name', 'reading_timestamp', 'value'])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} sensor readings to {output_file}")
    print(f"  Time range: {start_time} to {end_time}")
    print(f"  Machines: {NUM_MACHINES}, Metrics: {len(METRIC_PROFILES)}, Interval: {interval_sec}s")


def main():
    parser = argparse.ArgumentParser(description='IoT Sensor Simulator for FactoryPulse')
    parser.add_argument('--mode', choices=['csv'], default='csv')
    parser.add_argument('--hours', type=int, default=24, help='Hours of history')
    parser.add_argument('--interval', type=int, default=60, help='Seconds between readings')
    args = parser.parse_args()

    if args.mode == 'csv':
        generate_csv(hours=args.hours, interval_sec=args.interval)


if __name__ == '__main__':
    main()
