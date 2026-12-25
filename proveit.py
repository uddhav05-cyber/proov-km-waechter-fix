# proveit.py
# "Prove It": checks ServiceRadar's risk score on cars it has not seen.
# Reuses analyze.column_gaps (which columns separate the cars that broke down) and the real
# km_wachter.needs_service rule. Nothing here changes the service rule or settings.cfg.

import io

import numpy as np
import pandas as pd

import analyze
from km_wachter import SERVICE_INTERVAL_KM, needs_service, wear_percent

TEST_SHARE = 1 / 3                      # a third of the cars is held back as unseen test cars
DEMO_SEED = 42                          # the split shown on the page (fixed, not picked for its result)
N_SPLITS = 100                          # random splits used to show how much the result moves
REQUIRED_COLUMNS = ["car_id", "odometer_km", "km_since_service"]
NUMBER_COLUMNS = ["odometer_km", "km_since_service", "avg_daily_km", "load_factor", "age_years"]
MAX_UPLOAD_ROWS = 20000


class Scorer:
    """Risk score 0-100, fitted on a set of cars and then applied to any other cars.

    The columns and their weights come from the fitted cars only (the same gap rule as
    analyze.py). A new car is scored by where its values fall among the fitted cars, so a
    car's score never depends on the other cars it is scored with.
    """

    def __init__(self, fitted: pd.DataFrame):
        gaps = analyze.column_gaps(fitted)
        self.weights = gaps.loc[gaps["gap_in_std"].abs() >= analyze.GAP_MIN, "gap_in_std"]
        self.reference = {col: np.sort(fitted[col].to_numpy(float)) for col in self.weights.index}

    def score(self, cars: pd.DataFrame) -> pd.Series:
        """Weighted percentile score; columns a car has no value for are skipped for that car."""
        total = np.zeros(len(cars))
        weight_sum = np.zeros(len(cars))
        for col, weight in self.weights.items():
            if col not in cars:
                continue
            ref, x = self.reference[col], cars[col].to_numpy(float)
            pct = (np.searchsorted(ref, x, "left") + np.searchsorted(ref, x, "right")) / 2 / len(ref)
            if weight < 0:
                pct = 1 - pct
            known = ~np.isnan(pct)
            total += np.where(known, pct * abs(weight), 0)
            weight_sum += np.where(known, abs(weight), 0)
        with np.errstate(invalid="ignore", divide="ignore"):
            return pd.Series(np.where(weight_sum > 0, total / weight_sum * 100, np.nan), index=cars.index)


def auc(score: pd.Series, broke_down: pd.Series) -> float:
    """Chance that a random car that broke down is ranked above a random one that did not (0.5 = coin flip)."""
    ranks = score.rank()
    n_broke = int(broke_down.sum())
    n_ok = len(broke_down) - n_broke
    return float((ranks[broke_down == 1].sum() - n_broke * (n_broke + 1) / 2) / (n_broke * n_ok))


