from pydantic import BaseModel
from typing import List, Optional

class CandidateFilterRequest(BaseModel):
    hard_skills: Optional[List[str]] = None
    domain: Optional[str] = None
    min_experience: Optional[float] = None
    max_experience: Optional[float] = None
    education: Optional[str] = None
    location: Optional[str] = None
    certifications: Optional[List[str]] = None
    
class RankedCandidateResponse(BaseModel):
    id: int
    name: str
    role: str
    experience: float
    education: str
    score: int
    reasoning: str
    matchedSkills: List[str]
    missingSkills: List[str]
