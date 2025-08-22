# routes/answers.py
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from database.connection import get_db
from database.models import Answers, InterviewSession, InterviewQuestions
from core.roles import role_required
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/answers", tags=["Answers"])

class AnswerIn(BaseModel):
    session_id: int
    question_id: int
    answer_text: str | None = None
    video_path: str  # or video_url if you prefer

@router.post("/")
def submit_answer(
    payload: AnswerIn = Body(...),
    db: Session = Depends(get_db),
    current_user=Depends(role_required(["candidate"])),
):
    sess = db.query(InterviewSession).filter(InterviewSession.id == payload.session_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    if sess.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your session")

    q = db.query(InterviewQuestions).filter(
        InterviewQuestions.id == payload.question_id
    ).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    ans = Answers(
        question_id=payload.question_id,
        session_id=payload.session_id,
        answer_text=payload.answer_text,
        video_path=payload.video_path,
        created_at=datetime.utcnow()
    )
    db.add(ans)
    db.commit()
    db.refresh(ans)

    return {"id": ans.id, "message": "Answer saved"}
