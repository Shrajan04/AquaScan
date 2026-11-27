"""
analysis/size_estimation.py
----------------------------
WHY THIS MODULE EXISTS:
    YOLO gives us bounding box size in pixels.
    To report particle size in micrometers (µm), we need to
    convert using a microscope calibration factor.

CONCEPT:
    µm_per_pixel = known physical distance (µm) / pixel distance
    particle_size_µm = pixel_size × µm_per_pixel

MODULES USED:
    - math : for area and diagonal calculations

NOTE:
    µm_per_pixel = 0.5 is a placeholder default.
    Replace it with your actual microscope calibration value.
    (e.g., if 100 pixels = 50µm, then µm_per_pixel = 0.5)
"""

import math

# ── Calibration Configuration ──────────────────────────────────────────────────
# DEFAULT calibration factor — CONFIGURABLE, not a hard scientific fact
# To calibrate: measure a known object (e.g., 100µm scale bar) on your
# microscope image and count how many pixels it spans.
# µm_per_pixel = 100µm / pixel_count
DEFAULT_UM_PER_PIXEL = 0.5   # placeholder — update from real calibration


def estimate_particle_sizes(detections: list,
                             um_per_pixel: float = DEFAULT_UM_PER_PIXEL) -> list:
    """
    Add size estimates (in µm) to each detection.

    Args:
        detections   : list of detection dicts from detector.detect()
        um_per_pixel : calibration factor (µm per pixel)

    Returns:
        Same list with added 'size_um' dict in each detection:
            length_um  → longest bounding box side in µm
            width_um   → shortest bounding box side in µm
            area_um2   → estimated area in µm²
            diagonal_um→ bounding box diagonal in µm
            size_category → 'small' / 'medium' / 'large'
    """
    sized_detections = []

    for det in detections:
        bbox   = det["bbox"]
        px_w   = bbox["width"]
        px_h   = bbox["height"]

        # Convert pixel dimensions to µm
        um_w   = round(px_w * um_per_pixel, 2)
        um_h   = round(px_h * um_per_pixel, 2)

        length_um   = max(um_w, um_h)          # longest side
        width_um    = min(um_w, um_h)          # shortest side
        area_um2    = round(um_w * um_h, 2)
        diagonal_um = round(
            math.sqrt(um_w**2 + um_h**2), 2
        )

        # Size category (project-defined thresholds)
        # < 100µm  → small
        # 100–500µm → medium
        # > 500µm  → large
        if length_um < 100:
            category = "small"
        elif length_um <= 500:
            category = "medium"
        else:
            category = "large"

        sized_det = dict(det)   # copy original detection
        sized_det["size_um"] = {
            "length_um"    : length_um,
            "width_um"     : width_um,
            "area_um2"     : area_um2,
            "diagonal_um"  : diagonal_um,
            "size_category": category,
            "um_per_pixel" : um_per_pixel   # keep calibration value visible
        }
        sized_detections.append(sized_det)

    return sized_detections


def get_size_summary(sized_detections: list) -> dict:
    """
    Calculate overall size statistics from all detections.

    Returns:
        dict with avg, min, max particle sizes and category breakdown
    """
    if not sized_detections:
        return {
            "avg_length_um": 0.0,
            "min_length_um": 0.0,
            "max_length_um": 0.0,
            "avg_area_um2" : 0.0,
            "size_category_counts": {"small": 0, "medium": 0, "large": 0}
        }

    lengths = [d["size_um"]["length_um"] for d in sized_detections]
    areas   = [d["size_um"]["area_um2"]  for d in sized_detections]

    category_counts = {"small": 0, "medium": 0, "large": 0}
    for d in sized_detections:
        cat = d["size_um"]["size_category"]
        category_counts[cat] += 1

    return {
        "avg_length_um"       : round(sum(lengths) / len(lengths), 2),
        "min_length_um"       : round(min(lengths), 2),
        "max_length_um"       : round(max(lengths), 2),
        "avg_area_um2"        : round(sum(areas) / len(areas), 2),
        "size_category_counts": category_counts
    }


# ── CLI Test ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from detection.detector import load_model, detect
    from analysis.particle_counter import count_particles

    print("=" * 55)
    print("  Size Estimation — Test Run")
    print("=" * 55)

    model  = load_model()
    result = detect("test_image/sample.jpg", model)
    counts = count_particles(result["detections"])

    # Estimate sizes using default calibration
    sized = estimate_particle_sizes(
        result["detections"],
        um_per_pixel=DEFAULT_UM_PER_PIXEL
    )
    summary = get_size_summary(sized)

    print(f"\n🔬 Calibration factor : {DEFAULT_UM_PER_PIXEL} µm/pixel  (placeholder)")
    print(f"\n📏 SIZE SUMMARY")
    print(f"{'─'*50}")
    print(f"   Average size : {summary['avg_length_um']} µm")
    print(f"   Smallest     : {summary['min_length_um']} µm")
    print(f"   Largest      : {summary['max_length_um']} µm")
    print(f"   Avg area     : {summary['avg_area_um2']} µm²")
    print(f"\n   SIZE CATEGORIES:")
    for cat, cnt in summary['size_category_counts'].items():
        print(f"   {cat:<8} : {cnt}")

    print(f"\n📋 INDIVIDUAL PARTICLE SIZES:")
    print(f"{'─'*50}")
    for i, d in enumerate(sized, 1):
        s = d['size_um']
        print(f"   [{i:>2}] {d['class_name']:<10}  "
              f"{s['length_um']:>7.1f} µm × {s['width_um']:>6.1f} µm  "
              f"({s['size_category']})")

    print(f"\n✅ Size estimation test complete!")