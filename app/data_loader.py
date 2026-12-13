"""CSV loading and explicit validation of stands and flight visits."""
import csv
from datetime import datetime, timezone
from pathlib import Path

from app.config import AIRCRAFT_SIZES, PLANNING_END, PLANNING_START, STAND_TYPES

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"


def parse_utc(value):
    parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def load_stands(path=None):
    path = Path(path) if path else DATA_DIR / "stands.csv"
    stands, seen = [], set()
    with path.open(newline="", encoding="utf-8") as handle:
        for row_number, row in enumerate(csv.DictReader(handle), start=2):
            stand_id = (row.get("stand_id") or "").strip()
            stand_type = (row.get("stand_type") or "").strip().upper()
            max_size = (row.get("max_size") or "").strip().upper()
            if not stand_id or not stand_type or not max_size:
                raise ValueError(f"stands.csv row {row_number}: missing required field")
            if stand_id in seen:
                raise ValueError(f"stands.csv row {row_number}: duplicate stand_id {stand_id}")
            if stand_type not in STAND_TYPES:
                raise ValueError(f"stands.csv row {row_number}: invalid stand_type {stand_type}")
            if max_size not in AIRCRAFT_SIZES:
                raise ValueError(f"stands.csv row {row_number}: invalid max_size {max_size}")
            seen.add(stand_id)
            stands.append({"stand_id": stand_id, "stand_type": stand_type, "max_size": max_size})
    return stands


def load_flights(path=None):
    """Return (valid_flights, issues); CSV row numbers include the header as row 1."""
    path = Path(path) if path else DATA_DIR / "flights.csv"
    valid, issues, seen_ids = [], [], set()
    with path.open(newline="", encoding="utf-8") as handle:
        for row_number, row in enumerate(csv.DictReader(handle), start=2):
            flight_id = (row.get("flight_id") or "").strip()
            size = (row.get("aircraft_size") or "").strip().upper()
            arrival_raw = (row.get("arrival_time") or "").strip()
            departure_raw = (row.get("departure_time") or "").strip()

            def reject(reason):
                issues.append({"row_number": row_number, "flight_id": flight_id or None,
                               "reason": reason, "action": "dropped"})

            if not flight_id:
                reject("missing flight_id")
                continue
            if flight_id in seen_ids:
                reject("duplicate flight_id; first occurrence is retained")
                continue
            seen_ids.add(flight_id)
            if not size:
                reject("missing aircraft_size")
                continue
            if size not in AIRCRAFT_SIZES:
                reject(f"unsupported aircraft_size: {size}")
                continue
            if not arrival_raw or not departure_raw:
                reject("missing arrival_time or departure_time")
                continue
            try:
                arrival = parse_utc(arrival_raw)
                departure = parse_utc(departure_raw)
            except (ValueError, TypeError):
                reject("invalid timestamp or timestamp without timezone")
                continue
            if departure <= arrival:
                reject("departure_time must be after arrival_time")
                continue
            if not (PLANNING_START <= arrival < PLANNING_END):
                reject("arrival is outside the planning window [06:00, 12:00) UTC")
                continue
            valid.append({"flight_id": flight_id, "aircraft_size": size,
                          "arrival_time": arrival, "departure_time": departure})
    return valid, issues
