from fastapi import FastAPI, HTTPException

from app.allocator import allocate_flights
from app.data_loader import load_flights, load_stands
from app.metrics import calculate_metrics

app = FastAPI(title="Airport Stand Allocation API", version="1.0.0")

# Load and calculate once at startup/import; this assignment intentionally uses in-memory data.
stands = load_stands()
valid_flights, data_issues = load_flights()
allocations, schedules = allocate_flights(valid_flights, stands)


def serialize_flight(flight):
    return {key: value.isoformat().replace("+00:00", "Z") if hasattr(value, "isoformat") else value
            for key, value in flight.items()}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/allocations")
def get_allocations():
    return [serialize_flight(flight) for flight in allocations]


@app.get("/stands/{stand_id}")
def get_stand_schedule(stand_id: str):
    if stand_id not in schedules:
        raise HTTPException(status_code=404, detail=f"Unknown stand_id: {stand_id}")
    return {"stand_id": stand_id,
            "flights": [serialize_flight(flight) for flight in schedules[stand_id]]}


@app.get("/metrics")
def get_metrics():
    return calculate_metrics(allocations, stands)


@app.get("/data-issues")
def get_data_issues():
    return data_issues
