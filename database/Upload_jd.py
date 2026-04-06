from fastapi import APIRouter, UploadFile, File, Depends
from sqlalchemy.orm import Session
import datetime

from database.models.db import get_db
from database.model_all import JobDescription
# from database.models.extractjd import extract_jd_data # This might also be missing, checking usage

router = APIRouter()


@router.post("/upload-jd")
async def upload_jd(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        # ✅ Read file content
        content = await file.read()
        text = content.decode("utf-8", errors="ignore")

        # ✅ Step 1: Save raw JD in DB
        new_jd = JobDescription(
            jd=text,
            status="UPLOADED",
            created_time=datetime.datetime.utcnow()
        )

        db.add(new_jd)
        db.commit()
        db.refresh(new_jd)

        jd_id = new_jd.id

        # ✅ Step 2: Extract data
        extracted = extract_jd_data(text)
        # ✅ Step 3: Update DB
        new_jd.company_name = extracted.get("company_name")
        new_jd.position = extracted.get("position")
        new_jd.years_of_experience = extracted.get("years_of_experience")
        new_jd.work_mode = extracted.get("work_mode")
        new_jd.employment_type = extracted.get("employment_type")
        new_jd.min_budget_lpa = extracted.get("min_budget_lpa")
        new_jd.max_budget_lpa = extracted.get("max_budget_lpa")

        new_jd.status = "PROCESSED"
        new_jd.updated_time = datetime.datetime.utcnow()

        db.commit()

        return {
            "message": "JD uploaded and processed successfully",
            "jd_id": jd_id,
            "data": extracted
        }

    except Exception as e:
        return {"error": str(e)}