from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    external_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(200), index=True)
    primary_muscles: Mapped[list[Any]] = mapped_column(JSON, default=list)
    secondary_muscles: Mapped[list[Any]] = mapped_column(JSON, default=list)
    equipment_tokens: Mapped[list[Any]] = mapped_column(JSON, default=list)
    difficulty: Mapped[str] = mapped_column(String(32), default="intermediate")
    mechanics: Mapped[str] = mapped_column(String(32), default="compound")
    force_type: Mapped[str] = mapped_column(String(16), default="push")
    category: Mapped[str] = mapped_column(String(32), default="strength")
    tags: Mapped[list[Any]] = mapped_column(JSON, default=list)
    source: Mapped[str] = mapped_column(String(32), default="kinetic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SplitTemplate(Base):
    __tablename__ = "split_templates"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    template_key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    goal: Mapped[str] = mapped_column(String(64))
    days_per_week: Mapped[int] = mapped_column()
    split_type: Mapped[str] = mapped_column(String(32))
    definition: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_system: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())