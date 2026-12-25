# analyze.py
# Summary: km_since_service (gap 0.98 std devs), avg_daily_km (0.61) and load_factor (0.52) separate
# the cars that broke down from the rest; odometer_km and age_years do not (gaps of 0.01 and 0.00).
# Cars that broke down are ~4,400 km further past their last service and drive ~28 km/day more, so
# wear since service and how hard a car is used predict breakdowns, not how old or how far it is.
#
# Method: for each column, gap = (mean of broke-down cars - mean of the others) / std of the column,
# plus a Welch t-statistic. Columns with |gap| >= GAP_MIN get a risk weight equal to their gap.
# A car's score is the weighted average of its percentile ranks in those columns, scaled to 0-100.

import pandas as pd

HISTORY_FILE = "fleet_history.csv"
FEATURES = ["odometer_km", "km_since_service", "avg_daily_km", "load_factor", "age_years"]
GAP_MIN = 0.3                           # smaller gaps are treated as noise, not signal


def column_gaps(df: pd.DataFrame) -> pd.DataFrame:
    """Compare cars that broke down with those that did not, column by column."""
    broke, ok = df[df["broke_down"] == 1], df[df["broke_down"] == 0]
    rows = []
    for col in FEATURES:
        se = (broke[col].var() / len(broke) + ok[col].var() / len(ok)) ** 0.5
        rows.append({
            "column": col,
            "mean_broke": broke[col].mean(),
            "mean_ok": ok[col].mean(),
            "gap_in_std": (broke[col].mean() - ok[col].mean()) / df[col].std(),
            "welch_t": (broke[col].mean() - ok[col].mean()) / se,
        })
    return pd.DataFrame(rows).set_index("column")


def risk_scores(df: pd.DataFrame, gaps: pd.DataFrame) -> pd.Series:
    """Risk 0-100 per car: weighted percentile rank over the columns with a real gap."""
    weights = gaps.loc[gaps["gap_in_std"].abs() >= GAP_MIN, "gap_in_std"]
    ranks = df[weights.index].rank(pct=True)
    # A negative gap would mean "lower value = riskier", so flip those ranks.
    ranks = ranks.where(weights > 0, 1 - ranks, axis=1)
    return (ranks * weights.abs()).sum(axis=1) / weights.abs().sum() * 100


def main() -> None:
    df = pd.read_csv(HISTORY_FILE)
    print(f"{len(df)} cars, {df['broke_down'].sum()} broke down\n")

    gaps = column_gaps(df)
    print("Broke-down vs. fine, per column (gap in standard deviations of the column):")
    print(gaps.round(2).to_string(), "\n")

    # Data quality: km_since_service cannot exceed the odometer reading.
    bad = df[df["km_since_service"] > df["odometer_km"]]["car_id"].tolist()
    if bad:
        print(f"Note: km_since_service > odometer_km for {', '.join(bad)} (bad data, kept as is).\n")

    df["risk"] = risk_scores(df, gaps).round(1)
    ranked = df.sort_values("risk", ascending=False)
    top = ranked.head(30)
    print(f"Top 30 by risk: {top['broke_down'].sum()} of 30 broke down; "
          f"the other {len(df) - 30} cars: {ranked.tail(len(df) - 30)['broke_down'].sum()} of {len(df) - 30}.\n")

    print("Cars ranked by breakdown risk, highest first:")
    print(ranked[["car_id", "risk", "km_since_service", "avg_daily_km", "load_factor", "broke_down"]]
          .to_string(index=False))


if __name__ == "__main__":
    main()
