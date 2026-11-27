"""
risk_assessment/risk_model.py
------------------------------
WHY THIS MODULE EXISTS:
    Converts measured/calculated values into a human-readable
    risk assessment that the dashboard can display.

    Uses a transparent rule-based scoring system.
    Does NOT make medical diagnoses.
    Does NOT claim established clinical thresholds.

METHOD:
    Scores are assigned based on:
      1. Concentration level    (40% weight)
      2. Particle size          (30% weight)
      3. Particle type          (20% weight)
      4. Daily exposure         (10% weight)

    Final score → LOW / MODERATE / HIGH risk category

⚠️  DISCLAIMER:
    All thresholds are PROJECT-DEFINED assessment criteria.
    This is an environmental exposure estimate only.
    This is NOT a medical diagnosis or clinical assessment.
    Reference: WHO (2019) Microplastics in Drinking Water (general guidance)
"""

# ── Risk Thresholds (Project-Defined) ─────────────────────────
# These are configurable — not established medical standards

CONCENTRATION_THRESHOLDS = {
    "low"     : (0,  10),    # < 10 particles/mL
    "moderate": (10, 50),    # 10–50 particles/mL
    "high"    : (50, float("inf"))  # > 50 particles/mL
}

DAILY_EXPOSURE_THRESHOLDS = {
    "low"     : (0,      10_000),
    "moderate": (10_000, 100_000),
    "high"    : (100_000, float("inf"))
}

# Particle type risk weight
# Based on physical properties (size, shape, surface area)
# Fibers and fragments are considered higher concern due to shape
TYPE_RISK_WEIGHTS = {
    "fiber"   : 3,   # elongated — harder to filter by body
    "fragment": 3,   # irregular shape — higher surface area
    "film"    : 2,   # flat — moderate concern
    "pallet"  : 1,   # rounded — lower relative concern
}

# Size risk weight (larger particles → more visible/filterable,
# smaller particles → penetrate deeper)
# < 10 µm → highest concern (can penetrate cells)
# 10–100 µm → moderate concern
# > 100 µm → lower concern (filtered by body more easily)
SIZE_RISK_MAP = {
    "very_small": 4,   # < 10 µm
    "small"     : 3,   # 10–100 µm
    "medium"    : 2,   # 100–500 µm
    "large"     : 1,   # > 500 µm
}

# Particle associations follow the existing particle-health descriptions in
# the dashboard. Scoring uses the existing TYPE_RISK_WEIGHTS values below.
HEALTH_SYSTEM_PARTICLE_CLASSES = {
    "Respiratory": ("fiber",),
    "Gastrointestinal": ("fragment",),
    "Inflammatory": ("fiber", "film", "fragment", "pallet"),
    "Oxidative Stress": ("film", "fragment", "pallet"),
}


def _score_concentration(concentration_per_ml: float) -> int:
    """Returns 1 (low), 2 (moderate), or 3 (high) based on concentration."""
    if concentration_per_ml < 10:
        return 1
    elif concentration_per_ml <= 50:
        return 2
    else:
        return 3


def _score_exposure(daily_exposure: float) -> int:
    """Returns 1, 2, or 3 based on daily exposure."""
    if daily_exposure < 10_000:
        return 1
    elif daily_exposure <= 100_000:
        return 2
    else:
        return 3


def _score_particle_types(class_counts: dict) -> float:
    """Returns weighted average risk score based on particle type mix."""
    total = sum(class_counts.values())
    if total == 0:
        return 1.0
    weighted = sum(
        TYPE_RISK_WEIGHTS.get(cls, 1) * count
        for cls, count in class_counts.items()
    )
    return round(weighted / total, 2)


def _score_particle_size(avg_length_um: float) -> int:
    """Returns size-based risk score."""
    if avg_length_um < 10:
        return SIZE_RISK_MAP["very_small"]
    elif avg_length_um <= 100:
        return SIZE_RISK_MAP["small"]
    elif avg_length_um <= 500:
        return SIZE_RISK_MAP["medium"]
    else:
        return SIZE_RISK_MAP["large"]


