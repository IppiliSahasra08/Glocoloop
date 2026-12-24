
def select_required_metrics(question: str) -> list[str]:
    """
    Maps a user question to the patient metrics required
    to answer it.

    This function does not generate or calculate values.
    It only identifies which metrics are relevant.
    """

    question = question.lower().strip()
    required_metrics = []

    # Time in range
    if any(term in question for term in [
        "time in range",
        "tir",
        "target range",
        "glucose range"
    ]):
        required_metrics.extend([
            "time_in_range_pct",
            "above_range_pct",
            "below_range_pct"
        ])

    # Average glucose
    if any(term in question for term in [
        "average glucose",
        "mean glucose",
        "average blood sugar"
    ]):
        required_metrics.append("mean_glucose")

    # Glucose variability
    if any(term in question for term in [
        "variability",
        "fluctuation",
        "standard deviation",
        "glucose swings"
    ]):
        required_metrics.append("std_deviation")

    # General glucose trends
    if any(term in question for term in [
        "glucose trends",
        "glucose trend",
        "glucose pattern",
        "glucose patterns"
    ]):
        required_metrics.extend([
            "mean_glucose",
            "minimum",
            "maximum",
            "std_deviation"
        ])

    # Remove duplicates while preserving order
    return list(dict.fromkeys(required_metrics))
