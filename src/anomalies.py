# src/anomalies.py
import pandas as pd


def detect_delivery_anomalies(
    metrics_df: pd.DataFrame,
    min_delivery_rate: float = 0.85,
    max_p95_latency_ms: float = 4000.0,
) -> pd.DataFrame:
    flagged = metrics_df.copy()
    flagged["low_delivery_flag"] = flagged["delivery_rate"] < min_delivery_rate
    flagged["high_latency_flag"] = flagged["p95_latency_ms"] > max_p95_latency_ms
    flagged["is_anomaly"] = flagged["low_delivery_flag"] | flagged["high_latency_flag"]
    return flagged[flagged["is_anomaly"]].reset_index(drop=True)