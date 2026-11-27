"""
backend/main.py
----------------
WHY THIS EXISTS:
    Entry point for the FastAPI backend.
    - Creates the FastAPI app
    - Enables CORS so React frontend can call the API
    - Registers all routes
    - Provides a health check endpoint
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routes.camera    import router as camera_router
from backend.routes.detection import router as detection_router
from backend.routes.report    import router as report_router 

# ── Create FastAPI app ─────────────────────────────────────────
app = FastAPI(
    title       = "Microplastic Detection API",
    description = "Detects and analyzes microplastics in microscope images using YOLO",
    version     = "1.0.0"
)

# ── CORS — allows React (port 5173) to call this API ──────────
app.add_middleware(
    CORSMiddleware,
    allow_origins  = ["http://localhost:5173", "http://localhost:3000"],
    allow_methods  = ["*"],
    allow_headers  = ["*"]
)

# ── Register routes ────────────────────────────────────────────
app.include_router(detection_router, prefix="/api")
app.include_router(camera_router, prefix="/api/camera")
app.include_router(report_router,    prefix="/api/report")

# ── Health check ───────────────────────────────────────────────
@app.get("/")
def root():
    return {
        "status" : "running",
        "message": "Microplastic Detection API is online",
        "docs"   : "/docs"
    }

@app.get("/api/health")
def health():
    return {"status": "ok"}