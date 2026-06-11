from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class AppRequirementCreate(BaseModel):
    name: str
    description: Optional[str] = None
    app_type: str
    execution_frequency: Optional[str] = None
    monthly_access: Optional[int] = None
    storage_gb: Optional[int] = 0
    has_image_video: bool = False
    has_ai: bool = False
    has_ocr: bool = False
    has_rag: bool = False
    has_notification: bool = False
    has_personal_data: bool = False
    is_static: bool = False


class AppRequirementResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    app_type: str
    execution_frequency: Optional[str] = None
    monthly_access: Optional[int] = None
    storage_gb: Optional[int] = None
    has_image_video: bool
    has_ai: bool
    has_ocr: bool
    has_rag: bool
    has_notification: bool
    has_personal_data: bool
    is_static: bool
    is_sample: bool
    recommended_cloud: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class CloudScore(BaseModel):
    cloud: str
    score: int
    monthly_cost_usd: float
    free_tier_usage: str  # "High" / "Medium" / "Low"
    operation_difficulty: str  # "Easy" / "Medium" / "Hard"
    recommended_services: list[str]
    reasons: list[str]
    rejection_reasons: list[str]
    migration_candidate: Optional[str] = None


class ComparisonResult(BaseModel):
    requirement_id: int
    requirement_name: str
    recommended_cloud: str
    recommended_reason: str
    recommended_architecture: str
    scores: list[CloudScore]
