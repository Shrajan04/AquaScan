"""
computer_vision/preprocessing.py
----------------------------------
WHY THIS MODULE EXISTS:
    Raw microscope images can be blurry, too dark, or too bright.
    Running YOLO on a bad image gives unreliable results.
    This module checks image quality BEFORE detection runs,
    and applies basic fixes to improve detection accuracy.

WHAT IT DOES:
    1. Checks if image is blurry (Laplacian variance method)
    2. Checks brightness level
    3. Resizes image if needed
    4. Applies contrast enhancement if image is flat
    5. Returns quality report + preprocessed image

MODULES USED:
    - cv2 (OpenCV) : image processing operations
    - numpy        : pixel value calculations
"""

import cv2
import numpy as np
from pathlib import Path

# ── Quality Thresholds (Configurable) ─────────────────────────
BLUR_THRESHOLD       = 50.0   # Laplacian variance below this = blurry
MIN_BRIGHTNESS       = 30      # Too dark below this (0–255 scale)
MAX_BRIGHTNESS       = 230     # Too bright above this
TARGET_SIZE          = 640     # YOLO works best at 640px
CONTRAST_CLIP_LIMIT  = 2.0     # CLAHE contrast enhancement strength


def check_quality(image_path: str) -> dict:
    """
    Check if a microscope image is suitable for YOLO detection.

    Args:
        image_path : path to the image file

    Returns:
        dict with:
            is_usable     → True/False
            blur_score    → higher = sharper
            brightness    → average pixel brightness
            issues        → list of detected problems
            warnings      → list of non-fatal warnings
    """
    img = cv2.imread(str(image_path))
    if img is None:
        return {
            "is_usable"  : False,
            "blur_score" : 0,
            "brightness" : 0,
            "issues"     : ["Cannot read image file"],
            "warnings"   : []
        }

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # ── Blur detection (Laplacian variance) ───────────────────
    # How it works: sharp images have high variance in edges.
    # Blurry images have very smooth pixel values → low variance.
    blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()

    # ── Brightness check ──────────────────────────────────────
    brightness = float(np.mean(gray))

    # ── Collect issues and warnings ───────────────────────────
    issues   = []   # fatal — image should be rejected
    warnings = []   # non-fatal — image can still be processed

    if blur_score < BLUR_THRESHOLD:
        issues.append(
            f"Image appears blurry (score: {blur_score:.1f} < {BLUR_THRESHOLD}). "
            f"Please refocus the microscope."
        )

    if brightness < MIN_BRIGHTNESS:
        warnings.append(
            f"Image is too dark (brightness: {brightness:.1f}). "
            f"Consider increasing illumination."
        )

    if brightness > MAX_BRIGHTNESS:
        warnings.append(
            f"Image is overexposed (brightness: {brightness:.1f}). "
            f"Consider reducing illumination."
        )

    # Image is usable if no fatal issues
    is_usable = len(issues) == 0

    return {
        "is_usable"  : is_usable,
        "blur_score" : round(blur_score, 2),
        "brightness" : round(brightness, 2),
        "issues"     : issues,
        "warnings"   : warnings
    }


def preprocess(image_path: str,
               target_size: int = TARGET_SIZE,
               enhance_contrast: bool = True) -> np.ndarray:
    """
    Load and preprocess a microscope image for YOLO detection.

    Steps:
        1. Load image
        2. Resize to target size (maintains aspect ratio)
        3. Apply CLAHE contrast enhancement
        4. Return processed numpy array

    Args:
        image_path       : path to the input image
        target_size      : resize longest side to this (pixels)
        enhance_contrast : apply CLAHE contrast enhancement

    Returns:
        Preprocessed image as numpy array (BGR format for OpenCV/YOLO)
    """
    img = cv2.imread(str(image_path))
    if img is None:
        raise FileNotFoundError(f"Cannot load image: {image_path}")

    # ── Resize (keep aspect ratio) ────────────────────────────
    h, w = img.shape[:2]
    if max(h, w) > target_size:
        scale = target_size / max(h, w)
        new_w = int(w * scale)
        new_h = int(h * scale)
        img   = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)

    # ── CLAHE contrast enhancement ────────────────────────────
    # WHY: Microscope images often have low contrast.
    # CLAHE (Contrast Limited Adaptive Histogram Equalization)
    # improves local contrast without over-brightening.
    if enhance_contrast:
        lab  = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(
            clipLimit   = CONTRAST_CLIP_LIMIT,
            tileGridSize= (8, 8)
        )
        l     = clahe.apply(l)
        lab   = cv2.merge((l, a, b))
        img   = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

    return img


def preprocess_and_save(image_path: str,
                        output_dir: str = "results/preprocessed") -> str:
    """
    Preprocess image and save it to a folder.
    Returns path to the saved preprocessed image.
    """
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    processed = preprocess(image_path)
    stem      = Path(image_path).stem
    out_path  = output / f"{stem}_preprocessed.jpg"
    cv2.imwrite(str(out_path), processed)

    return str(out_path)


# ── CLI Test ───────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    test_image = sys.argv[1] if len(sys.argv) > 1 else "test_image/sample.jpg"

    print("=" * 55)
    print("  Image Quality Check + Preprocessing — Test Run")
    print("=" * 55)

    # Step 1: Quality check
    print(f"\n🔍 Checking quality of: {test_image}")
    quality = check_quality(test_image)

    print(f"\n📋 QUALITY REPORT")
    print(f"{'─'*50}")
    print(f"   Usable       : {'✅ YES' if quality['is_usable'] else '❌ NO'}")
    print(f"   Blur score   : {quality['blur_score']}  "
          f"(threshold: {BLUR_THRESHOLD})")
    print(f"   Brightness   : {quality['brightness']}  "
          f"(range: {MIN_BRIGHTNESS}–{MAX_BRIGHTNESS})")

    if quality["issues"]:
        print(f"\n   ❌ ISSUES:")
        for issue in quality["issues"]:
            print(f"      • {issue}")

    if quality["warnings"]:
        print(f"\n   ⚠️  WARNINGS:")
        for w in quality["warnings"]:
            print(f"      • {w}")

    if quality["is_usable"]:
        # Step 2: Preprocess
        print(f"\n⚙️  Preprocessing image...")
        out = preprocess_and_save(test_image)
        print(f"   ✅ Saved preprocessed image to: {out}")
    else:
        print(f"\n   ⚠️  Image rejected — fix issues before running detection.")

    print(f"\n✅ Quality check complete!")