"""Optional barcode catalog screen; mounted in the existing analyzer route group."""
from time import time

from flask import render_template, request, session
from flask_login import login_required

from app.services.barcode_service import lookup, valid_gtin, LookupUnavailable


@login_required
def barcode_lookup():
    code = ""
    product = None
    notice = ""
    status = 200
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if not valid_gtin(code):
            notice = "Enter the 8, 12, 13 or 14 digits printed beneath the barcode. Check the final digit."
            status = 400
        elif time() - session.get("barcode_lookup_at", 0) < 5:
            notice = "Please wait a few seconds before trying another code."
            status = 429
        else:
            session["barcode_lookup_at"] = time()
            try:
                product = lookup(code, worker="workers.env" in request.environ)
                if product is None:
                    notice = "No match in the public catalog. You can still scan the actual ingredient label."
            except LookupUnavailable:
                notice = "The public catalog is temporarily unavailable. Scan the actual label or try again later."
                status = 503
    return render_template("barcode.html", code=code[:14], product=product, notice=notice), status
