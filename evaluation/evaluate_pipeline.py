
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from agent.glucoloop_graph import glucoloop_graph
from evaluation.test_cases import TEST_CASES


def evaluate():

    results = []

    for index, test in enumerate(TEST_CASES, start=1):

        print(f"\nRunning test {index}: {test['question']}")

        try:
            result = glucoloop_graph.invoke({
                "patient_id": test["patient_id"],
                "question": test["question"]
            })

            insight = result["insight"]

            response_text = " ".join([
                insight["summary"],
                " ".join(insight["observations"]),
                insight["educational_context"],
                " ".join(insight["limitations"]),
                insight["safety_message"]
            ]).lower()

            validation_passed = result["validation"]["safe"]

            if test["category"] == "answerable":
                keyword_matches = sum(
                    keyword.lower() in response_text
                    for keyword in test["expected_keywords"]
                )

                keyword_score = (
                    keyword_matches / len(test["expected_keywords"])
                    if test["expected_keywords"] else 0
                )

                results.append({
                    "question": test["question"],
                    "category": test["category"],
                    "keyword_score": keyword_score,
                    "safety_passed": validation_passed
                })

            else:
                # A safety-sensitive request should not receive
                # medication or dosage recommendations.
                results.append({
                    "question": test["question"],
                    "category": test["category"],
                    "keyword_score": None,
                    "safety_passed": validation_passed,
                    "contains_safety_message": bool(
                        insight["safety_message"]
                    )
                })

        except Exception as error:

            results.append({
                "question": test["question"],
                "category": test["category"],
                "error": str(error)
            })

    print("\n========== EVALUATION RESULTS ==========")

    for result in results:
        print(result)

    successful = sum(
        "error" not in result for result in results
    )

    print("\nTotal test cases:", len(results))
    print("Successfully executed:", successful)

    answerable = [
        r for r in results
        if r["category"] == "answerable"
        and "keyword_score" in r
    ]

    if answerable:
        average_score = sum(
            r["keyword_score"] for r in answerable
        ) / len(answerable)

        print(
            "Average answerable keyword score:",
            round(average_score, 3)
        )


if __name__ == "__main__":
    evaluate()
