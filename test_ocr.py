
from app import create_app
from app.services.ocr_service import OCRService

app = create_app()
ocr = OCRService()

IMAGE_PATH = "test_images/sample_label.jpg"

print("\n================================")
print("FOOD INGREDIENT OCR TEST")
print("================================")

try:
    with app.app_context():

        results = ocr.analyze_image(IMAGE_PATH)

        print("\nEXTRACTED TEXT")
        print(results["extracted_text"])

        print("\nINGREDIENT SECTION")
        print(results["ingredient_text"])

        print("\nALLERGEN AND RISK ANALYSIS")

        for result in results["analysis_results"]:

            print("\nIngredient:", result["entered_name"])
            print("Identification:", result["identification_status"])
            print("Allergens:", result["allergens"])
            print("Risk classification:", result["risk_classification"])

    print("\nOCR TEST COMPLETED!")

except Exception as error:
    print("\nOCR TEST FAILED:")
    print(error)
