import io
import time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.config import CORRIDOR_PRESETS, FRONTEND_DIST
from backend.osm_fetcher import fetch_corridor_osm
from backend.geometry_engine import analyze_corridor
from backend.optimizer import prescribe_and_optimize
from backend.exporter import generate_boq_csv, generate_audit_pdf

app = FastAPI(title="MargDrishti API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CustomPin(BaseModel):
    lat: float
    lon: float
    note: str = "Field / iRAD Blackspot Pin"


class AuditRequest(BaseModel):
    preset_id: str = "odisha_sh13"
    budget_inr: int = Field(default=1000000, ge=100000, le=50000000)
    friction_mu: float = Field(default=0.15, ge=0.08, le=0.20)
    design_speed_kmph: float = Field(default=80.0, ge=50.0, le=100.0)
    use_cache: bool = True
    custom_pins: list[CustomPin] = []


def execute_pipeline(req: AuditRequest) -> dict:
    if req.preset_id not in CORRIDOR_PRESETS:
        raise HTTPException(status_code=400, detail=f"Unknown preset_id: {req.preset_id}")

    preset = CORRIDOR_PRESETS[req.preset_id]
    t0 = time.perf_counter()

    osm_data, data_source = fetch_corridor_osm(
        req.preset_id, preset["bbox"], use_cache=req.use_cache
    )
    geom = analyze_corridor(
        osm_data=osm_data,
        bbox=preset["bbox"],
        road_classes=preset["road_classes"],
        design_speed_kmph=req.design_speed_kmph,
        friction_mu=req.friction_mu,
    )

    hazards = list(geom["hazards"])
    for idx, pin in enumerate(req.custom_pins, start=1):
        hazards.append({
            "id": f"IRAD-{idx:02d}",
            "type": "custom_irad",
            "label": "Field / iRAD Pin",
            "lat": round(pin.lat, 6),
            "lon": round(pin.lon, 6),
            "metric": pin.note,
            "risk_score": 85.0,
        })

    opt = prescribe_and_optimize(hazards, budget_inr=req.budget_inr)
    elapsed_s = round(time.perf_counter() - t0, 2)

    return {
        "corridor_name": preset["name"],
        "state": preset["state"],
        "preset_id": req.preset_id,
        "bbox": preset["bbox"],
        "data_source": data_source,
        "runtime_seconds": elapsed_s,
        "params": {
            "design_speed_kmph": req.design_speed_kmph,
            "friction_mu": req.friction_mu,
            "budget_inr": req.budget_inr,
        },
        **geom,
        "optimization": opt,
    }


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "MargDrishti"}


@app.get("/api/presets")
def get_presets():
    return CORRIDOR_PRESETS


@app.post("/api/audit")
def run_audit(req: AuditRequest):
    try:
        return execute_pipeline(req)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/export/csv")
def export_csv(req: AuditRequest):
    result = execute_pipeline(req)
    csv_text = generate_boq_csv(result)
    filename = f"MargDrishti_BoQ_{req.preset_id}_{req.budget_inr}.csv"
    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@app.post("/api/export/pdf")
def export_pdf(req: AuditRequest):
    result = execute_pipeline(req)
    pdf_bytes = generate_audit_pdf(result)
    filename = f"MargDrishti_Report_{req.preset_id}.pdf"
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# Serve production Vue build automatically when `npm run build` has been executed
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/")
    def serve_spa():
        return FileResponse(FRONTEND_DIST / "index.html")
else:
    @app.get("/")
    def root_info():
        return {
            "service": "MargDrishti API",
            "frontend_dev_url": "http://localhost:5173",
            "docs": "/docs",
        }