#!/usr/bin/env python3
"""Extract hourly PV forecasts from Solcast JSON file for EMS v2."""
import json
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

SOLCAST_PATHS = [
    "/config/solcast_solar/solcast.json",
    "/opt/homeassistant/config/solcast_solar/solcast.json",
]


def get_solcast_path():
    for path in SOLCAST_PATHS:
        if os.path.exists(path):
            return path
    return None


def get_local_tz():
    tz_name = os.environ.get("TZ", "Europe/Warsaw")
    try:
        return ZoneInfo(tz_name)
    except Exception:
        return ZoneInfo("UTC")


def main():
    try:
        path = get_solcast_path()
        if not path:
            raise FileNotFoundError("solcast.json not found")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        local_tz = get_local_tz()
        now = datetime.now(local_tz)
        today = now.date().isoformat()
        tomorrow = (now + timedelta(days=1)).date().isoformat()
        current_hour = now.hour

        today_hourly = {h: 0.0 for h in range(24)}
        tomorrow_hourly = {h: 0.0 for h in range(24)}

        # Solcast provides 30-minute intervals in UTC timestamps.
        for site_data in data.get("siteinfo", {}).values():
            for fc in site_data.get("forecasts", []):
                period_start = fc.get("period_start")
                if not period_start:
                    continue

                try:
                    dt_utc = datetime.fromisoformat(period_start.replace("Z", "+00:00"))
                    dt_local = dt_utc.astimezone(local_tz)
                    pv_kwh_half_hour = float(fc.get("pv_estimate", 0) or 0) * 0.5
                    hour = dt_local.hour
                    date_str = dt_local.date().isoformat()

                    if date_str == today:
                        today_hourly[hour] += pv_kwh_half_hour
                    elif date_str == tomorrow:
                        tomorrow_hourly[hour] += pv_kwh_half_hour
                except Exception:
                    continue

        today_remaining = sum(today_hourly[h] for h in range(current_hour, 24))
        tomorrow_total = sum(tomorrow_hourly.values())

        result = {
            "today": {f"{h:02d}": round(today_hourly[h], 3) for h in range(24)},
            "tomorrow": {f"{h:02d}": round(tomorrow_hourly[h], 3) for h in range(24)},
            "today_remaining_kwh": round(today_remaining, 2),
            "tomorrow_total_kwh": round(tomorrow_total, 2),
            "generated_at": now.isoformat(),
        }

        print(json.dumps(result))
    except Exception as e:
        print(
            json.dumps(
                {
                    "error": str(e),
                    "today": {f"{h:02d}": 0.0 for h in range(24)},
                    "tomorrow": {f"{h:02d}": 0.0 for h in range(24)},
                    "today_remaining_kwh": 0,
                    "tomorrow_total_kwh": 0,
                }
            )
        )


if __name__ == "__main__":
    main()
