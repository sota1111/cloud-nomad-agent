from typing import Optional

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.api.requirements import router as requirements_router
from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app.models.requirement import AppRequirement
from app.services.cloud_selector import select_cloud

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)
app.include_router(requirements_router)

templates = Jinja2Templates(directory="app/templates")


@app.on_event("startup")
def startup_event():
    from app.services.sample_data import seed_samples
    db = SessionLocal()
    try:
        seed_samples(db)
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name}


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {})


@app.get("/input", response_class=HTMLResponse)
def input_page(request: Request):
    return templates.TemplateResponse(request, "input.html", {})


@app.post("/input", response_class=HTMLResponse)
def submit_input(
    request: Request,
    db: Session = Depends(get_db),
    name: str = Form(default="無題"),
    description: Optional[str] = Form(default=None),
    app_type: str = Form(default="web"),
    execution_frequency: Optional[str] = Form(default=None),
    monthly_access: int = Form(default=0),
    storage_gb: int = Form(default=0),
    has_image_video: Optional[str] = Form(default=None),
    has_ai: Optional[str] = Form(default=None),
    has_ocr: Optional[str] = Form(default=None),
    has_rag: Optional[str] = Form(default=None),
    has_notification: Optional[str] = Form(default=None),
    has_personal_data: Optional[str] = Form(default=None),
    is_static: Optional[str] = Form(default=None),
):
    req = AppRequirement(
        name=name,
        description=description or None,
        app_type=app_type,
        execution_frequency=execution_frequency or None,
        monthly_access=monthly_access,
        storage_gb=storage_gb,
        has_image_video=has_image_video == "on",
        has_ai=has_ai == "on",
        has_ocr=has_ocr == "on",
        has_rag=has_rag == "on",
        has_notification=has_notification == "on",
        has_personal_data=has_personal_data == "on",
        is_static=is_static == "on",
        is_sample=False,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return RedirectResponse(url=f"/compare/{req.id}", status_code=303)


@app.get("/samples", response_class=HTMLResponse)
def samples_page(request: Request, db: Session = Depends(get_db)):
    samples = db.query(AppRequirement).filter(AppRequirement.is_sample.is_(True)).all()
    return templates.TemplateResponse(request, "samples.html", {"samples": samples})


@app.get("/compare/{req_id}", response_class=HTMLResponse)
def compare_page(req_id: int, request: Request, db: Session = Depends(get_db)):
    req = db.query(AppRequirement).filter(AppRequirement.id == req_id).first()
    if not req:
        return RedirectResponse(url="/", status_code=303)
    result = select_cloud(req)
    return templates.TemplateResponse(
        request, "comparison.html", {"req": req, "result": result}
    )


@app.get("/detail/{req_id}", response_class=HTMLResponse)
def detail_page(req_id: int, request: Request, db: Session = Depends(get_db)):
    req = db.query(AppRequirement).filter(AppRequirement.id == req_id).first()
    if not req:
        return RedirectResponse(url="/", status_code=303)
    result = select_cloud(req)
    recommended = next((s for s in result.scores if s.cloud == result.recommended_cloud), None)
    return templates.TemplateResponse(
        request, "detail.html", {"req": req, "result": result, "recommended": recommended}
    )


@app.get("/architecture/{req_id}", response_class=HTMLResponse)
def architecture_page(req_id: int, request: Request, db: Session = Depends(get_db)):
    req = db.query(AppRequirement).filter(AppRequirement.id == req_id).first()
    if not req:
        return RedirectResponse(url="/", status_code=303)
    result = select_cloud(req)
    return templates.TemplateResponse(
        request, "architecture.html", {"req": req, "result": result}
    )
