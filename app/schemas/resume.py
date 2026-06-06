from pydantic import BaseModel
from typing import List, Optional

class ResumeUploadResponse(BaseModel):
    filename: str
    status: str
    candidate_id: Optional[int] = None
    message: str

class CandidateBase(BaseModel):
    name: str
    role: Optional[str] = None
    experience_years: float = 0.0
    education: Optional[str] = None
    skills: List[str] = []
    certifications: List[str] = []

class CandidateResponse(CandidateBase):
    id: int
    
    class Config:
        from_attributes = True
