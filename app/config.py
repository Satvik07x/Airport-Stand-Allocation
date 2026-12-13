from datetime import datetime, timedelta, timezone

UTC = timezone.utc
PLANNING_START = datetime(2027, 1, 15, 6, 0, tzinfo=UTC)
PLANNING_END = datetime(2027, 1, 15, 12, 0, tzinfo=UTC)
TURNAROUND_BUFFER = timedelta(minutes=15)
AIRCRAFT_SIZES = {"S": 1, "M": 2, "L": 3}
STAND_TYPES = {"PLB", "REMOTE"}
