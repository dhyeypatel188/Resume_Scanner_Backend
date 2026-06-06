from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.candidate import Candidate
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm import query_llm

router = APIRouter()

@router.post("/", response_model=ChatResponse)
def handle_chat_query(payload: ChatRequest, db: Session = Depends(get_db)):
    # 1. Fetch all candidates from DB to serve as context for LLM
    candidates = db.query(Candidate).all()
    
    # 2. Convert payload history into simple list of dicts for service
    history_list = [{"sender": msg.sender, "text": msg.text} for msg in payload.history]
    
    # 3. Call LLM to query and return structured response
    result = query_llm(
        message=payload.message,
        history=history_list,
        candidates=candidates
    )
    
    return ChatResponse(
        response_text=result["response_text"],
        filters=result["filters"],
        candidate_ids=result["candidate_ids"]
    )
