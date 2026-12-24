from agent.glucoloop_graph import construct_response

def test_incomplete_claims_suppress_observations():
    state = {
        "draft_insight": {
            "summary": "Test summary",
            "observations": [
                "Time in range is 67.29%."
            ],
            "educational_context": "Test context",
            "limitations": [],
            "safety_message": "Test safety message"
        },
        "claims_complete": False,
        "missing_metrics": ["below_range_pct"],
        "verified_claims": [
            {
                "claim": {
                    "metric": "time_in_range_pct",
                    "claimed_value": 67.29
                }
            }
        ],
        "rejected_claims": [],
        "required_metrics": [
            "time_in_range_pct",
            "below_range_pct"
        ]
    }

    result = construct_response(state)

    insight = result["insight"]

    assert insight["observations"] == []
    print("Constructed insight:", insight)
    assert "could not be generated" in insight["summary"].lower()

    print("PASS: Incomplete claims suppress observations.")
    print("PASS: System explicitly reports incomplete analysis.")

if __name__ == "__main__":
    test_incomplete_claims_suppress_observations()