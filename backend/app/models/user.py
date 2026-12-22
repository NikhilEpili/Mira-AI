import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

ROLE_TRAINER = "trainer"
ROLE_CLIENT = "client"


def new_public_id() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    public_id: Mapped[str] = mapped_column(String(36), unique=True, index=True, default=new_public_id)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(16), default=ROLE_CLIENT)
    trainer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    invite_code: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True, index=True)
    token_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    llm_data_consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    trainer: Mapped["User | None"] = relationship(remote_side="User.id", foreign_keys=[trainer_id])

    fitness_profile: Mapped["FitnessProfile | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    workout_plans: Mapped[list["WorkoutPlan"]] = relationship(
        back_populates="user",
        foreign_keys="WorkoutPlan.user_id",
        cascade="all, delete-orphan",
    )
    coach_messages: Mapped[list["CoachMessage"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    progress_entries: Mapped[list["ProgressEntry"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


from app.models.fitness import CoachMessage, FitnessProfile, ProgressEntry, WorkoutPlan  # noqa: E402
