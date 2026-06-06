from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import List
import os

from app.db.database import get_db
from app.models.candidate import Candidate
from app.schemas.resume import ResumeUploadResponse, CandidateResponse
from app.services.pdf_parser import extract_text_from_pdf, extract_candidate_info
from app.services.embeddings import generate_embeddings
from app.services.vector_store import store_candidate_vector

router = APIRouter()

UPLOAD_DIR = "uploads"

@router.post("/upload", response_model=List[ResumeUploadResponse])
async def upload_resumes(files: List[UploadFile] = File(...), db: Session = Depends(get_db)):
    responses = []
    
    for file in files:
        if not file.filename.endswith(".pdf"):
            responses.append(ResumeUploadResponse(
                filename=file.filename, 
                status="failed", 
                message="Only PDF files are supported."
            ))
            continue
            
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        try:
            # Save file
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            # 1. Parse PDF
            text = extract_text_from_pdf(file_path)
            
            # 2. Extract Candidate Info (Real parsing via PyPDF2 and Regex)
            info = extract_candidate_info(text, file.filename)
            
            # 3. Save to DB
            candidate = Candidate(
                name=info["name"],
                role=info["role"],
                experience_years=info["experience_years"],
                education=info["education"],
                skills=info["skills"],
                certifications=info["certifications"],
                file_path=file_path,
                raw_text=text
            )
            db.add(candidate)
            db.commit()
            db.refresh(candidate)
            
            # 4. Generate & Store Embeddings
            vector = generate_embeddings(text)
            store_candidate_vector(candidate.id, vector)
            
            responses.append(ResumeUploadResponse(
                filename=file.filename,
                status="success",
                candidate_id=candidate.id,
                message="Successfully parsed and ingested."
            ))
            
        except Exception as e:
            responses.append(ResumeUploadResponse(
                filename=file.filename,
                status="failed",
                message=str(e)
            ))
            
    return responses

@router.get("/", response_model=List[CandidateResponse])
def list_resumes(db: Session = Depends(get_db)):
    candidates = db.query(Candidate).all()
    return candidates

@router.delete("/{candidate_id}")
def delete_resume(candidate_id: int, db: Session = Depends(get_db)):
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
        
    db.delete(candidate)
    db.commit()
    return {"message": "Candidate deleted"}
