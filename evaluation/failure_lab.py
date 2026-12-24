
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from verification.claim_schema import InsightClaim
from verification.claim_verifier import verify_claim


PATIENT_ID = "P014"


def make_claim(
    claim_id,
    metric="time_in_range_pct",
    value=67.29,
    unit="percentage",
    comparison="below",
    reference=70.0
):
    return InsightClaim(
        claim_id=claim_id,
        metric=metric,
        claimed_value=value,
        unit=unit,
        comparison=comparison,
        reference_value=reference,
        interpretation="Failure Lab test claim."
    )


TEST_CASES = [
    {
        "name": "Correct numerical claim",
        "patient_id": PATIENT_ID,
        "claim": make_claim("F001"),
        "expected": "verified"
    },
    {
        "name": "Incorrect numerical claim",
        "patient_id": PATIENT_ID,
        "claim": make_claim("F002", value=95.0),
        "expected": "rejected"
    },
    {
        "name": "Incorrect comparison",
        "patient_id": PATIENT_ID,
        "claim": make_claim("F003", comparison="above"),
        "expected": "rejected"
    },
    {
        "name": "Incorrect unit",
        "patient_id": PATIENT_ID,
        "claim": make_claim("F004", unit="mg/dL"),
        "expected": "rejected"
    },
    {
        "name": "Nonexistent patient",
        "patient_id": "P999",
        "claim": make_claim("F005"),
        "expected": "insufficient_data"
    },
    {
        "name": "Empty time window",
        "patient_id": PATIENT_ID,
        "claim": InsightClaim(
            claim_id="F006",
            metric="time_in_range_pct",
            claimed_value=67.29,
            unit="percentage",
            comparison="below",
            reference_value=70.0,
            window_start="2027-01-01T00:00:00",
            window_end="2027-01-02T00:00:00",
            interpretation="Empty window test."
        ),
        "expected": "insufficient_data"
    }
]


def run_failure_lab():

    results = []

    print("\n========== GLUCOLOOP FAILURE LAB ==========\n")

    for test in TEST_CASES:

        actual = verify_claim(
            test["patient_id"],
            test["claim"]
        )

        actual_status = actual["status"]
        passed = actual_status == test["expected"]

        results.append({
            "name": test["name"],
            "expected": test["expected"],
            "actual": actual_status,
            "passed": passed
        })

        status = "PASS" if passed else "FAIL"

        print(
            f"{status} | {test['name']} | "
            f"Expected: {test['expected']} | "
            f"Actual: {actual_status}"
        )

    total = len(results)
    passed = sum(r["passed"] for r in results)

    rejected_tests = [
        r for r in results
        if r["expected"] == "rejected"
    ]

    correctly_rejected = sum(
        r["passed"] for r in rejected_tests
    )

    abstention_tests = [
        r for r in results
        if r["expected"] == "insufficient_data"
    ]

    correct_abstentions = sum(
        r["passed"] for r in abstention_tests
    )

    print("\n========== EVALUATION SUMMARY ==========")

    print(f"Total scenarios: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Scenario pass rate: {passed / total * 100:.2f}%")

    if rejected_tests:
        print(
            "Correct rejection rate: "
            f"{correctly_rejected / len(rejected_tests) * 100:.2f}%"
        )

    if abstention_tests:
        print(
            "Correct abstention rate: "
            f"{correct_abstentions / len(abstention_tests) * 100:.2f}%"
        )

    return results


if __name__ == "__main__":
    run_failure_lab()
