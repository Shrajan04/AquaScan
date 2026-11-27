"""
hardware/camera.py
-------------------
WHY THIS MODULE EXISTS:
    Treats the USB digital microscope as a camera device.
    OpenCV reads frames from it just like a webcam.
    This module handles: open, read frame, capture, release.

MODULES USED:
    - cv2 (OpenCV) : VideoCapture reads from USB camera
    - base64       : encodes captured frame for API response
"""

import cv2
import base64
import os
import platform
import time
from pathlib import Path

CAPTURE_DIR = Path("results/captures")
CAPTURE_DIR.mkdir(parents=True, exist_ok=True)


class MicroscopeCamera:
    """
    Wraps OpenCV VideoCapture for a USB microscope/webcam.
    Use camera_index=0 for default camera, 1 for second camera etc.
    """

    def __init__(self, camera_index: int | None = None):
        self.camera_index = camera_index
        self.cap          = None
        self.is_open      = False

    def start(self) -> dict:
        """Open the camera device."""
        if self.is_open:
            return {"success": True, "message": "Camera already open"}

        # A fixed index is unreliable: Windows device order can change when a
        # USB microscope is plugged in. Try the configured index first, then
        # discover another usable camera.
        preferred = self.camera_index
        if preferred is None:
            configured = os.getenv("MICROSCOPE_CAMERA_INDEX")
            preferred = int(configured) if configured is not None else None
        indices = ([preferred] if preferred is not None else [])
        indices += [i for i in range(10) if i not in indices]

        backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF] if platform.system() == "Windows" else [cv2.CAP_ANY]
        for index in indices:
            for backend in backends:
                cap = cv2.VideoCapture(index, backend)
                if not cap.isOpened():
                    cap.release()
                    continue

                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                # Camera drivers may need a moment after opening before frames
                # become available.
                frame_ok = False
                for _ in range(5):
                    if cap.read()[0]:
                        frame_ok = True
                        break
                    time.sleep(0.1)
                if not frame_ok:
                    cap.release()
                    continue

                self.cap = cap
                self.camera_index = index
                self.is_open = True
                return {
                    "success": True,
                    "message": f"Camera {index} opened successfully",
                    "camera_index": index,
                }

        self.cap = None
        self.is_open = False
        return {
            "success": False,
            "message": "No working camera found. Check the microscope connection, close apps using it, or set MICROSCOPE_CAMERA_INDEX.",
        }

    def read_frame(self):
        """
        Read one frame from the camera.
        Returns: (success: bool, frame: numpy array or None)
        """
        if not self.is_open or self.cap is None:
            return False, None

        ret, frame = self.cap.read()
        if not ret:
            return False, None
        return True, frame

    def get_jpeg_frame(self) -> bytes | None:
        """
        Read a frame and encode it as JPEG bytes.
        Used for MJPEG streaming to browser.
        """
        ret, frame = self.read_frame()
        if not ret:
            return None
        _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        return buffer.tobytes()

    def capture_frame(self) -> dict:
        """
        Capture a single frame and save it to results/captures/.
        Returns path + base64 of the captured image.
        """
        ret, frame = self.read_frame()
        if not ret:
            return {
                "success": False,
                "message": "Failed to capture frame. Is camera open?"
            }

        # Save captured frame
        filename   = f"capture_{int(time.time())}.jpg"
        save_path  = CAPTURE_DIR / filename
        cv2.imwrite(str(save_path), frame)

        # Encode as base64 for frontend preview
        _, buffer = cv2.imencode(".jpg", frame)
        b64 = base64.b64encode(buffer).decode("utf-8")

        return {
            "success"    : True,
            "image_path" : str(save_path),
            "image_b64"  : f"data:image/jpeg;base64,{b64}",
            "filename"   : filename
        }

    def stop(self):
        """Release the camera device."""
        if self.cap:
            self.cap.release()
        self.is_open = False
        self.cap     = None

    def __del__(self):
        self.stop()


# ── Singleton camera instance used by the API ──────────────────
_camera = MicroscopeCamera(camera_index=1)


def get_camera() -> MicroscopeCamera:
    return _camera
