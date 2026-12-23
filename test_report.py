
from app import create_app
from app.services.ocr_service import OCRService
from app.services.report_service import ReportService


app = create_app()

ocr = OCRService()
report_service = ReportService()

IMAGE_PATH = "test_images/sample_label.jpg"


print("\n================================")
print("FOOD ANALYSIS REPORT TEST")
print("================================")


try:

    with app.app_context():

        # Step 1: Analyze product image
        results = ocr.analyze_image(IMAGE_PATH)

        # Step 2: Generate report
        report = report_service.generate_report(
            results["analysis_results"],
            product_name="Chocolate Biscuits"
        )

        # Step 3: Display report
        print("\nREPORT TITLE")
        print(report["report_title"])

        print("\nPRODUCT NAME")
        print(report["product_name"])

        print("\nGENERATED AT")
        print(report["generated_at"])

        print("\nINGREDIENT SUMMARY")

        for key, value in report["summary"].items():
            print(f"{key}: {value}")

        print("\nALLERGEN SUMMARY")

        for allergen, count in report["allergen_summary"].items():
            print(f"{allergen}: {count}")

        print("\nRISK SUMMARY")

        for risk, count in report["risk_summary"].items():
            print(f"{risk}: {count}")

        print("\nINGREDIENT DETAILS")

        for ingredient in report["ingredient_details"]:

            print("\nIngredient:", ingredient["ingredient_name"])

            print(
                "Identification:",
                ingredient["identification_status"]
            )

            print("Allergens:", ingredient["allergens"])

            print(
                "Risk:",
                ingredient["risk_classification"]
            )

    print("\nREPORT GENERATION SUCCESSFUL!")

except Exception as error:

    print("\nREPORT GENERATION FAILED:")
    print(error)
