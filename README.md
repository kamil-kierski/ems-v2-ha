# EMS v2 dla Home Assistant

Inteligentne nocne ładowanie baterii dla Home Assistant + Huawei Solar.

## Co to rozwiązuje
EMS planuje ładowanie z sieci w nocy tak, aby SOC o **06:00** wystarczył do **22:00**, przy jednoczesnym:
- wykorzystaniu godzinowego profilu zużycia,
- wykorzystaniu godzinowej prognozy PV,
- korygowaniu prognozy na bazie historycznej accuracy,
- respektowaniu okien taryfowych i zasad weekendowych.

## Najważniejsze funkcje
- **Harmonogram ładowania nocnego (22:00-06:00)** z planowaniem końca.
- **Model horyzontu 06:00 -> 22:00** (nie tylko poranne godziny).
- **Współczynnik korekty prognozy** liczony z historii forecast vs actual.
- **Suwak biasu prognozy** do ręcznej regulacji ryzyka.
- **Godzinowe statystyki i profilowanie** produkcji, zużycia i pików.
- Gotowy **dashboard Lovelace**.

## Struktura repo
- `packages/ems_v2_intelligent.yaml` - główna logika EMS (sensory, binary sensory, automatyzacje).
- `scripts/get_solcast_hourly.py` - parser godzinowej prognozy Solcast.
- `scripts/get_load_profile.py` - 14-dniowy godzinowy profil zużycia z HA statistics.
- `scripts/ems_hourly_stats.py` - statystyki godzinowe i analityka forecast-vs-actual.
- `scripts/get_forecast_accuracy_profile.py` - rolling profil accuracy prognozy.
- `scripts/save_daily_accuracy.py` - zapis dziennej accuracy.
- `lovelace/ems_v2_dashboard.yaml` - dashboard EMS.

## Jak działa planowanie
1. Buduje godzinowy profil zużycia z historii HA.
2. Pobiera godzinową prognozę PV na jutro.
3. Nakłada:
   - margines prognozy (`input_number.ems_v2_pv_margin`),
   - korektę historyczną (`sensor.ems_v2_forecast_factor`),
   - ręczny bias (`input_number.ems_v2_forecast_factor_bias`).
4. Symuluje bilans baterii od **06:00 do 22:00**.
5. Wylicza wymagany SOC na 06:00 i planuje start ładowania tak, żeby zakończyć przed drogą taryfą.

## Instalacja
1. Skopiuj pliki do `/config` Home Assistant:
   - `packages/ems_v2_intelligent.yaml` -> `/config/packages/`
   - `scripts/*.py` -> `/config/scripts/`
   - `lovelace/ems_v2_dashboard.yaml` -> `/config/lovelace/`
2. Upewnij się, że w `configuration.yaml` masz:
   - `homeassistant: packages: !include_dir_named packages`
3. Zrestartuj Home Assistant.

## Strojenie
Główne parametry:
- `input_number.ems_v2_pv_margin` - bazowy margines ostrożności prognozy PV.
- `input_number.ems_v2_forecast_factor_bias` - ręczny offset współczynnika korekty.
- `input_number.ems_v2_safety_buffer_kwh` - rezerwa bezpieczeństwa.
- `input_number.ems_v2_max_charge_power_kw` - moc ładowania używana do planowania startu.

## Branche
- `PL` - polskie opisy UI i dokumentacja.
- `EN` - angielskie opisy UI i dokumentacja.

## Ważne
- ID encji i `device_id` inwertera są zależne od Twojej instalacji.
- Przed wdrożeniem produkcyjnym podmień wszystkie ID pod swoje środowisko.
- To logika automatyzacji, nie porada finansowa.
