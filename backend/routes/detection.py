"""
backend/routes/detection.py
----------------------------
WHY THIS EXISTS:
    Defines the POST /api/detect endpoint.
    Receives an uploaded image, saves it temporarily,
    runs analysis_service, returns the result as JSON.
"""

import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from backend.services.analysis_service import run_full_analysis

router     = APIRouter()
UPLOAD_DIR = Path("results/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/detect")
async def detect_microplastics(
    file             : UploadFile = File(...),
    conf_threshold   : float = 0.25,
    sample_volume_ml : float = 1.0,
    um_per_pixel     : float = 0.5,
    daily_water_L    : float = 2.0
):
    """
    Upload a microscope image and run full microplastic analysis.
    Returns JSON with detection results, counts, sizes,
    concentration, exposure, and risk assessment.
    """

    # ── Validate file type ─────────────────────────────────────
    allowed = {".jpg", ".jpeg", ".png", ".bmp"}
    suffix  = Path(file.filename).suffix.lower()
    if suffix not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type '{suffix}'. Allowed: {list(allowed)}"
        )

    # ── Save uploaded file ─────────────────────────────────────
    unique_name = f"{uuid.uuid4().hex}{suffix}"
    save_path   = UPLOAD_DIR / unique_name

    with open(save_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # ── Run full analysis pipeline ─────────────────────────────
    try:
        result = run_full_analysis(
            image_path       = str(save_path),
            conf_threshold   = conf_threshold,
            sample_volume_ml = sample_volume_ml,
            um_per_pixel     = um_per_pixel,
            daily_water_L    = daily_water_L
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # ── Handle rejected images (failed quality check) ──────────
    if result.get("status") == "rejected":
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Image rejected by quality check",
                "issues" : result.get("reason", []),
                "quality": result.get("quality", {})
            }
        )

    # ── Return result (annotated image is base64 inside result) ─
    return result