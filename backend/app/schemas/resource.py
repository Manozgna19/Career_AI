import uuid
from typing import Optional, List, Dict, Any

from pydantic import BaseModel


class ResourceOut(BaseModel):
    id: uuid.UUID
    title: str
    description: Optional[str]
    provider: Optional[str]
    url: Optional[str]
    resource_type: str
    difficulty: str
    estimated_hours: float

    class Config:
        from_attributes = True


class RecommendationOut(BaseModel):
    id: uuid.UUID
    resource: ResourceOut
    score: float
    reasons: List[str]
    explanation: str

    class Config:
        from_attributes = True


class RecommendationFeedbackIn(BaseModel):
    feedback: str  # too_difficult | too_easy | not_useful | helpful
