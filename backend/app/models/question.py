import uuid
from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import String, ForeignKey, Integer, DateTime, Text, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

class Question(Base):
    __tablename__ = "questions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(
        String(36), 
        ForeignKey("users.id", ondelete="CASCADE"), 
        nullable=False, 
        index=True
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    weights_json: Mapped[str] = mapped_column(Text, nullable=False)  # JSON: {"logical":40,"rational":20,...}
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    processing_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="questions")
    agent_outputs: Mapped[List["AgentOutput"]] = relationship(
        "AgentOutput", 
        back_populates="question", 
        cascade="all, delete-orphan"
    )
    final_answer: Mapped[Optional["FinalAnswer"]] = relationship(
        "FinalAnswer", 
        back_populates="question", 
        cascade="all, delete-orphan",
        uselist=False
    )
    confidence_score: Mapped[Optional["ConfidenceScore"]] = relationship(
        "ConfidenceScore", 
        back_populates="question", 
        cascade="all, delete-orphan",
        uselist=False
    )


class AgentOutput(Base):
    __tablename__ = "agent_outputs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    question_id: Mapped[str] = mapped_column(
        String(36), 
        ForeignKey("questions.id", ondelete="CASCADE"), 
        nullable=False, 
        index=True
    )
    agent_name: Mapped[str] = mapped_column(String(50), nullable=False)  # "logical"|"rational"|"practical"|"spiritual"|"skeptical"
    perspective_text: Mapped[str] = mapped_column(Text, nullable=False)
    key_points_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON array
    self_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    agreement_signal: Mapped[str] = mapped_column(String(20), nullable=False)  # "agree"|"partial"|"disagree"
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

    # Relationships
    question: Mapped["Question"] = relationship("Question", back_populates="agent_outputs")
