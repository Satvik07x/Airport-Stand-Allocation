from datetime import datetime, timedelta, timezone

from app.allocator import allocate_flights

UTC = timezone.utc


def flight(fid, size, start, end):
    return {"flight_id": fid, "aircraft_size": size,
            "arrival_time": datetime.fromisoformat(start).replace(tzinfo=UTC),
            "departure_time": datetime.fromisoformat(end).replace(tzinfo=UTC)}


def test_assignments_respect_size_and_turnaround():
    stands = [{"stand_id": "P1", "stand_type": "PLB", "max_size": "M"}]
    flights = [flight("A", "M", "2027-01-15T06:00:00", "2027-01-15T07:00:00"),
               flight("B", "S", "2027-01-15T07:14:00", "2027-01-15T08:00:00"),
               flight("C", "S", "2027-01-15T07:15:00", "2027-01-15T08:00:00")]
    result, _ = allocate_flights(flights, stands, timedelta(minutes=15))
    by_id = {item["flight_id"]: item for item in result}
    assert by_id["A"]["stand_id"] == "P1"
    assert by_id["B"]["stand_id"] is None
    assert by_id["C"]["stand_id"] == "P1"


def test_prefers_plb_when_both_stands_are_free():
    stands = [{"stand_id": "R1", "stand_type": "REMOTE", "max_size": "L"},
              {"stand_id": "P1", "stand_type": "PLB", "max_size": "L"}]
    result, _ = allocate_flights([flight("A", "S", "2027-01-15T06:00:00", "2027-01-15T07:00:00")], stands)
    assert result[0]["stand_id"] == "P1"


def test_unassigns_when_aircraft_does_not_fit_any_stand():
    stands = [{"stand_id": "S1", "stand_type": "PLB", "max_size": "S"}]
    result, _ = allocate_flights([flight("A", "L", "2027-01-15T06:00:00", "2027-01-15T07:00:00")], stands)
    assert result[0]["status"] == "unassigned"
    assert result[0]["reason"]
