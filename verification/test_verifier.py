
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
