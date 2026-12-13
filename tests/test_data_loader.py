from app.data_loader import load_flights


def test_sample_data_contains_invalid_rows_and_keeps_valid_rows():
    flights, issues = load_flights()
    assert len(flights) == 30
    assert len(issues) >= 5
    assert all(issue["action"] == "dropped" and issue["reason"] for issue in issues)
