# What I checked, and what the agent got wrong

## What the agent got wrong
- **Unapproved helper deletions:** The agent deleted unused helpers (`format_percent`, `mean`, `is_due`, `parse_service_date`, `chunk_list`) and `get_setting` on its own instead of reporting them and waiting for approval first. I caught that during review so anything needed can be restored with `git checkout -- <file>`.
- **Wrong unit conversion in helper code:** `fleet_utils.py` had `1.609` instead of `0.621371` for km-to-miles conversion, which would overstate mileage if left unfixed.
- **Silent bugs in core logic:** Integer floor division (`//`) made a car at `14,900` km out of `15,000` km look like `0%` wear, and missing `last_service_km` entries were either treated as `0` or risked crashing reporting instead of being handled safely.

## What I checked before I accepted its work
- **Wear calculation & missing readings:** Verified float division (`/`) gives ~`99.3%` for `14,900 / 15,000` and that missing `last_service_km` values are handled without fabricating `0` wear or crashing reports.
- **Rules & thresholds:** Confirmed the `15,000` km service interval and `80%` warning threshold were left untouched in both code and `settings.cfg`.
- **Tests & verification script:** Ran `pytest` and `python verify.py` to confirm the unit tests (including edge cases like `14,900` km and missing readings) and acceptance checks pass.

## What the data actually said
- **Predictors with a real gap:** Across the 120 cars in `fleet_history.csv`, cars that broke down had higher `km_since_service` (`11,678` vs. `7,261` km), higher `avg_daily_km` (`160` vs. `131` km/day), and higher `load_factor` (`0.60` vs. `0.51`).
- **Obvious-looking factors that did not separate breakdowns:** Total `odometer_km` (`53,448` vs. `53,302` km) and `age_years` (`5.88` vs. `5.89`) were nearly identical between cars that broke down and those that did not.
