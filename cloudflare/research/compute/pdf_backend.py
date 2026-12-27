"""Private ReportLab worker; invoked only by the main service binding."""
import base64
import os
import tempfile
from workers import WorkerEntrypoint, DurableObject, Response
from pdf_service import PDFService


class PdfCompute(DurableObject):
    async def fetch(self, request):
        if request.method != "POST" or str(request.url) != "https://pdf.internal/render":
            return Response("Method not allowed", status=405)
        path = None
        try:
            size = request.headers.get("content-length")
            if size and int(size) > 1024 * 1024:
                return Response("Report too large", status=413)
            data = await request.json()
            report = data["report"]
            allergens = data.get("allergens")
            if not isinstance(report, dict):
                return Response("Invalid report", status=400)
            fd, path = tempfile.mkstemp(suffix=".pdf")
            os.close(fd)
            PDFService().generate_pdf(report, path, allergen_declarations=allergens)
            with open(path, "rb") as file:
                encoded = base64.b64encode(file.read()).decode("ascii")
            return Response.json({"pdf": encoded})
        except Exception:
            return Response("Unable to generate report", status=500)
        finally:
            if path:
                try:
                    os.remove(path)
                except OSError:
                    pass


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        return Response("Not found", status=404)
