# EMS v2 for Home Assistant (EN)

Intelligent overnight battery charging for G12W tariff, based on:
- hourly consumption profile,
- hourly PV forecast,
- forecast correction from historical accuracy,
- planning so SOC at 06:00 is enough until 22:00.

## Structure
- `packages/ems_v2_intelligent.yaml` - main EMS logic.
- `scripts/get_solcast_hourly.py` - Solcast hourly forecast parser.
- `scripts/get_load_profile.py` - consumption profile from HA `statistics`.
- `scripts/ems_hourly_stats.py` - hourly stats and forecast-vs-actual comparison.
- `scripts/get_forecast_accuracy_profile.py` - rolling accuracy profile and correction factor.
- `scripts/save_daily_accuracy.py` - daily accuracy persistence.
- `lovelace/ems_v2_dashboard.yaml` - EMS dashboard.

## Requirements
- Home Assistant (YAML mode or packages via `packages`),
- SQLite database `home-assistant_v2.db`,
- Huawei/Solcast entities matching IDs used in these files.

## Installation
1. Copy files into `/config`:
   - `packages/ems_v2_intelligent.yaml` -> `/config/packages/`
   - `scripts/*.py` -> `/config/scripts/`
   - `lovelace/ems_v2_dashboard.yaml` -> `/config/lovelace/`
2. Add/verify in `configuration.yaml`:
   - `homeassistant: packages: !include_dir_named packages`
3. Restart Home Assistant.

## Note
Entity IDs and inverter `device_id` are environment-specific. Adjust them before deployment.
