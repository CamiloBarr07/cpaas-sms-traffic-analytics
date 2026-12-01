from datetime import datetime, timedelta, timezone
from pathlib import Path
import uuid
import numpy as np
import pandas as pd

def generate_sms_events(n_rows: int = 5000, seed: int = 42, start_time: datetime | None = None) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base_dt = start_time or datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
    routes = ["ROUTE_A_TIER1", "ROUTE_B_BACKUP", "ROUTE_C_DIRECT"]
    operators = ["732101", "732123", "732111"]
    error_codes = ["E_HANDSET_UNREACHABLE", "E_THROTTLED", "E_CARRIER_REJECT", "E_EXPIRED"]
    offsets_minutes = np.sort(rng.integers(0, 180, size=n_rows))
    timestamps = [base_dt + timedelta(minutes=int(m)) for m in offsets_minutes]
    route_choice = rng.choice(routes, size=n_rows, p=[0.5, 0.3, 0.2])
    operator_choice = rng.choice(operators, size=n_rows, p=[0.45, 0.35, 0.2])
    statuses = []
    errors = []
    latencies = []
    costs = []
    for ts, route in zip(timestamps, route_choice):
        in_anomaly_window = (
            route == "ROUTE_B_BACKUP"
            and base_dt + timedelta(minutes=75) <= ts <= base_dt + timedelta(minutes=115)
        )
        if in_anomaly_window:
            delivery_prob = 0.68
            latency = int(max(250, rng.normal(loc=6200, scale=1800)))
            cost = 0.0110
        elif route == "ROUTE_A_TIER1":
            delivery_prob = 0.97
            latency = int(max(150, rng.normal(loc=1350, scale=350)))
            cost = 0.0095
        elif route == "ROUTE_B_BACKUP":
            delivery_prob = 0.93
            latency = int(max(200, rng.normal(loc=2100, scale=500)))
            cost = 0.0072
        else:
            delivery_prob = 0.95
            latency = int(max(180, rng.normal(loc=1600, scale=420)))
            cost = 0.0082
        if rng.random() < delivery_prob:
            status = "DELIVERED"
            err = None
        else:
            status = str(rng.choice(["FAILED", "UNDELIVERED", "EXPIRED"], p=[0.45, 0.35, 0.20]))
            err = "E_THROTTLED" if in_anomaly_window and rng.random() < 0.6 else str(rng.choice(error_codes))
        statuses.append(status)
        errors.append(err)
        latencies.append(latency)
        costs.append(cost)
    return pd.DataFrame({
        "message_id": [str(uuid.uuid4()) for _ in range(n_rows)],
        "timestamp": timestamps,
        "destination_mcc_mnc": operator_choice,
        "vendor_route": route_choice,
        "status": statuses,
        "error_code": errors,
        "latency_ms": latencies,
        "unit_cost_usd": costs,
    })

if __name__ == "__main__":
    output_path = Path("data/sample/sms_events_sample.csv")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = generate_sms_events()
    df.to_csv(output_path, index=False)
    print(f"Generados {len(df)} registros en {output_path}")
