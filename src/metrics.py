# src/metrics.py
from pathlib import Path
import numpy as np
import pandas as pd


def load_sms_events(csv_path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df["latency_ms"] = pd.to_numeric(df["latency_ms"], errors="coerce")
    df["unit_cost_usd"] = pd.to_numeric(df["unit_cost_usd"], errors="coerce").fillna(0.0)
    return df


def compute_route_window_metrics(df: pd.DataFrame, freq: str = "15min") -> pd.DataFrame:
    data = df.copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True)
    data["window"] = data["timestamp"].dt.floor(freq)
    data["is_delivered"] = (data["status"] == "DELIVERED").astype(int)

    grouped = data.groupby(["window", "vendor_route"], as_index=False).agg(
        total_messages=("message_id", "count"),
        delivered_count=("is_delivered", "sum"),
        delivery_rate=("is_delivered", "mean"),
        p95_latency_ms=("latency_ms", lambda s: float(s.quantile(0.95))),
        total_cost_usd=("unit_cost_usd", "sum"),
        delivered_cost_usd=("unit_cost_usd", lambda s: float(s[data.loc[s.index, "status"] == "DELIVERED"].sum())),
    )

    grouped["cost_per_delivered_usd"] = grouped.apply(
        lambda r: r["total_cost_usd"] / r["delivered_count"] if r["delivered_count"] > 0 else float("inf"),
        axis=1,
    )
    return grouped.sort_values(["vendor_route", "window"]).reset_index(drop=True)