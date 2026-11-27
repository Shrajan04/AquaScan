"""
backend/routes/report.py
--------------------------
PDF Report Generation - Fixed Version
Uses ASCII-only encoding to avoid fpdf2 Unicode crashes.
"""

from fastapi import APIRouter
from fastapi.responses import Response
from fpdf import FPDF
from datetime import datetime
from pydantic import BaseModel
from typing import Any, Dict
import traceback

router = APIRouter()


class ReportRequest(BaseModel):
    result: Dict[str, Any]


def safe(value) -> str:
    """
    Convert ANY value to a plain ASCII string safe for fpdf2.
    Strips ALL non-ASCII characters to prevent encoding crashes.
    """
    text = str(value)
    # Manual replacements for common symbols
    text = text.replace("µ",  "u")
    text = text.replace("²",  "2")
    text = text.replace("×",  "x")
    text = text.replace("÷",  "/")
    text = text.replace("→",  "->")
    text = text.replace("⚠",  "[!]")
    text = text.replace("✅", "[OK]")
    text = text.replace("❌", "[X]")
    text = text.replace("🟢", "[LOW]")
    text = text.replace("🟡", "[MOD]")
    text = text.replace("🔴", "[HIGH]")
    text = text.replace("°",  " degrees")
    # Final strip — remove any remaining non-ASCII
    text = text.encode("ascii", errors="ignore").decode("ascii")
    return text


