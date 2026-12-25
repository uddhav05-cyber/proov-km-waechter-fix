# ServiceRadar: pitch

*A prototype built on KM-Wächter. Vossberg Mobility is a fictional company and the data is teaching data.*

## Who it is for

- **Fleet managers and workshop planners** at companies that run many vehicles (leasing, car rental, delivery, sports-car fleets like the fictional 6,000-car one here) and have to decide every morning which cars to pull in first.
- **Their bosses**, who have to justify a service rule ("flag a car at 80% of its 15,000 km interval") with something better than "we have always done it".

## The problem

The 80% rule only looks at one thing: km since the last service. In the 120-car history file it flagged 32 cars and had flagged 17 of the 26 cars that later broke down. The other 9 breakdowns were cars it had **not** flagged. And the data has impossible rows (4 cars report more km since service than their odometer) that nobody notices in a plain report.

## What ServiceRadar does

One page, built on the real service code (`km_wachter.py`, `fleet_report.py`, `analyze.py`):

1. **Applies the real service rule** to every car and shows the wear since the last service.
2. **Ranks cars by a risk score (0-100)**, built only from the columns that actually separate cars that broke down from those that did not: km since service, average daily km and load factor. Total mileage and age show no gap in this data, and the page says so.
3. **Shows what the rule missed**: one click lists the 9 breakdowns the 80% rule did not flag.
4. **Flags suspicious data** (km since service larger than the odometer) instead of hiding it.
5. **Handles missing readings safely**: a car with no last-service reading is shown as "no reading", not flagged and not counted in the average.

## What it is worth to them

The value is **earlier, better-ordered workshop decisions**, and it depends on numbers only the customer has:

> value per period = (breakdowns avoided x (cost of an unplanned breakdown - cost of a planned service)) - (extra workshop visits x cost of a visit)

- **Where the value comes from:** an unplanned breakdown usually costs more than a planned service, in towing, downtime and a replaced rental or leased car. Moving a risky car into the workshop first turns some of those into planned work.
- **Fewer wasted visits:** ranking helps the planner choose which of the flagged cars to take first when workshop slots are limited.
- **Better data:** catching impossible readings early stops bad numbers from steering decisions.
- **Easy to audit:** every number comes from the existing, tested rule, and the page explains why a car ranks high.

I have deliberately not put a currency figure on this. The costs above are the customer's own, and inventing them for a demo would be misleading.

## What it is not (yet)

- **A ranking aid, not a prediction.** The score is built and checked on the same 120 cars. In that data, 16 of its top 30 cars broke down, and 3 of the 9 breakdowns the rule missed are in its top 30. That is encouraging, but it has **not** been tested on cars it has not seen, so it must not be sold as a forecast.
- **A small sample.** 120 cars and 26 breakdowns can show a clear gap, but not a firm one.
- **A prototype.** It runs locally on one computer, reads fixed files, has no login, and does not change the service rule: the 15000 km interval and the 80% limit stay exactly as they are.

## Next upgrade

Test the score on cars it has not seen (a hold-out check), let the user upload their own fleet file, and add a "what if" slider so the customer can see the cost of changing the limit before they change it.
