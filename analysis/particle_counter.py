"""
analysis/particle_counter.py
----------------------------
WHY THIS MODULE EXISTS:
    detector.py gives us a raw list of detections.
    This module summarises that list into counts and percentages
    that the frontend dashboard will display.

MODULES USED:
    - collections.Counter : fastest way to count items by category
"""

from collections import Counter

# All 4 confirmed class names from model.names
ALL_CLASSES = ["fiber", "film", "fragment", "pallet"]


def count_particles(detections: list) -> dict:
    """
    Count total particles and break down by class.

    Args:
        detections : list of detection dicts from detector.detect()

    Returns:
        dict with:
            total_count      → int
            class_counts     → {class_name: count}
            class_percentages→ {class_name: percentage}
            dominant_class   → class with highest count (or 'none')
    """
    total = len(detections)

    # Count occurrences of each class name
    class_counts = Counter(det["class_name"] for det in detections)

    # Make sure all 4 classes appear (even if count is 0)
    full_counts = {cls: class_counts.get(cls, 0) for cls in ALL_CLASSES}

    # Calculate percentages
    if total > 0:
        percentages = {
            cls: round((count / total) * 100, 1)
            for cls, count in full_counts.items()
        }
    else:
        percentages = {cls: 0.0 for cls in ALL_CLASSES}

    # Find dominant class
    dominant = max(full_counts, key=full_counts.get) if total > 0 else "none"

    return {
        "total_count"       : total,
        "class_counts"      : full_counts,
        "class_percentages" : percentages,
        "dominant_class"    : dominant
    }


def get_average_confidence(detections: list) -> float:
    """
    Calculate average confidence across all detections.
    Useful for showing overall detection reliability.
    """
    if not detections:
        return 0.0
    avg = sum(det["confidence"] for det in detections) / len(detections)
    return round(avg, 4)


# ── CLI Test ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from detection.detector import load_model, detect

    print("=" * 50)
    print("  Particle Counter — Test Run")
    print("=" * 50)

    model  = load_model()
    result = detect("test_image/sample.jpg", model)

    counts = count_particles(result["detections"])
    avg_conf = get_average_confidence(result["detections"])

    print(f"\n📊 PARTICLE COUNT SUMMARY")
    print(f"{'─'*40}")
    print(f"   Total particles   : {counts['total_count']}")
    print(f"   Dominant class    : {counts['dominant_class']}")
    print(f"   Avg confidence    : {avg_conf:.1%}")
    print(f"\n   CLASS BREAKDOWN:")
    for cls in ALL_CLASSES:
        count = counts['class_counts'][cls]
        pct   = counts['class_percentages'][cls]
        bar   = '█' * count
        print(f"   {cls:<12} : {count:>3}  ({pct:>5.1f}%)  {bar}")

    print(f"\n✅ Counter test complete!")