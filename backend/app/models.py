from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Literal

class Doc(BaseModel):
    id: str = Field(..., description="Stable unique document ID")
    text: str
    metadata: Optional[Dict] = None

class IngestRequest(BaseModel):
    docs: List[Doc]

class UpdateRequest(BaseModel):
    docs: List[Doc]

class QueryRequest(BaseModel):
    query: str
    k: int = 3
    where: Optional[Dict] = None
    strategy: Optional[Literal["similarity", "mmr", "filter", "hybrid", "rerank"]] = "similarity"
    updated_after: Optional[str] = None  # ISO date string, used by filter

class QueryResult(BaseModel):
    id: str
    text: str
    score: float
    metadata: Optional[Dict] = None

class AskResponse(BaseModel):
    ok: bool = True
    answer: str = ""
    sources: List[Dict] = []
