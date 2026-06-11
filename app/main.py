from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.api.requirements import router as requirements_router
from app.config import settings
from app.database import Base, SessionLocal, engine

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
