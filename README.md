# EMS v2 for Home Assistant

Intelligent overnight battery charging for dynamic day demand, built for Home Assistant + Huawei Solar.

## What It Solves
This EMS plans grid charging at night so battery SOC at **06:00** is high enough to cover demand until **22:00**, while:
- using hourly load profiling,
- using hourly PV forecast,
- correcting forecast with historical forecast accuracy,
- respecting tariff windows and weekend rules.

## Key Features
- **Night charging scheduler (22:00-06:00)** with target-end planning.
- **06:00 -> 22:00 horizon model** (not only morning window).
- **Forecast correction factor** from rolling accuracy history.
- **Manual forecast bias slider** for risk tuning.
- **Hourly stats and profiling** for production, consumption, and peaks.
- **Home Assistant dashboard** ready to import.

## Repository Layout
- `packages/ems_v2_intelligent.yaml` - main EMS logic (sensors, binary sensors, automations).
- `scripts/get_solcast_hourly.py` - Solcast hourly parser.
- `scripts/get_load_profile.py` - 14-day hourly consumption profile from HA statistics.
- `scripts/ems_hourly_stats.py` - hourly production/consumption and forecast-vs-actual analytics.
- `scripts/get_forecast_accuracy_profile.py` - rolling forecast-accuracy model.
- `scripts/save_daily_accuracy.py` - daily accuracy persistence.
- `lovelace/ems_v2_dashboard.yaml` - EMS dashboard.

## How Planning Works
1. Build hourly load profile from HA history.
2. Read tomorrow PV hourly forecast.
3. Apply:
   - forecast margin (`input_number.ems_v2_pv_margin`),
   - historical correction (`sensor.ems_v2_forecast_factor`),
   - manual bias (`input_number.ems_v2_forecast_factor_bias`).
4. Simulate battery balance from **06:00 to 22:00**.
5. Compute required SOC at 06:00 and schedule charging start so charging ends before expensive tariff.

## Installation
1. Copy files into Home Assistant `/config`:
   - `packages/ems_v2_intelligent.yaml` -> `/config/packages/`
   - `scripts/*.py` -> `/config/scripts/`
   - `lovelace/ems_v2_dashboard.yaml` -> `/config/lovelace/`
2. Ensure in `configuration.yaml`:
   - `homeassistant: packages: !include_dir_named packages`
3. Restart Home Assistant.

## Tuning
Main knobs:
- `input_number.ems_v2_pv_margin` - baseline conservative/aggressive PV margin.
- `input_number.ems_v2_forecast_factor_bias` - manual offset to forecast correction factor.
- `input_number.ems_v2_safety_buffer_kwh` - minimum risk reserve.
- `input_number.ems_v2_max_charge_power_kw` - charging power used in start-time planning.

## Branches
- `PL` - Polish UI texts and docs.
- `EN` - English UI texts and docs.

## Important Notes
- Entity IDs and inverter `device_id` are installation-specific.
- Adjust all IDs before production use.
- This project is automation logic, not financial advice.
