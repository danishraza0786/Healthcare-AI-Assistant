
import json
from backend import simplify_medical_text

# Load all test cases
with open("test_cases.json", "r", encoding="utf-8") as file:
    test_cases = json.load(file)

passed = 0
failed = 0
results = []

print("\n========== MEDICARE AI TEST REPORT ==========\n")

for test in test_cases:
    result = simplify_medical_text(test["input"])

    actual_english = result["simple_english"]
    actual_review = result["needs_review"]

    expected_english = test["expected_english"]
    expected_review = test["needs_review"]

    english_pass = actual_english == expected_english
    review_pass = actual_review == expected_review

    status = "PASS" if english_pass and review_pass else "FAIL"

    if status == "PASS":
        passed += 1
    else:
        failed += 1

    print(f"Test ID: {test['id']} - {status}")

    results.append({
        "id": test["id"],
        "input": test["input"],
        "expected": expected_english,
        "actual": actual_english,
        "expected_review": expected_review,
        "actual_review": actual_review,
        "status": status
    })

    if status == "FAIL":
        print("Expected:", expected_english)
        print("Actual:", actual_english)
        print("Expected review:", expected_review)
        print("Actual review:", actual_review)
        print("-----------------------------------")

total = len(test_cases)
accuracy = (passed / total * 100) if total else 0

print("\n========== FINAL RESULT ==========")
print("Total Tests:", total)
print("Passed:", passed)
print("Failed:", failed)
print(f"Accuracy: {accuracy:.2f}%")

with open("test_results.json", "w", encoding="utf-8") as file:
    json.dump(results, file, indent=4, ensure_ascii=False)

print("\nDetailed results saved in test_results.json")
