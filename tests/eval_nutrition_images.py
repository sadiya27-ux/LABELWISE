"""
Image-level accuracy check for the nutrition OCR.

Needs test_images\\nutrition\\truth.json and the label images.
Run from the project root:  python tests\\eval_nutrition_images.py

Reports per field: correct / WRONG / missing, and for every image whether
a wrong value would reach the user WITHOUT the review warning being raised
("SILENT WRONG"), which is the failure that matters most.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.nutrition_ocr_service import NutritionOCRService

FOLDER = os.path.join("test_images", "nutrition")

with open(os.path.join(FOLDER, "truth.json"), encoding="utf-8") as f:
    truth_all = json.load(f)

service = NutritionOCRService()
totals = {"correct": 0, "wrong": 0, "missing": 0}
images_with_wrong = 0
silent_wrong_images = []

for name, truth in truth_all.items():
    print(f"\n=== {name} ===")
    try:
        result = service.extract_from_image(os.path.join(FOLDER, name))
    except Exception as error:
        print("  OCR FAILED:", error)
        totals["missing"] += len(truth)
        continue

    votes = result.get("field_votes", {})
    flagged = result.get("validation", {}).get("requires_manual_review", False)
    wrong_here = 0

    for field, expected in truth.items():
        got = result["nutrition"].get(field)
        if got is None:
            status = "missing"
        elif abs(got - expected) < 1e-6:
            status = "correct"
        else:
            status = "WRONG"
            wrong_here += 1
        totals["wrong" if status == "WRONG" else status] += 1
        if status != "correct":
            print(f"  {status:8} {field:16} expected={expected} got={got} votes={votes.get(field)}")

    if wrong_here:
        images_with_wrong += 1
        if flagged:
            print("  -> review warning RAISED (user is told to check)")
        else:
            print("  -> SILENT WRONG: wrong value(s) and NO review warning")
            silent_wrong_images.append(name)

done = sum(totals.values())
print("\n================ SUMMARY ================")
print(f"fields checked: {done}")
print(f"correct: {totals['correct']}   WRONG: {totals['wrong']}   missing: {totals['missing']}")
if done:
    print(f"accuracy: {100 * totals['correct'] / done:.1f}%   wrong-value rate: {100 * totals['wrong'] / done:.1f}%")
print(f"images with a wrong value: {images_with_wrong}")
print(f"of those, SILENT (no review warning): {len(silent_wrong_images)} {silent_wrong_images}")