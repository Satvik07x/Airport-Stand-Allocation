from datetime import datetime, timezone
from app.metrics import calculate_metrics


def test_metrics_empty_input_are_zero():
    result = calculate_metrics([], [{"stand_id": "P1", "stand_type": "PLB", "max_size": "L"}])
    assert result["valid_flights"] == 0
    assert result["assignment_rate_percent"] == 0
    assert result["stand_utilization_percent"] == 0
