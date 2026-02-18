#!/usr/bin/env python3
"""EMS v2 hourly profiler and forecast-vs-actual analyzer."""
import json
import os
import sqlite3
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

DB_PATHS = [
    "/config/home-assistant_v2.db",
    "/opt/homeassistant/config/home-assistant_v2.db",
]

SOLCAST_PATHS = [
    "/config/solcast_solar/solcast.json",
    "/opt/homeassistant/config/solcast_solar/solcast.json",
]

PV_POWER_SENSOR = "sensor.emma_pv_output_power"
LOAD_POWER_SENSOR = "sensor.emma_moc_obciazenia"
TODAY_CONSUMPTION_SENSOR = "sensor.emma_zuzycie_dzisiaj"
TODAY_GRID_IMPORT_SENSOR = "sensor.emma_supply_from_grid_today"


def get_local_tz():
    tz_name = os.environ.get("TZ", "Europe/Warsaw")
    try:
        return ZoneInfo(tz_name)
    except Exception:
        return ZoneInfo("UTC")


def find_existing(paths):
    for path in paths:
        if os.path.exists(path):
            return path
    return None


def empty_hour_map(default=0.0):
    return {f"{h:02d}": default for h in range(24)}


def round_map(values, digits=3):
    out = {}
    for k, v in values.items():
        try:
            out[k] = round(float(v), digits)
        except Exception:
            out[k] = 0.0
    return out


def int_map(values):
    out = {}
    for k, v in values.items():
        try:
            out[k] = int(round(float(v)))
        except Exception:
            out[k] = 0
    return out


def clamp(value, lo, hi):
    return max(lo, min(hi, value))


def get_latest_state(conn, entity_id):
    cur = conn.cursor()
    row = cur.execute(
        """
        SELECT s.state
        FROM states s
        JOIN states_meta m ON s.metadata_id = m.metadata_id
        WHERE m.entity_id = ?
        ORDER BY s.state_id DESC
        LIMIT 1
        """,
        (entity_id,),
    ).fetchone()
    if not row:
        return None
    return row[0]


def query_hourly_stats(conn, statistic_id, where_sql, where_params):
    cur = conn.cursor()
    rows = cur.execute(
        f"""
        SELECT
          CAST(strftime('%H', datetime(start_ts, 'unixepoch', 'localtime')) AS INTEGER) AS hour,
          AVG(mean) AS avg_mean_w,
          MAX(max) AS max_w,
          COUNT(*) AS cnt
        FROM statistics
        WHERE metadata_id = (
          SELECT id FROM statistics_meta WHERE statistic_id = ?
        )
          AND {where_sql}
        GROUP BY hour
        ORDER BY hour
        """,
        (statistic_id, *where_params),
    ).fetchall()

    kwh_map = empty_hour_map(0.0)
    max_map = empty_hour_map(0.0)
    sample_hours = 0

    for hour, avg_mean_w, max_w, cnt in rows:
        key = f"{int(hour):02d}"
        kwh_map[key] = (float(avg_mean_w or 0.0) / 1000.0)
        max_map[key] = float(max_w or 0.0)
        sample_hours += int(cnt or 0)

    return kwh_map, max_map, sample_hours


def parse_solcast_hourly(local_tz):
    path = find_existing(SOLCAST_PATHS)
    today_map = empty_hour_map(0.0)
    tomorrow_map = empty_hour_map(0.0)

    if not path:
        return today_map, tomorrow_map

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    now_local = datetime.now(local_tz)
    today = now_local.date().isoformat()
    tomorrow = (now_local + timedelta(days=1)).date().isoformat()

    for site in data.get("siteinfo", {}).values():
        for fc in site.get("forecasts", []):
            period_start = fc.get("period_start")
            if not period_start:
                continue
            try:
                dt_utc = datetime.fromisoformat(period_start.replace("Z", "+00:00"))
                dt_local = dt_utc.astimezone(local_tz)
                d = dt_local.date().isoformat()
                h = f"{dt_local.hour:02d}"
                pv_kwh = float(fc.get("pv_estimate", 0) or 0) * 0.5
                if d == today:
                    today_map[h] += pv_kwh
                elif d == tomorrow:
                    tomorrow_map[h] += pv_kwh
            except Exception:
                continue

    return today_map, tomorrow_map


def map_sum(values):
    return sum(float(v or 0.0) for v in values.values())


