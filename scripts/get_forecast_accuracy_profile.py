#!/usr/bin/env python3
"""Build rolling forecast-accuracy profile for EMS planning."""
import json
import os
from datetime import datetime, timezone

HISTORY_PATHS = [
    "/config/ems_accuracy_history.json",
    "/opt/homeassistant/config/ems_accuracy_history.json",
]

DEFAULT_FACTOR = 0.85
DEFAULT_WINDOW_DAYS = 14


def clamp(value, lo, hi):
    return max(lo, min(hi, value))


def percentile(values, p):
    if not values:
        return 0.0
    if len(values) == 1:
        return float(values[0])
    values = sorted(float(v) for v in values)
    pos = (len(values) - 1) * p
    lower = int(pos)
    upper = min(lower + 1, len(values) - 1)
    if lower == upper:
        return values[lower]
    weight = pos - lower
    return values[lower] * (1 - weight) + values[upper] * weight


def find_history_path():
    for path in HISTORY_PATHS:
        if os.path.exists(path):
            return path
    return None


def emit_default(reason):
    payload = {
        "sample_days": 0,
        "avg_accuracy_pct": 0.0,
        "avg_ratio": 1.0,
        "median_ratio": 1.0,
        "p25_ratio": 1.0,
        "recommended_factor": DEFAULT_FACTOR,
        "reason": reason,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    print(json.dumps(payload))


def main():
    try:
        window_days = int(os.environ.get("EMS_ACCURACY_WINDOW_DAYS", DEFAULT_WINDOW_DAYS))
        window_days = max(3, min(60, window_days))

        path = find_history_path()
        if not path:
            emit_default("history_file_missing")
            return

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        days = data.get("days", [])
        if not isinstance(days, list) or not days:
            emit_default("history_empty")
            return

        ratios = []
        accuracies = []

        for entry in days[-window_days:]:
            if not isinstance(entry, dict):
                continue
            forecast = float(entry.get("forecast", 0) or 0)
            actual = float(entry.get("actual", 0) or 0)
            if forecast <= 0:
                continue

            ratio = actual / forecast
            error_pct = abs(actual - forecast) / forecast * 100
            accuracy_pct = clamp(100 - error_pct, 0, 100)

            ratios.append(ratio)
            accuracies.append(accuracy_pct)

        if not ratios:
            emit_default("history_no_valid_days")
            return

        avg_ratio = sum(ratios) / len(ratios)
        med_ratio = percentile(ratios, 0.5)
        p25_ratio = percentile(ratios, 0.25)
        avg_accuracy = sum(accuracies) / len(accuracies)

        # Conservative but stable correction: robust to outliers, avoids over-optimistic planning.
        base = 0.65 * med_ratio + 0.35 * avg_ratio
        if len(ratios) >= 10:
            base = min(base, (0.5 * base + 0.5 * p25_ratio))
        if avg_accuracy < 60:
            base *= 0.95
        recommended = clamp(base, 0.6, 1.0)

        payload = {
            "sample_days": len(ratios),
            "avg_accuracy_pct": round(avg_accuracy, 1),
            "avg_ratio": round(avg_ratio, 3),
            "median_ratio": round(med_ratio, 3),
            "p25_ratio": round(p25_ratio, 3),
            "recommended_factor": round(recommended, 3),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
        print(json.dumps(payload))
    except Exception as exc:
        emit_default(f"error: {exc}")


if __name__ == "__main__":
    main()
