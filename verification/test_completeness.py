
from agent.glucoloop_graph import check_claim_completeness


def test_complete_claims():
    state = {
        "required_metrics": [
            "time_in_range_pct",
            "above_range_pct",
            "below_range_pct"
        ],
        "verified_claims": [
            {"claim": {"metric": "time_in_range_pct"}},
            {"claim": {"metric": "above_range_pct"}},
            {"claim": {"metric": "below_range_pct"}}
        ],
        "rejected_claims": []
    }

    result = check_claim_completeness(state)
    print("Completeness result:", result)

    assert result["claims_complete"] is True
    assert result["missing_metrics"] == []


def test_missing_claim():
    state = {
        "required_metrics": [
            "time_in_range_pct",
            "above_range_pct",
            "below_range_pct"
        ],
        "verified_claims": [
            {"claim": {"metric": "time_in_range_pct"}},
            {"claim": {"metric": "above_range_pct"}}
        ],
        "rejected_claims": []
    }

    result = check_claim_completeness(state)

    assert result["claims_complete"] is False
    assert result["missing_metrics"] == ["below_range_pct"]


def test_rejected_claim():
    state = {
        "required_metrics": ["mean_glucose"],
        "verified_claims": [],
        "rejected_claims": [
            {"claim": {"metric": "mean_glucose"}}
        ]
    }

    result = check_claim_completeness(state)

    assert result["claims_complete"] is False
    assert result["rejected_required_metrics"] == ["mean_glucose"]


if __name__ == "__main__":
    test_complete_claims()
    print("Test 1: Complete claims PASS")

    test_missing_claim()
    print("Test 2: Missing claim PASS")

    test_rejected_claim()
    print("Test 3: Rejected claim PASS")

    print("\n3/3 completeness tests passed.")
