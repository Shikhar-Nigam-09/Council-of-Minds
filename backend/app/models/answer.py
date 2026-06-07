import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, ForeignKey, Integer, DateTime, Text, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

class FinalAnswer(Base):
    __tablename__ = "final_answers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    question_id: Mapped[str] = mapped_column(
        String(36), 
        ForeignKey("questions.id", ondelete="CASCADE"), 
        nullable=False, 
        index=True
    )
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    dominant_perspective: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    weights_applied_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON weights applied
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

    # Relationships
    question: Mapped["Question"] = relationship("Question", back_populates="final_answer")
    confidence_score: Mapped[Optional["ConfidenceScore"]] = relationship(
        "ConfidenceScore",
        back_populates="final_answer",
        cascade="all, delete-orphan",
        uselist=False,
        foreign_keys="ConfidenceScore.final_answer_id"
    )


class ConfidenceScore(Base):
    __tablename__ = "confidence_scores"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    question_id: Mapped[str] = mapped_column(
        String(36), 
        ForeignKey("questions.id", ondelete="CASCADE"), 
        nullable=False, 
        index=True
    )
    final_answer_id: Mapped[str] = mapped_column(
        String(36), 
        ForeignKey("final_answers.id", ondelete="CASCADE"), 
        nullable=False
    )
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)  # 0-100
    retrieval_quality: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    agent_agreement: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    evidence_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    evidence_count_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    risk_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # "low"|"medium"|"high"
    challenger_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # Full ChallengerOutput as JSON
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

    # Relationships
    question: Mapped["Question"] = relationship("Question", back_populates="confidence_score")
    final_answer: Mapped["FinalAnswer"] = relationship("FinalAnswer", back_populates="confidence_score")
