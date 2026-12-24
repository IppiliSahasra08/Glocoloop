import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
from verification.claim_schema import InsightClaim
from verification.claim_verifier import verify_claim


patient_id = "P014"

# Test 1: Correct claim
correct_claim = InsightClaim(
    claim_id="C001",
    metric="time_in_range_pct",
    claimed_value=67.29,
    unit="percentage",
    comparison="below",
    reference_value=70.0,
    interpretation=(
        "The patient's Time in Range is below "
        "the illustrative 70% reference."
    )
)

# Test 2: Deliberately incorrect claim
incorrect_claim = InsightClaim(
    claim_id="C002",
    metric="time_in_range_pct",
    claimed_value=85.50,
    unit="percentage",
    comparison="above",
    reference_value=70.0,
    interpretation=(
        "The patient's Time in Range is above "
        "the illustrative 70% reference."
    )
)

print("\nTEST 1: CORRECT CLAIM")
print(verify_claim(patient_id, correct_claim))

print("\nTEST 2: INCORRECT CLAIM")
print(verify_claim(patient_id, incorrect_claim))

# Test 3: Correct number, incorrect comparison

wrong_comparison_claim = InsightClaim(
    claim_id="C003",
    metric="time_in_range_pct",
    claimed_value=67.29,
    unit="percentage",
    comparison="above",
    reference_value=70.0,
    interpretation="Time in Range is above 70%."
)

print("\nTEST 3: INCORRECT COMPARISON")
print(verify_claim(patient_id, wrong_comparison_claim))

wrong_unit_claim = InsightClaim(
    claim_id="C004",
    metric="time_in_range_pct",
    claimed_value=67.29,
    unit="mg/dL",
    comparison="below",
    reference_value=70.0,
    interpretation="Time in Range is below 70."
)

print("\nTEST 4: INCORRECT UNIT")
print(verify_claim(patient_id, wrong_unit_claim))

missing_patient_claim = InsightClaim(
    claim_id="C005",
    metric="time_in_range_pct",
    claimed_value=67.29,
    unit="percentage",
    comparison="below",
    reference_value=70.0,
    interpretation="Test missing patient data."
)

print("\nTEST 5: MISSING PATIENT")
print(verify_claim("P999", missing_patient_claim))

empty_window_claim = InsightClaim(
    claim_id="C006",
    metric="time_in_range_pct",
    claimed_value=67.29,
    unit="percentage",
    comparison="below",
    reference_value=70.0,
    window_start="2027-01-01T00:00:00",
    window_end="2027-01-02T00:00:00",
    interpretation="Test an empty time window."
)

print("\nTEST 6: EMPTY TIME WINDOW")
print(verify_claim("P014", empty_window_claim))


empty_window_claim = InsightClaim(
    claim_id="C006",
    metric="time_in_range_pct",
    claimed_value=67.29,
    unit="percentage",
    comparison="below",
    reference_value=70.0,
    window_start="2027-01-01T00:00:00",
    window_end="2027-01-02T00:00:00",
    interpretation="Test an empty time window."
)

print("\nTEST 6: EMPTY TIME WINDOW")
print(verify_claim("P014", empty_window_claim))