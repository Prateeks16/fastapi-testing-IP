from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from services.resume_service import extract_text_from_file
from core.security import get_current_user
from database.connection import get_db
from database.models import Interview, InterviewQuestions, UserRole
from schemas.interview import InterviewCreate, InterviewOut
from core.roles import role_required
from services.question_generator import generate_resume_based_questions
from fastapi import UploadFile, File

import secrets

router = APIRouter(prefix="/interviews", tags=["Interviews"])

@router.post("/", response_model=InterviewOut)
def create_interview(interview: InterviewCreate, db: Session = Depends(get_db), current_user=Depends(role_required(["recruiter"]))):
    token = secrets.token_urlsafe(8)
    new_interview = Interview(
        title=interview.title,
        description=interview.description,
        job_description=interview.job_description,
        created_by=current_user.id,
        link_token=token,
    )
    db.add(new_interview)
    db.commit()
    db.refresh(new_interview)
    return new_interview


@router.get("/{interview_id}", response_model=InterviewOut)
def get_interview(interview_id: int, db: Session = Depends(get_db), current_user=Depends(role_required(["recruiter", "candidate"]))):
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    if current_user.role == "recruiter" and interview.created_by != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed to access this interview")
    
    return interview


@router.get("/token/{link_token}", response_model=InterviewOut)
def get_interview_by_token(link_token: str, db: Session = Depends(get_db), current_user=Depends(role_required(["recruiter", "candidate"]))):
    interview = db.query(Interview).filter(Interview.link_token == link_token).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Invalid token")
    if current_user.role == "recruiter" and interview.created_by != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed to access this interview")
    
    return interview

@router.delete("/{interview_id}")
def delete_interview(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
   
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    if interview.created_by != current_user.id and current_user.userrole != UserRole.recruiter:
        raise HTTPException(status_code=403, detail="Not authorized to delete this interview")
    db.delete(interview)
    db.commit()

    return {"message": f"Interview {interview_id} deleted successfully"}


@router.post("/interviews/{link_token}/upload-resume")
def upload_resume(
    link_token: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    interview = db.query(Interview).filter(Interview.link_token == link_token).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Invalid interview link")

    # ✅ Extract text from resume (PDF/DOCX → plain text)
    resume_text = extract_text_from_file(file)  

    interview.resume_text = resume_text
    db.commit()
    db.refresh(interview)

    # ✅ Call ML service for question generation
    
    questions = generate_resume_based_questions(resume_text)

    for q in questions:
        new_q = InterviewQuestions(
            question_text=q["question_text"],
            category=q["category"],
            difficulty=q["difficulty"],
            interview_id=interview.id,
            created_by=interview.created_by
        )
        db.add(new_q)

    db.commit()
    return {"message": "Resume uploaded & questions generated successfully"}
