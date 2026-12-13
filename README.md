# Airport Stand Allocation

A small Python 3.10+ backend that validates flight-visit CSV data, assigns aircraft to compatible airport stands, reports data-quality decisions, and exposes the result through FastAPI.

## 1. What is included

- `app/data_generator.py`: deterministic sample CSV generation.
- `app/data_loader.py`: CSV parsing, stand checks, flight validation, and row-level issue reporting.
- `app/allocator.py`: earliest-arrival-first assignment with aircraft-size compatibility, PLB preference, and configurable turnaround buffer.
- `app/metrics.py`: planning metrics.
- `app/main.py`: HTTP API. The validated data and allocation are loaded into memory when the API module starts.
- `tests/`: focused tests for data quality, allocation constraints, and metrics.

## 2. Run locally

Python 3.10 or newer is required. From this directory:

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
python -m app.data_generator
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for interactive API documentation. In another terminal, run tests with:

```bash
pytest -q
```

The data generator uses a local `random.Random(42)` instance, so it produces the same sample data each time. It writes `data/stands.csv` and `data/flights.csv`.

## 3. Input data and choices

`stands.csv` has `stand_id`, `stand_type` (`PLB` or `REMOTE`), and `max_size` (`S`, `M`, or `L`). The sample has eight stands: four PLB and four remote, with a mix of sizes. This makes PLB access meaningful without making every flight automatically fit a bridge stand.

`flights.csv` has one row per aircraft visit: `flight_id`, `aircraft_size`, `arrival_time`, and `departure_time`. There are 30 generated valid visits, with arrivals spread across the six-hour 06:00–12:00 UTC window and ground times of 40–150 minutes. Seven deliberately bad rows are appended. Arrivals are sampled across the window to create periods of competition and quieter periods; departures may extend beyond 12:00 because a flight arriving before the end of the planning window can remain parked after it.

## 4. Data quality decisions

Every rejected flight row is returned by `GET /data-issues` with its CSV row number, flight ID when present, reason, and action (`dropped`). The sample includes:

1. Departure before arrival — dropped because the visit interval is impossible.
2. Unknown aircraft size `XL` — dropped because the size hierarchy is undefined.
3. Missing departure time — dropped because a complete occupancy interval is required.
4. Duplicate flight ID — later occurrence dropped; first occurrence is retained.
5. Malformed arrival timestamp — dropped because it cannot be reliably placed on the timeline.
6. Missing aircraft size — dropped because stand compatibility cannot be evaluated.
7. Arrival before 06:00 UTC — dropped because this assignment only plans arrivals in `[06:00, 12:00)` UTC.

Stand-file errors (missing fields, duplicate IDs, unsupported stand type or size) fail startup with a clear exception rather than silently ignoring bad infrastructure data.

## 5. Allocation method

The allocator sorts valid visits by arrival time (flight ID breaks ties deterministically). For each visit it finds stands whose maximum size is at least the aircraft size. It checks the last visit assigned to each candidate: the stand is available only when `previous departure + turnaround buffer <= current arrival`. Among available candidates it prefers PLB, then the smallest stand that fits, then stand ID. If none is available, the flight is explicitly marked unassigned with a reason.

The 15-minute turnaround is configured once as `TURNAROUND_BUFFER` in `app/config.py` and can also be overridden when calling the allocator. Aircraft size ordering and the planning window are in the same config file.

This is a transparent heuristic, not a globally optimal solver. A known weakness is that an early small aircraft may take a scarce PLB that a later large aircraft can use, leaving the large aircraft remote or unassigned. A more advanced approach could reserve scarce capacity, compare alternative assignments over the whole horizon, or formulate the problem as an optimization model. The task does not require a provably optimal result.

## 6. API and metrics

- `GET /allocations`: every valid flight, its assigned stand or `null`, status, and unassigned reason.
- `GET /stands/{stand_id}`: flights assigned to that stand in arrival order; unknown IDs return HTTP 404.
- `GET /metrics`: aggregate metrics for valid flights whose arrivals are in the configured planning window.
- `GET /data-issues`: rejected input rows and their reasons/actions.
- `GET /health`: simple process health check.

Metrics:

- **Assignment rate** = assigned valid visits / all valid visits. Covers all accepted flights arriving 06:00–12:00 UTC. Planners use it to see how much demand the stand plan accommodates.
- **PLB share** = assigned visits on PLB stands / all assigned visits. Same flight set and arrival window. It indicates how often the preferred passenger bridge service is provided.
- **Unassigned flights** = accepted visits without a stand. Same flight set and arrival window. It highlights demand that needs intervention.
- **Stand utilization** = total assigned aircraft occupancy clipped to 06:00–12:00 / (number of stands × six hours). Visits that continue past 12:00 contribute only until 12:00. It helps planners understand how much stand capacity is consumed during the planning horizon.
- **Average ground time** = mean departure-minus-arrival duration across all accepted visits arriving in the planning window, including unassigned visits. It helps characterize the demand profile independently of allocation success.

## 7. Assumptions and consequences

- All timestamps must include a timezone; they are normalized to UTC. Naive timestamps are rejected because interpreting them in a local timezone could shift stand conflicts.
- A flight is in scope when its arrival is in `[06:00, 12:00)` UTC. A departure after 12:00 is allowed and its occupancy is clipped for the utilization metric. If the real planning scope instead requires both arrival and departure inside the window, the input policy and metrics should change.
- Flight IDs uniquely identify visits; later duplicates are treated as accidental duplicate records. If IDs can legitimately repeat across dates, a composite visit key is needed.
- The stated size order is S < M < L, and there are no other compatibility restrictions (airline, terminal, towing, closures, etc.). Real airport rules could make a size-compatible stand unavailable.
- Turnaround time is a fixed minimum gap after departure, not a setup duration that varies by stand or aircraft.
- All stands are available for the full planning window. Stand maintenance/closures are outside scope.
- Data is loaded at process startup and kept in memory. Editing CSVs requires restarting the API; there is no persistence or live replanning.

## 8. Tests and why these matter

`pytest -q` checks that the sample's bad rows are reported, aircraft-size and 15-minute turnaround constraints are respected (including the exact boundary), PLB is preferred when available, impossible-to-fit flights are unassigned with a reason, and empty metrics do not divide by zero. These tests target the rules that must never be broken and the most likely edge cases. A production system would add API integration tests, malformed stand-file tests, and randomized invariant/property tests.

## 9. Use of AI
- You know GPT helped me get through it most of the time, even this entire Readme it wrote!
- **ChatGPT** was used to help outline the module structure, discuss validation edge cases, draft implementation scaffolding, and suggest focused pytest cases.
- AI-generated suggestions were reviewed rather than accepted blindly. The implementation uses a simple deterministic greedy allocator instead of introducing a complex optimization dependency; invalid rows are recorded explicitly rather than silently skipped. The time-window policy and metric denominators are stated here so the planner can challenge them.
- The developer should run the project, inspect the generated CSVs, execute the tests, and personally review/rework the implementation before submission. In particular, the allocator, validation rules, and metric definitions should be understood line by line.

## 10. What I would do with one more day

I would add API integration tests and property-based tests for non-overlap, compatibility, and turnaround invariants; improve allocation with a look-ahead strategy to protect scarce PLB capacity; add structured logging and validation for malformed stand data; and expose a configurable planning date/buffer rather than relying on a fixed sample window.
#   A i r p o r t - S t a n d - A l l o c a t i o n 
 
 
