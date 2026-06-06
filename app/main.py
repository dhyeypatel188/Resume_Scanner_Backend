from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import resume, filter, chat
from app.db.database import engine, Base
from app.config import settings
import os

# Create DB tables
Base.metadata.create_all(bind=engine)

# Create uploads directory if not exists
os.makedirs("uploads", exist_ok=True)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(resume.router, prefix=f"{settings.API_V1_STR}/resumes", tags=["Resumes"])
app.include_router(filter.router, prefix=f"{settings.API_V1_STR}/candidates", tags=["Candidates"])
app.include_router(chat.router, prefix=f"{settings.API_V1_STR}/chat", tags=["Chatbot"])

@app.get("/")
def root():
    return {"message": "Welcome to AI Resume Screener API"}
