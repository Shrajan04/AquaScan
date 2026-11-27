"""
backend/routes/camera.py
--------------------------
WHY THIS EXISTS:
    API endpoints to control the USB microscope camera.
    - /api/camera/start    → open camera
    - /api/camera/stop     → release camera
    - /api/camera/capture  → capture frame + run analysis
    - /api/camera/stream   → MJPEG live feed for React

MJPEG Stream explained:
    Browser loads <img src="/api/camera/stream" />
    FastAPI keeps sending JPEG frames as multipart response
    Browser displays them as a live video feed
    No WebSocket or complex setup needed.
"""

import asyncio
from fastapi import APIRouter
from fastapi.responses import JSONResponse, StreamingResponse

from hardware.camera import get_camera
from backend.services.analysis_service import run_full_analysis

router = APIRouter()


@router.get("/start")
def start_camera():
    """Open the USB microscope camera."""
    camera = get_camera()
    result = camera.start()
    return result


@router.get("/stop")
def stop_camera():
    """Release the camera."""
    camera = get_camera()
    camera.stop()
    return {"success": True, "message": "Camera stopped"}


@router.get("/status")
def camera_status():
    """Check if camera is open."""
    camera = get_camera()
    return {
        "is_open"     : camera.is_open,
        "camera_index": camera.camera_index
    }


@router.get("/stream")
def stream_camera():
    """
    MJPEG video stream endpoint.
    React loads this as: <img src="http://localhost:8000/api/camera/stream" />
    The browser keeps the connection open and displays frames as video.
    """
    camera = get_camera()

    def generate_frames():
        while True:
            frame_bytes = camera.get_jpeg_frame()
            if frame_bytes is None:
                break
            # MJPEG multipart format
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" +
                frame_bytes +
                b"\r\n"
            )

    return StreamingResponse(
        generate_frames(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


@router.post("/capture")
def capture_and_analyze(
    conf_threshold   : float = 0.25,
    sample_volume_ml : float = 1.0,
    um_per_pixel     : float = 0.5,
    daily_water_L    : float = 2.0
):
    """
    Capture one frame from the microscope camera,
    then run the full microplastic analysis pipeline on it.
    Returns the same result format as /api/detect.
    """
    camera = get_camera()

    if not camera.is_open:
        return JSONResponse(
            status_code=400,
            content={"error": "Camera is not open. Call /api/camera/start first."}
        )

    # Capture frame and save to disk
    capture = camera.capture_frame()
    if not capture["success"]:
        return JSONResponse(
            status_code=500,
            content={"error": capture["message"]}
        )

    # Run full analysis on the captured image
    result = run_full_analysis(
        image_path       = capture["image_path"],
        conf_threshold   = conf_threshold,
        sample_volume_ml = sample_volume_ml,
        um_per_pixel     = um_per_pixel,
        daily_water_L    = daily_water_L
    )

    # Add captured image preview to result
    result["captured_image_b64"] = capture["image_b64"]

    return result