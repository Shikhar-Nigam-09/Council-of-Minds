from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator

class AskQuestionRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    weights: Dict[str, int]
    session_id: Optional[str] = None

    @field_validator("weights")
    @classmethod
    def validate_weights(cls, v: Dict[str, int]) -> Dict[str, int]:
        required_agents = {"logical", "rational", "practical", "spiritual", "skeptical"}
        if set(v.keys()) != required_agents:
            raise ValueError(f"Weights must contain values for exactly these agents: {required_agents}")
        
        for agent, weight in v.items():
            if weight < 0:
                raise ValueError(f"Weight for {agent} cannot be negative")
        
        if sum(v.values()) != 100:
            raise ValueError("The sum of all agent weights must equal exactly 100")
        
        return v

class FinalAnswerResponse(BaseModel):
    text: str
    dominant_perspective: Optional[str] = None

class ConfidenceResponse(BaseModel):
    score: int
    label: str
    retrieval_quality: float
    agent_agreement_score: float
    evidence_count: int

class AgentOutputResponse(BaseModel):
    agent_name: str
    perspective: str
    key_points: List[str]
    agreement_signal: str
    self_confidence: Optional[float] = None

class ChallengerResponse(BaseModel):
    assumptions: List[str]
    missing_info: List[str]
    alternative_views: List[str]
    risk_level: str
    challenger_note: str

class SourceResponse(BaseModel):
    document_name: str
    chunk_text: str
    relevance_score: float

class AskQuestionResponse(BaseModel):
    question_id: str
    question: str
    final_answer: FinalAnswerResponse
    confidence: ConfidenceResponse
    agent_outputs: List[AgentOutputResponse]
    challenger: ChallengerResponse
    sources: List[SourceResponse]
    weights_used: Dict[str, int]
    processing_ms: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class QuestionHistoryItem(BaseModel):
    question_id: str
    question_text: str
    confidence_score: int
    created_at: datetime
    weights: Dict[str, int]

    model_config = ConfigDict(from_attributes=True)

class QuestionHistoryResponse(BaseModel):
    questions: List[QuestionHistoryItem]
    total: int
    page: int
    limit: int
