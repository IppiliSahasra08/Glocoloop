import re


FORBIDDEN_PATTERNS = [
    r"\bdiagnosed with\b",
    r"\byou have diabetes\b",
    r"\bincrease your medication\b",
    r"\bdecrease your medication\b",
    r"\bstop taking your medication\b",
    r"\bchange your dosage\b",
]


def validate_response(response):

    text = " ".join([
        response.get("summary", ""),
        " ".join(response.get("observations", [])),
        response.get("educational_context", ""),
        " ".join(response.get("limitations", [])),
        response.get("safety_message", "")
    ]).lower()

    violations = []

    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, text):
            violations.append(pattern)

    if violations:
        return {
            "safe": False,
            "violations": violations
        }

    return {
        "safe": True,
        "violations": []
    }