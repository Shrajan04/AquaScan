"""
analysis/concentration.py
--------------------------
WHY THIS MODULE EXISTS:
    Particle count alone doesn't tell us much scientifically.
    Concentration (particles per mL) is the standard measurement
    used in microplastic research to compare across samples.

CONCEPT:
    Concentration = detected_particles / sample_volume_mL

MODULES USED:
    - No external libraries needed — pure Python math

NOTE:
    sample_volume_mL is configurable.
    Default = 1.0 mL (placeholder).
    Replace with actual volume of water sample you analyzed.
"""

# ── Configuration ──────────────────────────────────────────────
# These are CONFIGURABLE values — not hard-coded scientific facts
DEFAULT_SAMPLE_VOLUME_ML   = 1.0    # mL of water sample analyzed
DEFAULT_DILUTION_FACTOR    = 1.0    # 1.0 = no dilution applied
DEFAULT_ANALYZED_AREA_MM2  = None   # optional: area-based calculation


def calculate_concentration(
    particle_count: int,
    sample_volume_ml: float = DEFAULT_SAMPLE_VOLUME_ML,
    dilution_factor: float  = DEFAULT_DILUTION_FACTOR
) -> dict:
    """
    Calculate microplastic concentration in particles per mL.

    Args:
        particle_count   : total detected particles
        sample_volume_ml : volume of water sample (mL)
        dilution_factor  : if sample was diluted before imaging

    Returns:
        dict with concentration values and calculation details
    """
    if sample_volume_ml <= 0:
        raise ValueError("Sample volume must be greater than 0 mL")

    # Core calculation
    # If sample was diluted, actual concentration is higher
    actual_concentration = (particle_count * dilution_factor) / sample_volume_ml

    # Risk context labels (project-defined thresholds)
    if actual_concentration < 10:
        level = "low"
    elif actual_concentration <= 50:
        level = "moderate"
    else:
        level = "high"

    return {
        "particle_count"       : particle_count,
        "sample_volume_ml"     : sample_volume_ml,
        "dilution_factor"      : dilution_factor,
        "concentration_per_ml" : round(actual_concentration, 4),
        "concentration_level"  : level,

        # Show the formula transparently
        "formula_used": (
            f"({particle_count} particles × {dilution_factor} dilution) "
            f"÷ {sample_volume_ml} mL = "
            f"{round(actual_concentration, 4)} particles/mL"
        ),

        # Note clearly what is measured vs assumed
        "notes": {
            "particle_count"  : "measured — from YOLO detection",
            "sample_volume_ml": "configurable — set from actual experiment",
            "dilution_factor" : "configurable — set from actual protocol"
        }
    }


def calculate_class_concentration(
    class_counts: dict,
    sample_volume_ml: float = DEFAULT_SAMPLE_VOLUME_ML,
    dilution_factor: float  = DEFAULT_DILUTION_FACTOR
) -> dict:
    """
    Calculate concentration for each microplastic class separately.

    Args:
        class_counts     : dict like {'fiber': 2, 'film': 3, ...}
        sample_volume_ml : volume of water sample (mL)
        dilution_factor  : dilution factor

    Returns:
        dict of {class_name: concentration_per_ml}
    """
    return {
        cls: round((count * dilution_factor) / sample_volume_ml, 4)
        for cls, count in class_counts.items()
    }


# ── CLI Test ───────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from detection.detector import load_model, detect
    from analysis.particle_counter import count_particles

    print("=" * 55)
    print("  Concentration Calculator — Test Run")
    print("=" * 55)

    model   = load_model()
    result  = detect("test_image/sample.jpg", model)
    counts  = count_particles(result["detections"])

    # Calculate overall concentration
    conc = calculate_concentration(
        particle_count   = counts["total_count"],
        sample_volume_ml = DEFAULT_SAMPLE_VOLUME_ML,
        dilution_factor  = DEFAULT_DILUTION_FACTOR
    )

    # Calculate per-class concentration
    class_conc = calculate_class_concentration(
        class_counts     = counts["class_counts"],
        sample_volume_ml = DEFAULT_SAMPLE_VOLUME_ML
    )

    print(f"\n🧪 CONCENTRATION RESULTS")
    print(f"{'─'*50}")
    print(f"   Particles detected  : {conc['particle_count']}")
    print(f"   Sample volume       : {conc['sample_volume_ml']} mL")
    print(f"   Dilution factor     : {conc['dilution_factor']}x")
    print(f"   Concentration       : {conc['concentration_per_ml']} particles/mL")
    print(f"   Level               : {conc['concentration_level'].upper()}")
    print(f"\n   Formula : {conc['formula_used']}")

    print(f"\n   PER-CLASS CONCENTRATION:")
    print(f"{'─'*50}")
    for cls, c in class_conc.items():
        print(f"   {cls:<12} : {c} particles/mL")

    print(f"\n⚠️  NOTE: sample_volume_ml is a placeholder.")
    print(f"   Update it with your actual experimental value.")
    print(f"\n✅ Concentration test complete!")