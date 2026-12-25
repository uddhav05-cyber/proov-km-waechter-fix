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
6. **Tests itself on unseen cars** (hold-out test): the score is built on a training part of the cars and checked on cars it has never seen, repeated over 100 random splits, and compared with the 80% rule at the same workshop budget.
7. **What-if slider**: drag the warning limit and see how many cars would be flagged and how many breakdowns that would catch, as a simulation only. The real rule is not changed.
8. **Upload your own fleet**: drop in a CSV to rank it and list every row with a missing, impossible or duplicated value, with its line number.

## What it is worth to them

The value is **earlier, better-ordered workshop decisions**, and it depends on numbers only the customer has:

> value per period = (breakdowns avoided x (cost of an unplanned breakdown - cost of a planned service)) - (extra workshop visits x cost of a visit)

- **Where the value comes from:** an unplanned breakdown usually costs more than a planned service, in towing, downtime and a replaced rental or leased car. Moving a risky car into the workshop first turns some of those into planned work.
- **Seeing the trade-off:** the what-if slider shows what a stricter or looser warning limit would flag, and how many of those extra workshop visits would have been cars that never broke down, so the limit can be argued with numbers.
- **Better data:** catching impossible readings early stops bad numbers from steering decisions.
- **Easy to audit:** every number comes from the existing, tested rule, and the page explains why a car ranks high.

I have deliberately not put a currency figure on this. The costs above are the customer's own, and inventing them for a demo would be misleading.

## What it is not (yet)

- **A ranking aid, not a prediction.** On cars it has not seen, the score ranks cars that broke down above cars that did not in all 100 random splits (middle result: 0.82 on a scale where 0.5 is a coin flip). That is better than chance, but it is only a little better than ranking by km since service alone (0.77), and **at the same workshop budget it did not clearly beat the existing 80% rule** (middle result: 5 breakdowns found against 6 for the rule). So the honest claim is that the 80% rule is already a decent ranker and the extra columns add little on this data. It must not be sold as a forecast or as a replacement for the rule.
- **A small sample.** 120 cars and 26 breakdowns can show a clear gap, but not a firm one.
- **A prototype.** It runs locally on one computer, reads fixed files, has no login, and does not change the service rule: the 15000 km interval and the 80% limit stay exactly as they are.

## Next upgrade

The hold-out test, the what-if slider and the upload are built. What would make the score worth selling is more and better data: a larger history with real costs per breakdown and per service, so the same hold-out test can show whether a risk score really beats the rule at the customer's own budget. Until it does, the strongest parts of the product are the data checks, the what-if view and the honest evaluation, not the score itself.
