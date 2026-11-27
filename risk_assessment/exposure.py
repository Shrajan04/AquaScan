"""
risk_assessment/exposure.py
----------------------------
WHY THIS MODULE EXISTS:
    Concentration (particles/mL) tells us about the water sample.
    Exposure tells us how many particles a PERSON might actually
    ingest based on how much water they drink per day.

    This bridges the gap between lab measurement and human impact.

FORMULA:
    Daily exposure  = concentration × daily water intake (mL)
    Yearly exposure = daily exposure × exposure days per year

REFERENCE:
    Daily water intake default: 2.0 L/day
    Source: WHO recommended adult daily water intake

IMPORTANT:
    All values here are CONFIGURABLE.
    Clearly marked as assumptions where real data is unavailable.
"""

# ── Configurable Parameters ────────────────────────────────────
# Based on WHO recommended adult daily water intake
DEFAULT_DAILY_WATER_INTAKE_L  = 2.0    # litres per day
DEFAULT_EXPOSURE_DAYS_PER_YEAR = 365   # days per year
DEFAULT_INGESTION_RATE        = 1.0    # fraction ingested (1.0 = 100%)


def calculate_exposure(
    concentration_per_ml    : float,
    daily_water_intake_L    : float = DEFAULT_DAILY_WATER_INTAKE_L,
    exposure_days_per_year  : int   = DEFAULT_EXPOSURE_DAYS_PER_YEAR,
    ingestion_rate          : float = DEFAULT_INGESTION_RATE
) -> dict:
    """
    Estimate human microplastic exposure from water consumption.

    Args:
        concentration_per_ml   : particles/mL from concentration.py
        daily_water_intake_L   : litres of water consumed per day
        exposure_days_per_year : number of days exposed per year
        ingestion_rate         : fraction of particles ingested (0.0–1.0)

    Returns:
        dict with daily, yearly exposure and metadata
    """
    # Convert litres to mL for calculation
    daily_intake_ml = daily_water_intake_L * 1000  # 2L = 2000 mL

    # Core exposure calculations
    daily_exposure  = concentration_per_ml * daily_intake_ml * ingestion_rate
    yearly_exposure = daily_exposure * exposure_days_per_year

    # Lifetime estimate (70 years average)
    lifetime_exposure = yearly_exposure * 70

    return {
        # ── Inputs ──────────────────────────────────────────────
        "concentration_per_ml"     : round(concentration_per_ml, 4),
        "daily_water_intake_L"     : daily_water_intake_L,
        "daily_water_intake_ml"    : daily_intake_ml,
        "exposure_days_per_year"   : exposure_days_per_year,
        "ingestion_rate"           : ingestion_rate,

        # ── Results ─────────────────────────────────────────────
        "daily_exposure_particles" : round(daily_exposure, 2),
        "yearly_exposure_particles": round(yearly_exposure, 2),
        "lifetime_exposure_particles": round(lifetime_exposure, 2),

        # ── Transparency ────────────────────────────────────────
        "formulas": {
            "daily" : f"{concentration_per_ml} × {daily_intake_ml} mL × {ingestion_rate} = {round(daily_exposure,2)} particles/day",
            "yearly": f"{round(daily_exposure,2)} × {exposure_days_per_year} days = {round(yearly_exposure,2)} particles/year"
        },
        "data_sources": {
            "daily_water_intake"   : "WHO recommended adult daily intake (2.0 L/day)",
            "concentration"        : "Measured — YOLO detection on water sample",
            "ingestion_rate"       : "Assumption: 100% of detected particles ingested",
            "exposure_days"        : "Assumption: daily exposure, 365 days/year"
        }
    }


# ── CLI Test ───────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from detection.detector import load_model, detect
    from analysis.particle_counter import count_particles
    from analysis.concentration import calculate_concentration

    print("=" * 55)
    print("  Exposure Estimator — Test Run")
    print("=" * 55)

    model  = load_model()
    result = detect("test_image/sample.jpg", model)
    counts = count_particles(result["detections"])
    conc   = calculate_concentration(counts["total_count"])

    exposure = calculate_exposure(conc["concentration_per_ml"])

    print(f"\n🧍 EXPOSURE ESTIMATE")
    print(f"{'─'*50}")
    print(f"   Concentration       : {exposure['concentration_per_ml']} particles/mL")
    print(f"   Daily water intake  : {exposure['daily_water_intake_L']} L ({exposure['daily_water_intake_ml']} mL)")
    print(f"   Daily exposure      : {exposure['daily_exposure_particles']:,.0f} particles/day")
    print(f"   Yearly exposure     : {exposure['yearly_exposure_particles']:,.0f} particles/year")
    print(f"   Lifetime exposure   : {exposure['lifetime_exposure_particles']:,.0f} particles (over 70 years)")

    print(f"\n📐 FORMULAS USED:")
    for k, v in exposure["formulas"].items():
        print(f"   {k:<8} : {v}")

    print(f"\n📌 DATA SOURCES:")
    for k, v in exposure["data_sources"].items():
        print(f"   {k:<22} : {v}")

    print(f"\n✅ Exposure test complete!")