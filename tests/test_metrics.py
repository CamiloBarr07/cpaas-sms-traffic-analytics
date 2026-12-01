import math
import pandas as pd
import pytest
from src.metrics import compute_route_window_metrics, load_sms_events


def test_compute_route_window_metrics_basic():
    df = pd.DataFrame(
        [
            {
                "message_id": "1",
                "timestamp": "2026-11-30T12:02:00Z",
                "destination_mcc_mnc": "732101",
                "vendor_route": "ROUTE_A",
                "status": "DELIVERED",
                "error_code": None,
                "latency_ms": 1000,
                "unit_cost_usd": 0.01,
            },
            {
                "message_id": "2",
                "timestamp": "2026-11-30T12:10:00Z",
                "destination_mcc_mnc": "732101",
                "vendor_route": "ROUTE_A",
                "status": "FAILED",
                "error_code": "E_THROTTLED",
                "latency_ms": 3000,
                "unit_cost_usd": 0.01,
            },
        ]
    )

    result = compute_route_window_metrics(df, freq="15min")

    assert len(result) == 1
    row = result.iloc[0]
    assert row["vendor_route"] == "ROUTE_A"
    assert row["total_messages"] == 2
    assert row["delivered_count"] == 1
    assert math.isclose(row["delivery_rate"], 0.5)
    assert math.isclose(row["total_cost_usd"], 0.02)
    assert math.isclose(row["delivered_cost_usd"], 0.01)
    assert math.isclose(row["cost_per_delivered_usd"], 0.02)


def test_zero_delivered_messages_sets_infinite_cost_per_delivered():
    df = pd.DataFrame(
        [
            {
                "message_id": "10",
                "timestamp": "2026-11-30T13:00:00Z",
                "destination_mcc_mnc": "732123",
                "vendor_route": "ROUTE_B",
                "status": "UNDELIVERED",
                "error_code": "E_CARRIER_REJECT",
                "latency_ms": 5000,
                "unit_cost_usd": 0.008,
            },
            {
                "message_id": "11",
                "timestamp": "2026-11-30T13:05:00Z",
                "destination_mcc_mnc": "732123",
                "vendor_route": "ROUTE_B",
                "status": "EXPIRED",
                "error_code": "E_EXPIRED",
                "latency_ms": 7000,
                "unit_cost_usd": 0.008,
            },
        ]
    )

    result = compute_route_window_metrics(df, freq="15min")

    assert len(result) == 1
    row = result.iloc[0]
    assert row["delivered_count"] == 0
    assert math.isclose(row["delivery_rate"], 0.0)
    assert math.isclose(row["total_cost_usd"], 0.016)
    assert math.isclose(row["delivered_cost_usd"], 0.0)
    assert math.isinf(row["cost_per_delivered_usd"])


def test_compute_route_window_metrics_empty_dataframe():
    empty_df = pd.DataFrame(
        columns=[
            "message_id",
            "timestamp",
            "destination_mcc_mnc",
            "vendor_route",
            "status",
            "error_code",
            "latency_ms",
            "unit_cost_usd",
        ]
    )

    result = compute_route_window_metrics(empty_df, freq="15min")

    assert result.empty
    assert "cost_per_delivered_usd" in result.columns


def test_load_sms_events_from_csv(tmp_path):
    csv_file = tmp_path / "events.csv"
    csv_file.write_text(
        "message_id,timestamp,destination_mcc_mnc,vendor_route,status,error_code,latency_ms,unit_cost_usd\n"
        "id-1,2026-11-30T12:00:00Z,732101,ROUTE_A,DELIVERED,,1200,0.01\n",
        encoding="utf-8",
    )

    loaded = load_sms_events(csv_file)
    assert len(loaded) == 1
    assert pd.api.types.is_datetime64_any_dtype(loaded["timestamp"])
    assert loaded["unit_cost_usd"].iloc[0] == pytest.approx(0.01)