def main():
    local_tz = get_local_tz()
    now_local = datetime.now(local_tz)

    today_prod = empty_hour_map(0.0)
    today_load = empty_hour_map(0.0)
    today_pv_max = empty_hour_map(0.0)
    today_load_max = empty_hour_map(0.0)

    profile_prod = empty_hour_map(0.0)
    profile_load = empty_hour_map(0.0)
    profile_pv_max = empty_hour_map(0.0)
    profile_load_max = empty_hour_map(0.0)

    sample_hours_14d = 0
    self_suff = 0.0

    db_path = find_existing(DB_PATHS)
    if db_path:
        conn = sqlite3.connect(db_path)
        try:
            today_where = "date(datetime(start_ts, 'unixepoch', 'localtime')) = date('now', 'localtime')"
            profile_where = "start_ts > strftime('%s', 'now', '-14 days')"

            today_prod, today_pv_max, _ = query_hourly_stats(conn, PV_POWER_SENSOR, today_where, ())
            today_load, today_load_max, _ = query_hourly_stats(conn, LOAD_POWER_SENSOR, today_where, ())

            profile_prod, profile_pv_max, pv_hours = query_hourly_stats(conn, PV_POWER_SENSOR, profile_where, ())
            profile_load, profile_load_max, load_hours = query_hourly_stats(conn, LOAD_POWER_SENSOR, profile_where, ())
            sample_hours_14d = int(min(pv_hours, load_hours))

            cons_today = float(get_latest_state(conn, TODAY_CONSUMPTION_SENSOR) or 0)
            grid_import_today = float(get_latest_state(conn, TODAY_GRID_IMPORT_SENSOR) or 0)
            if cons_today > 0:
                self_suff = clamp((1 - (grid_import_today / cons_today)) * 100, 0, 100)
            else:
                self_suff = 0.0
        finally:
            conn.close()

    fc_today, fc_tomorrow = parse_solcast_hourly(local_tz)

    completed_hours = range(0, now_local.hour)
    hourly_diff = empty_hour_map(0.0)
    hourly_accuracy = empty_hour_map(0.0)

    for h in range(24):
        key = f"{h:02d}"
        actual = float(today_prod.get(key, 0.0) or 0.0)
        forecast = float(fc_today.get(key, 0.0) or 0.0)
        hourly_diff[key] = actual - forecast

        if h in completed_hours and forecast > 0:
            err = abs(actual - forecast) / forecast * 100
            hourly_accuracy[key] = clamp(100 - err, 0, 100)
        else:
            hourly_accuracy[key] = 0.0

    expected_completed = sum(float(fc_today[f"{h:02d}"]) for h in completed_hours)
    actual_completed = sum(float(today_prod[f"{h:02d}"]) for h in completed_hours)
    if expected_completed > 0:
        err_today = abs(actual_completed - expected_completed) / expected_completed * 100
        accuracy_today = clamp(100 - err_today, 0, 100)
    else:
        accuracy_today = 0.0

    today_prod_total = map_sum(today_prod)
    today_load_total = map_sum(today_load)
    fc_today_total = map_sum(fc_today)
    fc_tomorrow_total = map_sum(fc_tomorrow)

    peak_pv_hour = max(today_pv_max, key=lambda k: today_pv_max[k])
    peak_load_hour = max(today_load_max, key=lambda k: today_load_max[k])

    result = {
        "today_self_sufficiency_pct": round(self_suff, 1),
        "today_actual_production_kwh": round(today_prod_total, 2),
        "today_actual_consumption_kwh": round(today_load_total, 2),
        "forecast_today_total_kwh": round(fc_today_total, 2),
        "forecast_tomorrow_total_kwh": round(fc_tomorrow_total, 2),
        "forecast_vs_actual_today_kwh": round(today_prod_total - fc_today_total, 2),
        "forecast_accuracy_today_pct": round(accuracy_today, 1),
        "sample_hours_14d": sample_hours_14d,
        "today_peak_pv_hour": peak_pv_hour,
        "today_peak_pv_w": int(round(today_pv_max.get(peak_pv_hour, 0))),
        "today_peak_load_hour": peak_load_hour,
        "today_peak_load_w": int(round(today_load_max.get(peak_load_hour, 0))),
        "today_production_kwh": round_map(today_prod, 3),
        "today_consumption_kwh": round_map(today_load, 3),
        "today_pv_max_w": int_map(today_pv_max),
        "today_load_max_w": int_map(today_load_max),
        "profile_production_kwh_14d": round_map(profile_prod, 3),
        "profile_consumption_kwh_14d": round_map(profile_load, 3),
        "profile_pv_max_w_14d": int_map(profile_pv_max),
        "profile_load_max_w_14d": int_map(profile_load_max),
        "forecast_today_kwh": round_map(fc_today, 3),
        "forecast_tomorrow_kwh": round_map(fc_tomorrow, 3),
        "forecast_hourly_diff_today_kwh": round_map(hourly_diff, 3),
        "forecast_hourly_accuracy_today_pct": round_map(hourly_accuracy, 1),
        "generated_at": now_local.isoformat(),
    }

    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(
            json.dumps(
                {
                    "today_self_sufficiency_pct": 0,
                    "today_actual_production_kwh": 0,
                    "today_actual_consumption_kwh": 0,
                    "forecast_today_total_kwh": 0,
                    "forecast_tomorrow_total_kwh": 0,
                    "forecast_vs_actual_today_kwh": 0,
                    "forecast_accuracy_today_pct": 0,
                    "sample_hours_14d": 0,
                    "today_production_kwh": empty_hour_map(0.0),
                    "today_consumption_kwh": empty_hour_map(0.0),
                    "today_pv_max_w": empty_hour_map(0),
                    "today_load_max_w": empty_hour_map(0),
                    "profile_production_kwh_14d": empty_hour_map(0.0),
                    "profile_consumption_kwh_14d": empty_hour_map(0.0),
                    "profile_pv_max_w_14d": empty_hour_map(0),
                    "profile_load_max_w_14d": empty_hour_map(0),
                    "forecast_today_kwh": empty_hour_map(0.0),
                    "forecast_tomorrow_kwh": empty_hour_map(0.0),
                    "forecast_hourly_diff_today_kwh": empty_hour_map(0.0),
                    "forecast_hourly_accuracy_today_pct": empty_hour_map(0.0),
                    "error": str(exc),
                },
                ensure_ascii=False,
            )
        )
