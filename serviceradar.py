# serviceradar.py
# ServiceRadar: a one-page fleet dashboard built on the real KM-Waechter code.
# Everything it shows is computed by km_wachter.py, fleet_report.py and analyze.py.
#
#   python serviceradar.py --json     print the data the page shows
#   python serviceradar.py            serve the page on http://127.0.0.1:8000

import functools
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

import pandas as pd

import analyze
import proveit
from fleet_report import car_wear, fleet_summary
from km_wachter import SERVICE_INTERVAL_KM, WARN_AT_PERCENT, needs_service, wear_percent

MAX_UPLOAD_BYTES = 2_000_000
SAMPLE_FILE = "fleet_sample.json"
PAGE_FILE = "serviceradar.html"
HOST, PORT = "127.0.0.1", 8000         # only reachable from this computer


def history_cars() -> tuple[list[dict], pd.DataFrame]:
    """Rank the 120-car history by risk and apply the real service rule to each car."""
    df = pd.read_csv(analyze.HISTORY_FILE)
    gaps = analyze.column_gaps(df)
    df["risk"] = analyze.risk_scores(df, gaps)
    cars = []
    for row in df.sort_values("risk", ascending=False).itertuples():
        # fleet_history.csv has km since service; the rule works on the last-service reading.
        car = {"id": row.car_id, "odometer": row.odometer_km,
               "last_service_km": row.odometer_km - row.km_since_service}
        cars.append({
            "id": row.car_id,
            "odometer_km": int(row.odometer_km),
            "km_since_service": int(row.km_since_service),
            "avg_daily_km": int(row.avg_daily_km),
            "load_factor": float(row.load_factor),
            "age_years": int(row.age_years),
            "broke_down": bool(row.broke_down),
            "wear_percent": round(wear_percent(row.km_since_service, SERVICE_INTERVAL_KM), 1),
            "flagged": bool(needs_service(car)),
            "risk": round(float(row.risk), 1),
            # An impossible reading: more km since service than the car has ever driven.
            "suspicious": bool(row.km_since_service > row.odometer_km),
        })
    return cars, gaps


def sample_fleet() -> dict:
    """Run the real nightly summary on fleet_sample.json, one row per car."""
    with open(SAMPLE_FILE, encoding="utf-8") as f:
        fleet = json.load(f)
    rows = []
    for car in fleet:
        wear = car_wear(car)
        rows.append({"id": car["id"], "odometer": car["odometer"],
                     "wear_percent": None if wear is None else round(wear, 1),
                     "flagged": needs_service(car)})
    summary = fleet_summary(fleet)
    summary["average_wear"] = round(summary["average_wear"], 1)
    return {"summary": summary, "cars": rows}


@functools.cache
def holdout() -> dict:
    """The hold-out evaluation, computed once (it repeats the split 100 times)."""
    return proveit.holdout_payload(pd.read_csv(analyze.HISTORY_FILE))


@functools.cache
def history_scorer() -> proveit.Scorer:
    """The risk score fitted on all 120 history cars, used to rank uploaded fleets."""
    return proveit.Scorer(pd.read_csv(analyze.HISTORY_FILE))


def build_payload() -> dict:
    """Everything the page needs, as plain JSON-able data."""
    cars, gaps = history_cars()
    flagged = [c for c in cars if c["flagged"]]
    broke = [c for c in cars if c["broke_down"]]
    return {
        "rules": {"service_interval_km": SERVICE_INTERVAL_KM, "warn_at_percent": WARN_AT_PERCENT},
        "history": {
            "cars": cars,
            "count": len(cars),
            "broke_down": len(broke),
            "flagged_by_rule": len(flagged),
            "breakdowns_caught_by_rule": sum(c["broke_down"] for c in flagged),
            "breakdowns_missed_by_rule": sum(not c["flagged"] for c in broke),
            "suspicious": [c["id"] for c in cars if c["suspicious"]],
            "gaps": [{"column": col, "mean_broke": round(r.mean_broke, 2), "mean_ok": round(r.mean_ok, 2),
                      "gap_in_std": round(r.gap_in_std, 2), "used_in_score": bool(abs(r.gap_in_std) >= analyze.GAP_MIN)}
                     for col, r in gaps.iterrows()],
        },
        "holdout": holdout(),
        "sample": sample_fleet(),
    }


class Handler(BaseHTTPRequestHandler):
    """Serves the single page at / and its data at /api/data."""

    def do_GET(self) -> None:
        if self.path == "/api/data":
            self.send_body(json.dumps(build_payload()).encode(), "application/json")
        elif self.path in ("/", "/index.html"):
            with open(PAGE_FILE, "rb") as f:
                self.send_body(f.read(), "text/html; charset=utf-8")
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        if self.path != "/api/rank":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_UPLOAD_BYTES:
            self.send_json({"error": f"The file is too large (limit {MAX_UPLOAD_BYTES // 1_000_000} MB)."}, 413)
            return
        try:
            text = self.rfile.read(length).decode("utf-8-sig")
            self.send_json(proveit.rank_upload(text, history_scorer()))
        except (ValueError, UnicodeDecodeError) as error:
            self.send_json({"error": str(error)}, 400)

    def send_json(self, data: dict, status: int = 200) -> None:
        self.send_body(json.dumps(data).encode(), "application/json", status)

    def send_body(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    if "--json" in sys.argv:
        print(json.dumps(build_payload(), indent=2))
    else:
        print(f"ServiceRadar is running: open http://{HOST}:{PORT} in your browser (Ctrl+C to stop)")
        HTTPServer((HOST, PORT), Handler).serve_forever()
