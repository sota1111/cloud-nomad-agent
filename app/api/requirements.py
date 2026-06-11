import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.requirement import AppRequirement
from app.schemas.requirement import (
    AppRequirementCreate,
    AppRequirementResponse,
    ComparisonResult,
)
from app.services.cloud_selector import select_cloud

router = APIRouter(prefix="/api/requirements", tags=["requirements"])


@router.post("", response_model=AppRequirementResponse, status_code=201)
def create_requirement(req: AppRequirementCreate, db: Session = Depends(get_db)):
    db_req = AppRequirement(**req.model_dump())
    db.add(db_req)
    db.commit()
    db.refresh(db_req)
    return db_req


@router.get("", response_model=list[AppRequirementResponse])
def list_requirements(db: Session = Depends(get_db)):
    return db.query(AppRequirement).order_by(AppRequirement.created_at.desc()).all()


@router.get("/{req_id}", response_model=AppRequirementResponse)
def get_requirement(req_id: int, db: Session = Depends(get_db)):
    req = db.query(AppRequirement).filter(AppRequirement.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    return req


@router.get("/{req_id}/compare", response_model=ComparisonResult)
def compare_clouds(req_id: int, db: Session = Depends(get_db)):
    req = db.query(AppRequirement).filter(AppRequirement.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")

    result = select_cloud(req)

    # Persist recommended_cloud
    req.recommended_cloud = result.recommended_cloud
    import json as _json
    req.comparison_result = _json.dumps(
        result.model_dump(), ensure_ascii=False, default=str
    )
    db.commit()

    return result


@router.delete("/{req_id}", status_code=204)
def delete_requirement(req_id: int, db: Session = Depends(get_db)):
    req = db.query(AppRequirement).filter(AppRequirement.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    db.delete(req)
    db.commit()
