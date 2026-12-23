
import os

from app import create_app
from app.services.ocr_service import OCRService
from app.services.report_service import ReportService
from app.services.pdf_service import PDFService


app = create_app()

ocr = OCRService()
report_service = ReportService()
pdf_service = PDFService()

IMAGE_PATH = "test_images/sample_label.jpg"

PDF_PATH = os.path.join(
    "reports",
    "chocolate_biscuits_report.pdf"
)


print("\n================================")
print("FOOD ANALYSIS PDF TEST")
print("================================")


try:

    with app.app_context():

        # Step 1: Extract and analyze product image
        print("\nStep 1: Analyzing product image...")

        results = ocr.analyze_image(IMAGE_PATH)

        print("OCR analysis completed.")

        # Step 2: Generate structured report
        print("\nStep 2: Generating analysis report...")

        report = report_service.generate_report(
            results["analysis_results"],
            product_name="Chocolate Biscuits"
        )

        print("Analysis report generated.")

        # Step 3: Generate PDF
        print("\nStep 3: Creating PDF...")

        generated_file = pdf_service.generate_pdf(
            report,
            PDF_PATH
        )

        print("\nPDF GENERATED SUCCESSFULLY!")

        print("\nPDF LOCATION:")
        print(os.path.abspath(generated_file))

        print("\nFILE SIZE:")
        print(os.path.getsize(generated_file), "bytes")

    print("\n================================")
    print("PDF TEST COMPLETED!")
    print("================================")

except Exception as error:

    print("\nPDF TEST FAILED:")
    print(type(error).__name__, ":", error)
