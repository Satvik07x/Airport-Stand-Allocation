from datetime import timedelta

from app.config import PLANNING_END, PLANNING_START


def calculate_metrics(allocations, stands):
    total = len(allocations)
    assigned = [f for f in allocations if f["stand_id"] is not None]
    plb = [f for f in assigned if f["stand_type"] == "PLB"]
    unassigned = total - len(assigned)
    assignment_rate = (len(assigned) / total * 100) if total else 0.0
    plb_rate = (len(plb) / len(assigned) * 100) if assigned else 0.0

    window_seconds = (PLANNING_END - PLANNING_START).total_seconds()
    total_capacity_seconds = len(stands) * window_seconds
    occupied_seconds = 0.0
    for flight in assigned:
        start = max(flight["arrival_time"], PLANNING_START)
        end = min(flight["departure_time"], PLANNING_END)
        occupied_seconds += max(0.0, (end - start).total_seconds())
    utilization = (occupied_seconds / total_capacity_seconds * 100) if total_capacity_seconds else 0.0

    ground_minutes = [(f["departure_time"] - f["arrival_time"]).total_seconds() / 60
                      for f in allocations]
    average_ground = sum(ground_minutes) / len(ground_minutes) if ground_minutes else 0.0

    return {
        "planning_window_utc": {"start": PLANNING_START.isoformat(), "end": PLANNING_END.isoformat()},
        "valid_flights": total,
        "assigned_flights": len(assigned),
        "unassigned_flights": unassigned,
        "assignment_rate_percent": round(assignment_rate, 2),
        "plb_assignments": len(plb),
        "plb_share_of_assigned_percent": round(plb_rate, 2),
        "stand_utilization_percent": round(utilization, 2),
        "average_ground_time_minutes": round(average_ground, 2),
    }