def assess_risk(
    concentration_per_ml : float,
    daily_exposure        : float,
    class_counts          : dict,
    avg_particle_size_um  : float
) -> dict:
    """
    Calculate overall potential health risk score.

    Args:
        concentration_per_ml : from concentration.py
        daily_exposure        : from exposure.py
        class_counts          : {'fiber': 2, 'film': 3, ...}
        avg_particle_size_um  : average particle length in µm

    Returns:
        dict with risk_level, score, contributing factors, disclaimer
    """
    # Individual component scores
    conc_score  = _score_concentration(concentration_per_ml)
    exp_score   = _score_exposure(daily_exposure)
    type_score  = _score_particle_types(class_counts)
    size_score  = _score_particle_size(avg_particle_size_um)

    # Weighted final score (out of 3.0)
    final_score = (
        conc_score  * 0.40 +
        size_score  * 0.30 +
        type_score  * 0.20 +
        exp_score   * 0.10
    )
    final_score = round(final_score, 2)

    # Map score to risk level
    if final_score < 1.5:
        risk_level = "LOW"
        risk_color = "green"
        risk_emoji = "🟢"
        description = (
            "Low potential exposure detected. "
            "Concentration is within lower observed ranges."
        )
    elif final_score <= 2.5:
        risk_level = "MODERATE"
        risk_color = "yellow"
        risk_emoji = "🟡"
        description = (
            "Moderate potential exposure detected. "
            "Concentration is within ranges commonly reported in "
            "urban water samples."
        )
    else:
        risk_level = "HIGH"
        risk_color = "red"
        risk_emoji = "🔴"
        description = (
            "High potential exposure detected. "
            "Concentration exceeds commonly reported ranges. "
            "Further analysis is recommended."
        )

    return {
        "risk_level"      : risk_level,
        "risk_color"      : risk_color,
        "risk_emoji"      : risk_emoji,
        "risk_score"      : final_score,
        "max_score"       : 3.0,
        "description"     : description,

        "component_scores": {
            "concentration_score": conc_score,
            "exposure_score"     : exp_score,
            "type_score"         : type_score,
            "size_score"         : size_score
        },
        "weights_used": {
            "concentration": "40%",
            "size"         : "30%",
            "type"         : "20%",
            "exposure"     : "10%"
        },
        "disclaimer": (
            "⚠️  This is a potential exposure estimate only. "
            "Thresholds are project-defined assessment criteria. "
            "This is NOT a medical diagnosis. "
            "Reference: WHO (2019) Microplastics in Drinking Water."
        )
    }


def score_health_systems(
    concentration_per_ml: float,
    daily_exposure: float,
    class_counts: dict,
    avg_particle_size_um: float,
) -> dict:
    """Score system relevance using the overall risk model's inputs and scale."""
    concentration_score = _score_concentration(concentration_per_ml)
    exposure_score = _score_exposure(daily_exposure)
    size_score = _score_particle_size(avg_particle_size_um)
    results = {}

    for system, associated_classes in HEALTH_SYSTEM_PARTICLE_CLASSES.items():
        relevant_counts = {
            particle_type: max(0, class_counts.get(particle_type, 0))
            for particle_type in associated_classes
        }
        relevant_total = sum(relevant_counts.values())
        if relevant_total == 0:
            results[system] = {"score": 0, "level": "LOW"}
            continue

        weighted_type_score = sum(
            TYPE_RISK_WEIGHTS.get(particle_type, 1) * count
            for particle_type, count in relevant_counts.items()
        ) / relevant_total

        # Keep the existing overall model's component weights and 1–3 scale.
        combined_score = (
            concentration_score * 0.40
            + size_score * 0.30
            + weighted_type_score * 0.20
            + exposure_score * 0.10
        )
        score = max(0, min(100, round((combined_score / 3.0) * 100)))
        level = "LOW" if score <= 40 else "MODERATE" if score <= 70 else "HIGH"
        results[system] = {"score": score, "level": level}

    return results


# ── CLI Test ───────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from detection.detector import load_model, detect
    from analysis.particle_counter import count_particles
    from analysis.size_estimation import estimate_particle_sizes, get_size_summary
    from analysis.concentration import calculate_concentration
    from risk_assessment.exposure import calculate_exposure

    print("=" * 55)
    print("  Risk Assessment — Test Run")
    print("=" * 55)

    model   = load_model()
    result  = detect("test_image/sample.jpg", model)
    counts  = count_particles(result["detections"])
    sized   = estimate_particle_sizes(result["detections"])
    summary = get_size_summary(sized)
    conc    = calculate_concentration(counts["total_count"])
    exp     = calculate_exposure(conc["concentration_per_ml"])

    risk = assess_risk(
        concentration_per_ml = conc["concentration_per_ml"],
        daily_exposure       = exp["daily_exposure_particles"],
        class_counts         = counts["class_counts"],
        avg_particle_size_um = summary["avg_length_um"]
    )

    print(f"\n{risk['risk_emoji']}  POTENTIAL HEALTH RISK ASSESSMENT")
    print(f"{'─'*50}")
    print(f"   Risk Level    : {risk['risk_level']} {risk['risk_emoji']}")
    print(f"   Risk Score    : {risk['risk_score']} / {risk['max_score']}")
    print(f"   Description   : {risk['description']}")

    print(f"\n   COMPONENT SCORES:")
    for factor, score in risk["component_scores"].items():
        print(f"   {factor:<25} : {score}")

    print(f"\n   WEIGHTS USED:")
    for factor, weight in risk["weights_used"].items():
        print(f"   {factor:<25} : {weight}")

    print(f"\n{risk['disclaimer']}")
    print(f"\n✅ Risk assessment test complete!")
