from typing import Dict, Optional
from pydantic import BaseModel, ConfigDict, field_validator

class PreferenceResponse(BaseModel):
    default_weights: Dict[str, int]
    theme: str
    font_size: str

    model_config = ConfigDict(from_attributes=True)

class UpdatePreferenceRequest(BaseModel):
    default_weights: Optional[Dict[str, int]] = None
    theme: Optional[str] = None
    font_size: Optional[str] = None

    @field_validator("default_weights")
    @classmethod
    def validate_weights(cls, v: Optional[Dict[str, int]]) -> Optional[Dict[str, int]]:
        if v is None:
            return v
        required_agents = {"logical", "rational", "practical", "spiritual", "skeptical"}
        if set(v.keys()) != required_agents:
            raise ValueError(f"default_weights must contain values for exactly these agents: {required_agents}")
        
        for agent, weight in v.items():
            if weight < 0:
                raise ValueError(f"Weight for {agent} cannot be negative")
        
        if sum(v.values()) != 100:
            raise ValueError("The sum of all default weights must equal exactly 100")
        
        return v