def split(df: pd.DataFrame, seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split into training and unseen test cars, keeping the share of breakdowns similar in both."""
    test = pd.concat([group.sample(frac=TEST_SHARE, random_state=seed) for _, group in df.groupby("broke_down")])
    return df.drop(test.index), test


def evaluate(df: pd.DataFrame, seed: int) -> dict:
    """Fit on the training cars, rank the unseen test cars, compare with the 80% rule and with wear alone."""
    train, test = split(df, seed)
    scorer = Scorer(train)
    test = test.assign(risk=scorer.score(test))
    # The real service rule, applied the same way as on the main table.
    test["flagged"] = [bool(needs_service({"odometer": r.odometer_km, "last_service_km": r.odometer_km - r.km_since_service}))
                       for r in test.itertuples()]
    ranked = test.sort_values("risk", ascending=False)
    # Same workshop budget as the rule: look at as many top-risk cars as the rule flagged.
    top_n = max(int(test["flagged"].sum()), 1)
    top, rest = ranked.head(top_n), ranked.iloc[top_n:]
    return {
        "scorer": scorer, "train": train, "ranked": ranked,
        "auc": auc(test["risk"], test["broke_down"]),
        "auc_wear_only": auc(test["km_since_service"], test["broke_down"]),
        "top_n": top_n, "top_caught": int(top["broke_down"].sum()), "rest_caught": int(rest["broke_down"].sum()),
        "rule_flagged": int(test["flagged"].sum()), "rule_caught": int((test["flagged"] & (test["broke_down"] == 1)).sum()),
    }


def holdout_payload(df: pd.DataFrame) -> dict:
    """Everything the page needs for the hold-out section."""
    demo = evaluate(df, DEMO_SEED)
    ranked, train = demo["ranked"], demo["train"]
    repeats = [evaluate(df, seed) for seed in range(N_SPLITS)]
    aucs = np.array([r["auc"] for r in repeats])
    wear = np.array([r["auc_wear_only"] for r in repeats])
    return {
        "seed": DEMO_SEED,
        "train_count": len(train), "train_breakdowns": int(train["broke_down"].sum()),
        "test_count": len(ranked), "test_breakdowns": int(ranked["broke_down"].sum()),
        "columns_used": {col: round(float(w), 2) for col, w in demo["scorer"].weights.items()},
        "auc": round(demo["auc"], 2), "auc_wear_only": round(demo["auc_wear_only"], 2),
        "top_n": demo["top_n"], "top_caught": demo["top_caught"], "rest_caught": demo["rest_caught"],
        "rule_flagged": demo["rule_flagged"], "rule_caught": demo["rule_caught"],
        "test_cars": [{"id": r.car_id, "risk": round(float(r.risk), 1), "km_since_service": int(r.km_since_service),
                       "broke_down": bool(r.broke_down), "flagged": bool(r.flagged)} for r in ranked.itertuples()],
        "repeat": {
            "splits": N_SPLITS,
            "auc_median": round(float(np.median(aucs)), 2),
            "auc_p10": round(float(np.percentile(aucs, 10)), 2), "auc_p90": round(float(np.percentile(aucs, 90)), 2),
            "wear_median": round(float(np.median(wear)), 2),
            "wear_p10": round(float(np.percentile(wear, 10)), 2), "wear_p90": round(float(np.percentile(wear, 90)), 2),
            "beats_wear_share": round(float((aucs > wear).mean()), 2),
            "above_chance_share": round(float((aucs > 0.5).mean()), 2),
            # Same number of cars looked at: the rule's flagged cars vs. the same number of top-risk cars.
            "rule_caught_median": float(np.median([r["rule_caught"] for r in repeats])),
            "risk_caught_median": float(np.median([r["top_caught"] for r in repeats])),
            "risk_at_least_rule_share": round(float(np.mean([r["top_caught"] >= r["rule_caught"] for r in repeats])), 2),
        },
    }


def _number(value: float, digits: int = 1) -> float | None:
    """A float for JSON, or None if it is missing."""
    return None if pd.isna(value) else round(float(value), digits)


def rank_upload(text: str, scorer: Scorer) -> dict:
    """Rank the cars in an uploaded CSV and list every row with a suspicious value.

    Needs car_id, odometer_km and km_since_service. Other columns are optional: the score uses
    whichever of its columns the file has. Suspicious rows are kept, ranked and highlighted,
    never dropped. Raises ValueError with a plain message if the file cannot be used.
    """
    try:
        df = pd.read_csv(io.StringIO(text))
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        raise ValueError(f"This does not look like a CSV file ({error}).") from error
    df.columns = [str(col).strip() for col in df.columns]
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"The file needs the columns {', '.join(REQUIRED_COLUMNS)}. Missing: {', '.join(missing)}.")
    if df.empty:
        raise ValueError("The file has a header but no car rows.")
    if len(df) > MAX_UPLOAD_ROWS:
        raise ValueError(f"The file has {len(df):,} rows; the limit is {MAX_UPLOAD_ROWS:,}.")

    problems: list[list[str]] = [[] for _ in range(len(df))]
    numbers_in_file = [col for col in NUMBER_COLUMNS if col in df.columns]
    for col in numbers_in_file:
        raw, number = df[col], pd.to_numeric(df[col], errors="coerce")
        for i in np.flatnonzero(number.isna().to_numpy()):
            problems[i].append(f"{col} is missing" if pd.isna(raw.iloc[i]) else f"{col} is not a number ({raw.iloc[i]!r})")
        for i in np.flatnonzero((number < 0).to_numpy()):
            problems[i].append(f"{col} is negative")
        df[col] = number

    ids = df["car_id"].fillna("").astype(str).str.strip()
    no_id = ids == ""
    for i in np.flatnonzero(no_id.to_numpy()):
        problems[i].append("car_id is missing")
    for i in np.flatnonzero((ids.duplicated(keep=False) & ~no_id).to_numpy()):
        problems[i].append("car_id appears more than once")
    for i in np.flatnonzero((df["km_since_service"] > df["odometer_km"]).to_numpy()):
        problems[i].append("km_since_service is larger than odometer_km (impossible)")

    df["risk"] = scorer.score(df)
    # Without km_since_service, the strongest factor, a car cannot be ranked honestly.
    df.loc[df["km_since_service"].isna(), "risk"] = np.nan
    rows = []
    for i, row in enumerate(df.itertuples()):
        known = not (pd.isna(row.odometer_km) or pd.isna(row.km_since_service))
        rows.append({
            "id": ids.iloc[i] or f"(row {i + 2})",
            "row": i + 2,                # line number in the file, counting the header as line 1
            "odometer_km": _number(row.odometer_km, 0),
            "km_since_service": _number(row.km_since_service, 0),
            "wear_percent": _number(wear_percent(row.km_since_service, SERVICE_INTERVAL_KM)) if known else None,
            "risk": _number(row.risk),
            "flagged": bool(needs_service({"odometer": row.odometer_km, "last_service_km": row.odometer_km - row.km_since_service}))
            if known else None,
            "problems": problems[i],
            "suspicious": bool(problems[i]),
        })
    rows.sort(key=lambda r: (r["risk"] is None, -(r["risk"] or 0)))
    return {
        "rows": rows,
        "total": len(rows),
        "unrankable": sum(r["risk"] is None for r in rows),
        "flagged": sum(bool(r["flagged"]) for r in rows),
        "suspicious": sum(r["suspicious"] for r in rows),
        "columns_used": [c for c in scorer.weights.index if c in df.columns],
        "columns_not_in_file": [c for c in scorer.weights.index if c not in df.columns],
    }
