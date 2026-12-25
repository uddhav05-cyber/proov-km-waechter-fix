# test_fleet_report.py
from fleet_report import fleet_summary

SAMPLE = [
    {"id": "VOS-4471", "odometer": 14900, "last_service_km": 0},
    {"id": "VOS-2210", "odometer": 48400, "last_service_km": 45000},
]


def test_summary_counts_due_cars():
    # Only VOS-4471 is nearly worn, so exactly one car is due.
    assert fleet_summary(SAMPLE)["due"] == 1


def test_summary_survives_a_car_with_no_reading():
    # VOS-7788 (see fleet_sample.json) has no "last_service_km": the report must not crash,
    # the car is not flagged, and it is left out of the average wear.
    fleet = SAMPLE + [{"id": "VOS-7788", "odometer": 92000}]
    s = fleet_summary(fleet)
    assert s["count"] == 3
    assert s["due"] == 1
    assert abs(s["average_wear"] - fleet_summary(SAMPLE)["average_wear"]) < 1e-9


def test_average_wear_is_not_floored():
    fleet = [
        {"id": "A", "odometer": 14900, "last_service_km": 0},
        {"id": "B", "odometer": 3000, "last_service_km": 0},
    ]
    assert abs(fleet_summary(fleet)["average_wear"] - 59.67) < 0.01