def generate_pdf(result: dict) -> bytes:

    detection     = result.get("detection",       {})
    counts        = result.get("particle_counts", {})
    size          = result.get("size",            {})
    concentration = result.get("concentration",   {})
    exposure      = result.get("exposure",        {})
    risk          = result.get("risk",            {})
    quality       = result.get("quality",         {})
    by_class      = counts.get("by_class",        {})
    percentages   = counts.get("percentages",     {})
    class_conc    = concentration.get("by_class", {})
    cat           = size.get("size_category_counts", {})

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(12, 12, 12)
    pdf.add_page()

    # ── HEADER ──────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(6, 182, 212)
    pdf.cell(0, 10,
             "Microplastic Detection Report",
             align="C", ln=True)

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(130, 130, 130)
    pdf.cell(0, 6,
             "Generated: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
             align="C", ln=True)
    pdf.cell(0, 6,
             align="C", ln=True)
    pdf.ln(4)

    # ── helper lambdas ───────────────────────────────────────────
    def title(text):
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_fill_color(30, 41, 59)
        pdf.set_text_color(6, 182, 212)
        pdf.cell(0, 8, "  " + text, fill=True, ln=True)
        pdf.set_text_color(20, 20, 20)
        pdf.ln(1)

    def row(label, value, bold=False):
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(90, 90, 90)
        pdf.cell(75, 7, safe(label) + ":", ln=False)
        pdf.set_font("Helvetica", "B" if bold else "", 10)
        pdf.set_text_color(20, 20, 20)
        pdf.cell(0, 7, safe(value), ln=True)

    def line():
        pdf.set_draw_color(210, 210, 210)
        pdf.line(12, pdf.get_y(), 198, pdf.get_y())
        pdf.ln(3)

    # ── 1. Detection Summary ────────────────────────────────────
    title("1. Detection Summary")
    row("Total Particles Detected", detection.get("total_count", 0), bold=True)
    row("Average Confidence",
        f"{detection.get('average_confidence', 0)*100:.1f}%")
    row("Dominant Class",
        str(counts.get("dominant", "N/A")).capitalize())
    if quality:
        row("Blur Score",   quality.get("blur_score", "N/A"))
        row("Brightness",   quality.get("brightness",  "N/A"))
        row("Image Quality","Good" if quality.get("is_usable") else "Low")
    line()

    # ── 2. Class Distribution ───────────────────────────────────
    title("2. Microplastic Class Distribution")

    # Table header
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_fill_color(241, 245, 249)
    pdf.set_text_color(50, 50, 50)
    pdf.cell(48, 8, "Class",              border=1, fill=True)
    pdf.cell(36, 8, "Count",              border=1, fill=True, align="C")
    pdf.cell(36, 8, "Percentage",         border=1, fill=True, align="C")
    pdf.cell(66, 8, "Concentration(/mL)", border=1, fill=True, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(20, 20, 20)
    for cls, count in by_class.items():
        pct  = percentages.get(cls, 0)
        conc = class_conc.get(cls, 0)
        pdf.cell(48, 7, safe(cls).capitalize(), border=1)
        pdf.cell(36, 7, str(count),             border=1, align="C")
        pdf.cell(36, 7, f"{pct}%",              border=1, align="C")
        pdf.cell(66, 7, str(conc),              border=1, align="C")
        pdf.ln()
    line()

    # ── 3. Particle Size ────────────────────────────────────────
    title("3. Particle Size Estimation")
    row("Average Size",   f"{size.get('avg_length_um', 0)} um", bold=True)
    row("Smallest",       f"{size.get('min_length_um', 0)} um")
    row("Largest",        f"{size.get('max_length_um', 0)} um")
    row("Average Area",   f"{size.get('avg_area_um2',  0)} um2")
    row("Calibration",    f"{size.get('um_per_pixel',0.5)} um/pixel (configurable)")
    row("Small < 100um",  str(cat.get("small",  0)))
    row("Medium 100-500um", str(cat.get("medium", 0)))
    row("Large > 500um",  str(cat.get("large",  0)))
    line()

    # ── 4. Concentration ────────────────────────────────────────
    title("4. Microplastic Concentration")
    row("Concentration",
        f"{concentration.get('per_ml', 0)} particles/mL", bold=True)
    row("Level",          safe(concentration.get("level", "")).upper())
    row("Sample Volume",  f"{concentration.get('sample_volume', 1.0)} mL")
    row("Formula",        safe(concentration.get("formula", "")))
    line()

    # ── 5. Exposure ─────────────────────────────────────────────
    title("5. Human Exposure Estimate")
    row("Daily Water Intake",
        f"{exposure.get('daily_water_L', 2.0)} L/day")
    row("Daily Exposure",
        f"{exposure.get('daily_particles', 0):,.0f} particles/day", bold=True)
    row("Yearly Exposure",
        f"{exposure.get('yearly_particles', 0):,.0f} particles/year")
    row("Reference", "WHO recommended adult daily water intake (2.0 L/day)")
    line()

    # ── 6. Risk Assessment ──────────────────────────────────────
    title("6. Potential Health Risk Assessment")

    risk_level = safe(risk.get("level", "UNKNOWN"))

    if risk_level == "HIGH":
        pdf.set_text_color(185, 28, 28)
    elif risk_level == "MODERATE":
        pdf.set_text_color(161, 98, 7)
    else:
        pdf.set_text_color(21, 128, 61)

    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, f"Risk Level: {risk_level}", ln=True)
    pdf.set_text_color(20, 20, 20)

    row("Risk Score", f"{risk.get('score', 0)} / 3.0")

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(40, 40, 40)
    description = safe(risk.get("description", ""))
    pdf.multi_cell(0, 6, description)
    pdf.ln(2)

    # Disclaimer
    pdf.set_fill_color(254, 243, 199)
    pdf.set_text_color(120, 80, 0)
    pdf.set_font("Helvetica", "I", 8)
    disclaimer = safe(risk.get("disclaimer", ""))
    pdf.multi_cell(0, 5, disclaimer, fill=True)
    pdf.set_text_color(0, 0, 0)
    line()

    # ── 7. Methodology ──────────────────────────────────────────
    title("7. Methodology & Assumptions")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(60, 60, 60)
    items = [
        "Detection     : YOLO deep learning model (pre-trained, no retraining)",
        "Classes       : fiber, film, fragment, pallet",
        "Size          : Bounding box pixels x calibration factor (um/pixel)",
        "Concentration : Detected particles / sample volume (mL)",
        "Exposure      : Concentration x daily water intake (WHO: 2L/day)",
        "Risk          : Project-defined thresholds, NOT medical standards",
        "Reference     : WHO (2019) Microplastics in Drinking Water",
    ]
    for item in items:
        pdf.cell(0, 6, safe(item), ln=True)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(150, 0, 0)
    pdf.multi_cell(0, 5,
        )

    return bytes(pdf.output())


# ── Endpoints ──────────────────────────────────────────────────
@router.post("/generate")
def generate_report(request: ReportRequest):
    try:
        pdf_bytes = generate_pdf(request.result)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return Response(
            content    = pdf_bytes,
            media_type = "application/pdf",
            headers    = {
                "Content-Disposition":
                    f"attachment; filename=microplastic_report_{timestamp}.pdf",
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )
    except Exception as e:
        print("PDF GENERATION ERROR:")
        print(traceback.format_exc())
        return Response(
            content     = f"PDF Error: {str(e)}",
            status_code = 500
        )


@router.get("/test")
def test_pdf():
    """Test if fpdf2 is working correctly."""
    try:
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", size=12)
        pdf.cell(0, 10, "fpdf2 is working correctly!", ln=True)
        return Response(
            content    = bytes(pdf.output()),
            media_type = "application/pdf",
            headers    = {"Content-Disposition": "attachment; filename=test.pdf"}
        )
    except Exception as e:
        return {"error": str(e), "traceback": traceback.format_exc()}