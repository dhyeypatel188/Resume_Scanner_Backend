from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.db.database import get_db
from app.models.candidate import Candidate
from app.schemas.filter import CandidateFilterRequest, RankedCandidateResponse
from app.services.ranker import rank_candidates

router = APIRouter()

@router.post("/search", response_model=List[RankedCandidateResponse])
def search_candidates(filters: CandidateFilterRequest, db: Session = Depends(get_db)):
    # 1. Base Query from Postgres
    query = db.query(Candidate)
    
    # 2. Apply basic DB filters if provided (Mocking full logic)
    if filters.domain:
        # In a real app you might do semantic matching or full-text search here
        pass 
        
    if filters.min_experience is not None:
        query = query.filter(Candidate.experience_years >= filters.min_experience)
    if filters.max_experience is not None:
        query = query.filter(Candidate.experience_years <= filters.max_experience)
        
    candidates = query.all()
    
    # 3. Rank candidates based on all filters (using mock LLM / logic ranker)
    ranked = rank_candidates(candidates, filters.model_dump(exclude_unset=True))
    
    return ranked
