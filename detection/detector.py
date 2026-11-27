"""
detection/detector.py
---------------------
WHY THIS MODULE EXISTS:
    This is the core AI module of the project.
    It loads the trained YOLO model and runs inference on any image.
    Keeping detection logic here (separate from the API and frontend)
    means both the CLI test script AND the FastAPI backend can reuse
    the same code without duplication.

WHAT IT DOES:
    1. Loads best.pt using Ultralytics YOLO
    2. Prints model class names so we can verify them
    3. Runs inference on an input image
    4. Filters detections by a confidence threshold
    5. Returns structured results: class, confidence, bounding box
    6. Saves annotated image and encodes it as base64 for the frontend

MODULES USED:
    - ultralytics YOLO : runs the AI detection model
    - cv2 (OpenCV)     : saves the annotated output image
    - base64           : encodes image so React can display it directly
    - pathlib.Path     : handles file paths cleanly on Windows
"""

import base64
from pathlib import Path
from ultralytics import YOLO
import cv2

# ── Configuration ──────────────────────────────────────────────
MODEL_PATH           = Path("models/best.pt")
RESULTS_DIR          = Path("results")
CONFIDENCE_THRESHOLD = 0.25


# ── Load Model ─────────────────────────────────────────────────
def load_model(model_path: str = str(MODEL_PATH)) -> YOLO:
    """
    Load the YOLO model from disk.
    Call this ONCE at startup — not on every detection request.
    """
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"❌ Model not found at: {model_path}\n"
            f"   Make sure best.pt is inside models/"
        )

    model = YOLO(str(path))
    print(f"✅ Model loaded successfully")
    print(f"📁 Path     : {model_path}")
    print(f"📋 Classes  : {model.names}")
    print(f"🔧 Task     : {model.task}")
    return model


# ── Run Detection ──────────────────────────────────────────────
def detect(image_path: str, model: YOLO,
           conf_threshold: float = CONFIDENCE_THRESHOLD) -> dict:
    """
    Run YOLO inference on a single image.

    Args:
        image_path     : Path to the input image file
        model          : Already-loaded YOLO model (from load_model())
        conf_threshold : Minimum confidence to keep a detection

    Returns:
        dict with detections, count, annotated image path + base64
    """

    # Validate image exists
    img_path = Path(image_path)
    if not img_path.exists():
        raise FileNotFoundError(f"❌ Image not found: {image_path}")

    # Run YOLO inference
    results = model.predict(
        source=str(img_path),
        conf=conf_threshold,
        save=False,
        verbose=False
    )

    # Parse detections
    detections = []
    result = results[0]

    for box in result.boxes:
        class_id    = int(box.cls[0])
        confidence  = float(box.conf[0])
        bbox_coords = box.xyxy[0].tolist()

        x1, y1, x2, y2 = (int(c) for c in bbox_coords)
        width  = x2 - x1
        height = y2 - y1

        detections.append({
            "class_id"   : class_id,
            "class_name" : model.names[class_id],
            "confidence" : round(confidence, 4),
            "bbox": {
                "x1"    : x1,
                "y1"    : y1,
                "x2"    : x2,
                "y2"    : y2,
                "width" : width,
                "height": height
            }
        })

    # Save annotated image to results/
    RESULTS_DIR.mkdir(exist_ok=True)
    annotated_frame = result.plot()
    output_filename = img_path.stem + "_detected.jpg"
    output_path     = RESULTS_DIR / output_filename
    cv2.imwrite(str(output_path), annotated_frame)

    # Encode annotated image as base64
    # WHY: React cannot access the server filesystem directly.
    # Sending base64 in the JSON response means React can display
    # the image immediately without a second HTTP request.
    with open(str(output_path), "rb") as f:
        annotated_b64 = base64.b64encode(f.read()).decode("utf-8")

    return {
        "detections"          : detections,
        "total_count"         : len(detections),
        "annotated_image_path": str(output_path),
        "annotated_image_b64" : f"data:image/jpeg;base64,{annotated_b64}",
        "image_path"          : str(image_path),
        "class_names"         : model.names
    }


# ── CLI Test ───────────────────────────────────────────────────
if __name__ == "__main__":
    import sys

    test_image = sys.argv[1] if len(sys.argv) > 1 else "test_image/sample.jpg"

    print("=" * 55)
    print("   Microplastic YOLO Detector — Test Run")
    print("=" * 55)

    model  = load_model()

    print(f"\n🔍 Running detection on: {test_image}")
    output = detect(test_image, model)

    print(f"\n{'─'*55}")
    print(f"📊 DETECTION SUMMARY")
    print(f"{'─'*55}")
    print(f"   Total particles detected : {output['total_count']}")
    print(f"   Annotated image saved to : {output['annotated_image_path']}")
    print(f"   Base64 length            : {len(output['annotated_image_b64'])} chars")

    print(f"\n🔬 INDIVIDUAL DETECTIONS:")
    print(f"{'─'*55}")

    if output['total_count'] == 0:
        print("   ⚠️  No particles detected. Try lowering conf_threshold.")
    else:
        for i, det in enumerate(output["detections"], 1):
            print(
                f"   [{i:>2}]  Class: {det['class_name']:<10}  "
                f"Confidence: {det['confidence']:.1%}  "
                f"BBox: ({det['bbox']['x1']},{det['bbox']['y1']}) → "
                f"({det['bbox']['x2']},{det['bbox']['y2']})  "
                f"Size: {det['bbox']['width']}×{det['bbox']['height']} px"
            )

    print(f"\n✅ Test complete!")