import pandas as pd
from src.anomalies import detect_delivery_anomalies


def test_detect_delivery_anomalies_flags_low_delivery_and_high_latency():
    metrics_df = pd.DataFrame(
        [
            {
                "window": pd.Timestamp("2026-11-30T12:00:00Z"),
                "vendor_route": "ROUTE_A",
                "total_messages": 100,
                "delivered_count": 97,
                "delivery_rate": 0.97,
                "p95_latency_ms": 1500.0,
                "cost_per_delivered_usd": 0.0098,
            },
            {
                "window": pd.Timestamp("2026-11-30T12:15:00Z"),
                "vendor_route": "ROUTE_B",
                "total_messages": 100,
                "delivered_count": 65,
                "delivery_rate": 0.65,
                "p95_latency_ms": 6200.0,
                "cost_per_delivered_usd": 0.0169,
            },
        ]
    )

    anomalies = detect_delivery_anomalies(
        metrics_df,
        min_delivery_rate=0.85,
        max_p95_latency_ms=4000.0,
    )

    assert len(anomalies) == 1
    row = anomalies.iloc[0]
    assert row["vendor_route"] == "ROUTE_B"
    assert bool(row["low_delivery_flag"]) is True
    assert bool(row["high_latency_flag"]) is True
    assert "LOW_DELIVERY_RATE" in row["anomaly_reason"]
    assert "HIGH_P95_LATENCY" in row["anomaly_reason"]


def test_detect_delivery_anomalies_zero_delivery_rate():
    metrics_df = pd.DataFrame(
        [
            {
                "window": pd.Timestamp("2026-11-30T12:30:00Z"),
                "vendor_route": "ROUTE_C",
                "total_messages": 50,
                "delivered_count": 0,
                "delivery_rate": 0.0,
                "p95_latency_ms": 2000.0,
                "cost_per_delivered_usd": float("inf"),
            }
        ]
    )

    anomalies = detect_delivery_anomalies(metrics_df)

    assert len(anomalies) == 1
    assert anomalies.iloc[0]["delivery_rate"] == 0.0
    assert bool(anomalies.iloc[0]["is_anomaly"]) is True


def test_detect_delivery_anomalies_empty_input():
    empty_metrics = pd.DataFrame(
        columns=["window", "vendor_route", "delivery_rate", "p95_latency_ms"]
    )

    anomalies = detect_delivery_anomalies(empty_metrics)

    assert anomalies.empty
    assert "anomaly_reason" in anomalies.columns