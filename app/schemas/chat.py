from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class ChatMessage(BaseModel):
    sender: str  # "user" or "bot"
    text: str


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[ChatMessage]] = []


class ChatResponse(BaseModel):
    response_text: str
    # Use a loose dict so partial filter objects from the heuristic pass validation
    filters: Optional[Dict[str, Any]] = None
    candidate_ids: Optional[List[int]] = []
