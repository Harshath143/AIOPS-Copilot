# app/models.py
from pydantic import BaseModel
from typing import Any, List, Dict, Optional

class AskRequest(BaseModel):
    query: str

class CoachResult(BaseModel):
    steps: List[str]
    text: str

class AskResponse(BaseModel):
    answer: str
    citations: List[Dict[str, Any]]
    z_info: Dict[str, Any]
    coach_triggered: bool
    coach_result: Optional[CoachResult] = None

class HealthResponse(BaseModel):
    status: str
    corpus_size: int
