from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
import datetime
from typing import Optional, List
from pydantic import BaseModel

from database.models.db import get_db
from database.model_all import JobDescription, User
from app.auth.JWT import get_current_user # Assumed location based on previous context

router = APIRouter()

# --- SCHEMA FOR FINALIZATION ---
class JDFinalUpdate(BaseModel):
    jd_id: int
    job_title: str
    company: str
    location: Optional[str] = None
    employment_type: str
    status: str
    work_mode: str
    experience_required: str
    education: str
    core_skills: str

# --- ENDPOINTS ---

@router.post("/upload-jd")
async def upload_jd(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        content = await file.read()
        text = content.decode("utf-8", errors="ignore")

        new_jd = JobDescription(
            jd=text,
            status="UPLOADED",
            created_time=datetime.datetime.utcnow(),
            user_id=current_user.id
        )

        db.add(new_jd)
        db.commit()
        db.refresh(new_jd)

        # Basic "Extraction" Mock (Normally called from an AI helper)
        # For now, we just return the JD ID and the raw text
        return {
            "message": "JD uploaded successfully",
            "jd_id": new_jd.id,
            "text": text[:500] # Return preview
        }

    except Exception as e:
        return {"error": str(e)}

@router.post("/finalize-jd")
async def finalize_jd(
    payload: JDFinalUpdate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    job = db.query(JobDescription).filter(JobDescription.id == payload.jd_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="JD not found")

    job.position = payload.job_title
    job.company_name = payload.company
    job.location = payload.location
    job.employment_type = payload.employment_type
    job.status = payload.status
    job.work_mode = payload.work_mode
    job.years_of_experience = payload.experience_required
    job.education = payload.education
    job.jd = payload.core_skills 
    job.updated_time = datetime.datetime.utcnow()
    job.user_id = current_user.id

    db.commit()
    return {"message": "JD finalized and saved successfully", "id": job.id}
