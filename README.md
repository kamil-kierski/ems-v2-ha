# EMS v2 for Home Assistant (PL)

Inteligentne nocne ładowanie baterii dla taryfy G12W, oparte o:
- profil godzinowy zużycia,
- prognozę PV godzinową,
- korektę prognozy z historycznej accuracy,
- planowanie tak, aby SOC o 06:00 wystarczył do 22:00.

## Struktura
- `packages/ems_v2_intelligent.yaml` – główna logika EMS.
- `scripts/get_solcast_hourly.py` – parser godzinowej prognozy Solcast.
- `scripts/get_load_profile.py` – profil zużycia z `statistics` HA.
- `scripts/ems_hourly_stats.py` – statystyki godzinowe i porównanie forecast vs actual.
- `scripts/get_forecast_accuracy_profile.py` – rolling profil accuracy i współczynnik korekty.
- `scripts/save_daily_accuracy.py` – zapis dziennej accuracy.
- `lovelace/ems_v2_dashboard.yaml` – dashboard EMS.

## Wymagania
- Home Assistant (YAML mode lub pakiety przez `packages`),
- baza SQLite `home-assistant_v2.db`,
- encje Huawei/Solcast zgodne z użytymi ID w plikach.

## Instalacja
1. Skopiuj pliki do `/config`:
   - `packages/ems_v2_intelligent.yaml` -> `/config/packages/`
   - `scripts/*.py` -> `/config/scripts/`
   - `lovelace/ems_v2_dashboard.yaml` -> `/config/lovelace/`
2. Dodaj/zweryfikuj w `configuration.yaml`:
   - `homeassistant: packages: !include_dir_named packages`
3. Zrestartuj Home Assistant.

## Uwaga
ID encji i `device_id` inwertera są środowiskowe. Przed wdrożeniem podmień je pod swoją instalację.
