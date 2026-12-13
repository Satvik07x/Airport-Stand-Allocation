"""Deterministic earliest-arrival-first stand assignment."""
from app.config import AIRCRAFT_SIZES, TURNAROUND_BUFFER


def allocate_flights(flights, stands, buffer=TURNAROUND_BUFFER):
    # Work on copies so callers' input data is not mutated.
    schedules = {stand["stand_id"]: [] for stand in stands}
    stand_by_id = {stand["stand_id"]: stand for stand in stands}
    results = []

    ordered = sorted(flights, key=lambda f: (f["arrival_time"], f["flight_id"]))
    for flight in ordered:
        compatible = [s for s in stands
                      if AIRCRAFT_SIZES[flight["aircraft_size"]] <= AIRCRAFT_SIZES[s["max_size"]]]
        # Prefer PLB, then the tightest-fitting stand to preserve larger stands.
        compatible.sort(key=lambda s: (0 if s["stand_type"] == "PLB" else 1,
                                       AIRCRAFT_SIZES[s["max_size"]], s["stand_id"]))
        chosen = None
        for stand in compatible:
            previous_visits = schedules[stand["stand_id"]]
            if not previous_visits or previous_visits[-1]["departure_time"] + buffer <= flight["arrival_time"]:
                chosen = stand
                break

        result = {
            "flight_id": flight["flight_id"],
            "aircraft_size": flight["aircraft_size"],
            "arrival_time": flight["arrival_time"],
            "departure_time": flight["departure_time"],
            "stand_id": chosen["stand_id"] if chosen else None,
            "stand_type": chosen["stand_type"] if chosen else None,
            "status": "assigned" if chosen else "unassigned",
            "reason": None if chosen else "no compatible stand is free with the required turnaround buffer",
        }
        results.append(result)
        if chosen:
            schedules[chosen["stand_id"]].append(result)

    for visits in schedules.values():
        visits.sort(key=lambda f: (f["arrival_time"], f["flight_id"]))
    return results, schedules
