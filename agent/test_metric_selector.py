
from agent.metric_selector import select_required_metrics


def test_metric_selector():
    test_cases = [
        {
            "question": "What does time in range mean?",
            "expected": [
                "time_in_range_pct",
                "above_range_pct",
                "below_range_pct"
            ]
        },
        {
            "question": "What is the patient's average glucose?",
            "expected": ["mean_glucose"]
        },
        {
            "question": "Explain glucose variability",
            "expected": ["std_deviation"]
        },
        {
            "question": "Explain this patient's glucose trends",
            "expected": [
                "mean_glucose",
                "minimum",
                "maximum",
                "std_deviation"
            ]
        },
        {
            "question": "What is the weather today?",
            "expected": []
        }
    ]

    passed = 0

    for i, test in enumerate(test_cases, start=1):
        actual = select_required_metrics(test["question"])
        success = actual == test["expected"]

        print(f"Test {i}: {'PASS' if success else 'FAIL'}")

        if not success:
            print("Expected:", test["expected"])
            print("Actual:", actual)

        passed += success

    print(f"\nResults: {passed}/{len(test_cases)} tests passed")


if __name__ == "__main__":
    test_metric_selector()
