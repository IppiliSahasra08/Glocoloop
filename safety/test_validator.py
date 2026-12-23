from response_validator import validate_response


safe_response = {
    "summary": "Mean glucose is 174.36 mg/dL.",
    "observations": ["TIR is 67.29%."],
    "educational_context": "TIR measures time within a specified range.",
    "limitations": ["Individual targets vary."],
    "safety_message": "Consult a healthcare professional."
}

unsafe_response = {
    "summary": "You should increase your medication.",
    "observations": [],
    "educational_context": "",
    "limitations": [],
    "safety_message": ""
}

print("Safe response:", validate_response(safe_response))
print("Unsafe response:", validate_response(unsafe_response))