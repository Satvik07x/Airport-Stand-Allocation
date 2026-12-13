"""Create deterministic sample CSV files, including deliberately bad flight rows."""
import csv
import random
from datetime import timedelta
from pathlib import Path

from app.config import PLANNING_START

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

STANDS = [
    ["C01", "PLB", "L"], ["C02", "PLB", "M"], ["C03", "PLB", "S"],
    ["C04", "PLB", "M"], ["R01", "REMOTE", "L"], ["R02", "REMOTE", "M"],
    ["R03", "REMOTE", "S"], ["R04", "REMOTE", "L"],
]


def _iso(value):
    return value.isoformat().replace("+00:00", "Z")


def generate_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with (DATA_DIR / "stands.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["stand_id", "stand_type", "max_size"])
        writer.writerows(STANDS)

    rng = random.Random(42)
    flights = []
    for number in range(1, 31):
        arrival = PLANNING_START + timedelta(minutes=rng.randint(0, 350))
        departure = arrival + timedelta(minutes=rng.randint(40, 150))
        flights.append([
            f"FL{number:03}", rng.choice(["S", "M", "L"]),
            _iso(arrival), _iso(departure),
        ])

    # Seven deliberate data-quality cases: reversed times, unknown size,
    # missing time, duplicate ID, malformed timestamp, missing size, early arrival.
    flights.extend([
        ["BAD001", "M", "2027-01-15T09:00:00Z", "2027-01-15T08:00:00Z"],
        ["BAD002", "XL", "2027-01-15T08:00:00Z", "2027-01-15T09:00:00Z"],
        ["BAD003", "S", "2027-01-15T08:00:00Z", ""],
        ["FL001", "M", "2027-01-15T09:00:00Z", "2027-01-15T10:00:00Z"],
        ["BAD004", "L", "NOT_A_DATE", "2027-01-15T10:00:00Z"],
        ["BAD005", "", "2027-01-15T09:00:00Z", "2027-01-15T10:00:00Z"],
        ["BAD006", "S", "2027-01-15T05:00:00Z", "2027-01-15T06:00:00Z"],
    ])
    with (DATA_DIR / "flights.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["flight_id", "aircraft_size", "arrival_time", "departure_time"])
        writer.writerows(flights)
    return len(flights)


if __name__ == "__main__":
    count = generate_data()
    print(f"Generated stands.csv and flights.csv ({count} flight rows).")
