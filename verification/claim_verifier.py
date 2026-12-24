
import math
import pandas as pd

from analytics.glucose_metrics import (
    get_glucose_data,
    calculate_metrics
)

from verification.claim_schema import InsightClaim


def verify_claim(
    patient_id: str,
    claim: InsightClaim,
    tolerance: float = 0.02
):
    """
    Independently verifies a numerical claim
    against the patient's glucose readings.
    """

    # 1. Retrieve original patient readings
    df = get_glucose_data(patient_id)

    if df.empty:
        return {
            "status": "insufficient_data",
            "verified": False,
            "reason": "No glucose readings found for this patient.",
            "claim_id": claim.claim_id
        }

    EXPECTED_UNITS = {
        "mean_glucose": "mg/dL",
        "median_glucose": "mg/dL",
        "std_deviation": "mg/dL",
        "minimum": "mg/dL",
        "maximum": "mg/dL",
        "time_in_range_pct": "percentage",
        "below_range_pct": "percentage",
        "above_range_pct": "percentage",
        "total_readings": "count"
    }

    UNIT_ALIASES = {
        "percent": "percentage",
        "%": "percentage",
        "mg/dl": "mg/dL",
        "readings": "count"
    }

    received_unit = UNIT_ALIASES.get(
        claim.unit.strip().lower(),
        claim.unit.strip()
    )

    expected_unit = EXPECTED_UNITS[claim.metric]

    if received_unit.lower() != expected_unit.lower():
        return {
            "claim_id": claim.claim_id,
            "status": "rejected",
            "verified": False,
            "metric": claim.metric,
            "claimed_value": claim.claimed_value,
            "recomputed_value": None,
            "reason": (
                f"Incorrect unit. Expected {expected_unit}, "
                f"received {claim.unit}."
            )
        }

    # 2. Apply the requested time window
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    if claim.window_start and claim.window_end:

        start = pd.to_datetime(claim.window_start)
        end = pd.to_datetime(claim.window_end)

        if start >= end:
            return {
                "status": "rejected",
                "verified": False,
                "reason": "Invalid time window.",
                "claim_id": claim.claim_id
            }

        df = df[
            (df["timestamp"] >= start) &
            (df["timestamp"] < end)
        ]

    elif claim.window_start or claim.window_end:
        return {
            "status": "rejected",
            "verified": False,
            "reason": "Both window boundaries must be provided.",
            "claim_id": claim.claim_id
        }

    if df.empty:
        return {
            "status": "insufficient_data",
            "verified": False,
            "reason": "No readings found in the requested time window.",
            "claim_id": claim.claim_id
        }

    # 3. Recalculate metrics using the actual readings
    actual_metrics = calculate_metrics(df)

    actual_value = float(actual_metrics[claim.metric])
    claimed_value = float(claim.claimed_value)

    if not math.isfinite(actual_value) or not math.isfinite(claimed_value):
        return {
            "status": "rejected",
            "verified": False,
            "reason": "Non-finite metric value.",
            "claim_id": claim.claim_id
        }

    # 4. Compare the LLM claim against the recomputed value
    difference = abs(actual_value - claimed_value)

    numerical_match = difference <= tolerance

    # 5. Independently verify the comparison
    comparison_valid = True

    # TIR claims must include an explicit reference comparison.
    if claim.metric == "time_in_range_pct":

        if (
            claim.comparison is None
            or claim.reference_value is None
        ):
            comparison_valid = False

        elif abs(claim.reference_value - 70.0) > tolerance:
            comparison_valid = False

    if comparison_valid and claim.comparison is not None:

        if claim.reference_value is None:
            comparison_valid = False

        elif claim.comparison == "below":
            comparison_valid = actual_value < claim.reference_value

        elif claim.comparison == "above":
            comparison_valid = actual_value > claim.reference_value

        elif claim.comparison == "equal":
            comparison_valid = (
                abs(actual_value - claim.reference_value) <= tolerance
            )

    verified = numerical_match and comparison_valid

    # 6. Return verification result and evidence metadata
    return {
        "claim_id": claim.claim_id,
        "status": "verified" if verified else "rejected",
        "verified": verified,
        "metric": claim.metric,
        "claimed_value": claimed_value,
        "recomputed_value": actual_value,
        "absolute_difference": round(difference, 4),
        "comparison_valid": comparison_valid,
        "readings_used": len(df),
        "evidence": {
            "source": "SQLite glucose_readings",
            "first_reading": str(df["timestamp"].min()),
            "last_reading": str(df["timestamp"].max()),
            "calculation": f"Recomputed {claim.metric} from patient readings."
        },
        "reason": (
            "Claim matches independently calculated data."
            if verified
            else "Claim does not match independently calculated evidence."
        )
    }
