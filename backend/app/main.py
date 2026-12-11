import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.ai_ocr import router as ai_ocr_router
from app.api.alerts import router as alerts_router
from app.api.auth import router as auth_router
from app.api.dashboard import router as dashboard_router
from app.api.patients import router as patients_router
from app.api.reports import router as reports_router
from app.api.routing import router as routing_router
from app.api.whatsapp import router as whatsapp_router
from app.core.config import settings
from app.services.ocr_service import ocr_service

app = FastAPI(title=settings.app_name)

allowed_origins = [
    origin.strip()
    for origin in settings.cors_allowed_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=settings.cors_allowed_origin_regex or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(alerts_router)
app.include_router(patients_router)
app.include_router(reports_router)
app.include_router(routing_router)
app.include_router(dashboard_router)
app.include_router(whatsapp_router)
app.include_router(ai_ocr_router)


@app.get("/")
@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": "1.0.0",
        "ocr_loaded": ocr_service.reader is not None,
    }


static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_dir):
    app.mount("/dashboard-static", StaticFiles(directory=static_dir, html=True), name="dashboard-static")

    @app.get("/dashboard-static")
    async def serve_dashboard():
        return FileResponse(os.path.join(static_dir, "index.html"))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
