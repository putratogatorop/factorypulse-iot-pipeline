"""Generate machine metadata and maintenance schedules for FactoryPulse."""

import csv
import os
import random
from datetime import date, timedelta
from faker import Faker

fake = Faker()
Faker.seed(42)
random.seed(42)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'machines')
MACHINES_FILE = os.path.join(OUTPUT_DIR, 'machines.csv')
SCHEDULE_FILE = os.path.join(OUTPUT_DIR, 'maintenance_schedule.csv')

NUM_MACHINES = 20
MACHINE_TYPES = ['CNC Mill', 'Hydraulic Press', 'Conveyor Belt', 'Compressor', 'Welding Robot']
LOCATIONS = ['Hall A', 'Hall B', 'Hall C', 'Outdoor Yard', 'Cleanroom']
MAINTENANCE_TYPES = ['Preventive', 'Calibration', 'Oil Change', 'Belt Replacement', 'Full Inspection']


def generate():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    machines = []
    for i in range(1, NUM_MACHINES + 1):
        install = date(2020, 1, 1) + timedelta(days=random.randint(0, 1500))
        last_maint = install + timedelta(days=random.randint(30, 365))
        machines.append({
            'machine_id': f"MCH-{i:03d}",
            'machine_name': f"{random.choice(MACHINE_TYPES)} #{i}",
            'machine_type': random.choice(MACHINE_TYPES),
            'location': random.choice(LOCATIONS),
            'install_date': install.isoformat(),
            'last_maintenance_date': last_maint.isoformat(),
            'status': random.choices(['active', 'maintenance', 'offline'], weights=[0.8, 0.15, 0.05])[0],
        })

    with open(MACHINES_FILE, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(machines[0].keys()))
        writer.writeheader()
        writer.writerows(machines)

    schedules = []
    for m in machines:
        num_events = random.randint(4, 12)
        for _ in range(num_events):
            sched_date = date.fromisoformat(m['install_date']) + timedelta(days=random.randint(30, 2000))
            is_past = sched_date < date.today()
            schedules.append({
                'machine_id': m['machine_id'],
                'scheduled_date': sched_date.isoformat(),
                'maintenance_type': random.choice(MAINTENANCE_TYPES),
                'is_completed': is_past,
                'actual_date': (sched_date + timedelta(days=random.randint(-2, 5))).isoformat() if is_past else '',
            })

    with open(SCHEDULE_FILE, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(schedules[0].keys()))
        writer.writeheader()
        writer.writerows(schedules)

    print(f"Generated {len(machines)} machines to {MACHINES_FILE}")
    print(f"Generated {len(schedules)} maintenance events to {SCHEDULE_FILE}")


if __name__ == '__main__':
    generate()
