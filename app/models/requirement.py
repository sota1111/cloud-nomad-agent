import json
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AppRequirement(Base):
    __tablename__ = "app_requirements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    app_type: Mapped[str] = mapped_column(Text, nullable=False)  # web/api/job/static/image/ocr/rag/notify
    execution_frequency: Mapped[str | None] = mapped_column(Text)  # hourly/daily/monthly/realtime
    monthly_access: Mapped[int | None] = mapped_column(Integer)
    storage_gb: Mapped[int | None] = mapped_column(Integer, default=0)
    has_image_video: Mapped[bool] = mapped_column(Boolean, default=False)
    has_ai: Mapped[bool] = mapped_column(Boolean, default=False)
    has_ocr: Mapped[bool] = mapped_column(Boolean, default=False)
    has_rag: Mapped[bool] = mapped_column(Boolean, default=False)
    has_notification: Mapped[bool] = mapped_column(Boolean, default=False)
    has_personal_data: Mapped[bool] = mapped_column(Boolean, default=False)
    is_static: Mapped[bool] = mapped_column(Boolean, default=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    recommended_cloud: Mapped[str | None] = mapped_column(Text)
    comparison_result: Mapped[str | None] = mapped_column(Text)  # JSON
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
