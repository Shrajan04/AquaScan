"""
backend/services/analysis_service.py
--------------------------------------
WHY THIS EXISTS:
    The API route should not contain analysis logic.
    This service connects all Day 1 modules and returns
    one clean result dict that FastAPI sends to the frontend.

    Route → Service → (detector + counter + size + concentration + exposure + risk)
"""

import sys
from pathlib import Path
from computer_vision.preprocessing import check_quality, preprocess_and_save

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from detection.detector         import load_model, detect
from analysis.particle_counter  import count_particles, get_average_confidence
from analysis.size_estimation   import estimate_particle_sizes, get_size_summary
from analysis.concentration     import calculate_concentration, calculate_class_concentration
from risk_assessment.exposure   import calculate_exposure
from risk_assessment.risk_model import assess_risk, score_health_systems

# ── Load model once when backend starts ───────────────────────
MODEL_PATH = Path("models/best.pt")
_model     = None


def get_model():
    """Load model once and reuse (singleton pattern)."""
    global _model
    if _model is None:
        _model = load_model(str(MODEL_PATH))
    return _model


def run_full_analysis(
    image_path       : str,
    conf_threshold   : float = 0.25,
    sample_volume_ml : float = 1.0,
    um_per_pixel     : float = 0.5,
    daily_water_L    : float = 2.0
) -> dict:
    """
    Run the complete microplastic analysis pipeline on one image.

    Args:
        image_path       : path to the uploaded image
        conf_threshold   : YOLO confidence threshold
        sample_volume_ml : water sample volume in mL
        um_per_pixel     : microscope calibration factor
        daily_water_L    : daily water intake in litres

    Returns:
        Complete analysis result dict ready to send to frontend
    """
    model = get_model()

     # ── 0. Image Quality Check ─────────────────────────────────
    quality = check_quality(image_path)
    if not quality["is_usable"] and quality["blur_score"] == 0:
        return {
            "status" : "rejected",
            "reason" : quality["issues"],
            "quality": quality
        }


    # 1. YOLO Detection
    detection_result = detect(image_path, model, conf_threshold)

    # 2. Particle Counting
    counts   = count_particles(detection_result["detections"])
    avg_conf = get_average_confidence(detection_result["detections"])

    # 3. Size Estimation
    sized_detections = estimate_particle_sizes(
        detection_result["detections"],
        um_per_pixel=um_per_pixel
    )
    size_summary = get_size_summary(sized_detections)

    # 4. Concentration
    concentration = calculate_concentration(
        particle_count   = counts["total_count"],
        sample_volume_ml = sample_volume_ml
    )
    class_concentration = calculate_class_concentration(
        class_counts     = counts["class_counts"],
        sample_volume_ml = sample_volume_ml
    )

    # 5. Exposure
    exposure = calculate_exposure(
        concentration_per_ml = concentration["concentration_per_ml"],
        daily_water_intake_L = daily_water_L
    )

    # 6. Risk Assessment
    risk = assess_risk(
        concentration_per_ml = concentration["concentration_per_ml"],
        daily_exposure       = exposure["daily_exposure_particles"],
        class_counts         = counts["class_counts"],
        avg_particle_size_um = size_summary["avg_length_um"]
    )
    health_systems = score_health_systems(
        concentration_per_ml = concentration["concentration_per_ml"],
        daily_exposure       = exposure["daily_exposure_particles"],
        class_counts         = counts["class_counts"],
        avg_particle_size_um = size_summary["avg_length_um"]
    )

    return {
        "status": "success",

        "quality": {                          
            "blur_score" : quality["blur_score"],
            "brightness" : quality["brightness"],
            "is_usable"  : quality["is_usable"],
            "warnings"   : quality["warnings"],
            "issues"     : quality["issues"]
        },

        "detection": {
            "total_count"         : counts["total_count"],
            "average_confidence"  : avg_conf,
            "annotated_image_path": detection_result["annotated_image_path"],
            "annotated_image_b64" : detection_result["annotated_image_b64"],
            "class_names"         : detection_result["class_names"],
            "detections"          : detection_result["detections"]
        },

        "particle_counts": {
            "total"      : counts["total_count"],
            "by_class"   : counts["class_counts"],
            "percentages": counts["class_percentages"],
            "dominant"   : counts["dominant_class"]
        },

        "size": {
            "avg_length_um"       : size_summary["avg_length_um"],
            "min_length_um"       : size_summary["min_length_um"],
            "max_length_um"       : size_summary["max_length_um"],
            "avg_area_um2"        : size_summary["avg_area_um2"],
            "size_category_counts": size_summary["size_category_counts"],
            "um_per_pixel"        : um_per_pixel
        },

        "concentration": {
            "per_ml"       : concentration["concentration_per_ml"],
            "level"        : concentration["concentration_level"],
            "by_class"     : class_concentration,
            "sample_volume": sample_volume_ml,
            "formula"      : concentration["formula_used"]
        },

        "exposure": {
            "daily_particles" : exposure["daily_exposure_particles"],
            "yearly_particles": exposure["yearly_exposure_particles"],
            "daily_water_L"   : exposure["daily_water_intake_L"]
        },

        "risk": {
            "level"      : risk["risk_level"],
            "score"      : risk["risk_score"],
            "color"      : risk["risk_color"],
            "emoji"      : risk["risk_emoji"],
            "description": risk["description"],
            "disclaimer" : risk["disclaimer"]
        },

        "health_systems": health_systems
    }
