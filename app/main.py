import json
import os
import traceback
import re
from datetime import datetime
from typing import Optional, List, Dict
from fastapi import FastAPI, File, UploadFile, HTTPException, Form, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, DateTime, func, inspect, text
from sqlalchemy.orm import Session
from database.model_all import (
    Company, Partner, Office, Contact, User,
    Candidate, JobDescription, JDResumeMatch, ResumeUpload, Resume_Storage
)
# Backward compatibility aliases for legacy code in main.py
Customer = Company
CustomerOffice = Office
CustomerContact = Contact
PartnerOffice = Office
PartnerContact = Contact
OldCustomer = Company

from database.models.db import SessionLocal, init_db, get_db, Base, engine
from src.calculate_skill_match import calculate_weighted_score
from src.map import get_state
from app.auth.JWT import (
    encrypt_password,
    decrypt_password,
    create_access_token,
    verify_access_token,
)
from src.parse_resume import extract_resume
from langchain_ollama import OllamaLLM
from src.schema import json_structure
from prompt.structured_prompt import parse_resume_with_llm
from src.export_to_pdf import create_kpmg_template_pdf
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from utils.email_utils import send_email_notification

from dateutil import parser
from datetime import date
def templet(company: str = "KPMG"):
    return company.strip().upper()


llm = OllamaLLM(model="llama3.1", temperature=0.0)
embeddings = SentenceTransformer("all-MiniLM-L6-V2")

from fastapi.responses import JSONResponse, FileResponse, RedirectResponse

app = FastAPI()

@app.get("/")
def read_root():
    # Redirect the root url to the Swagger UI API documentation
    return RedirectResponse(url="/docs")

from app.model_all_routes import router as model_all_router
app.include_router(model_all_router, prefix="/api")
init_db()


def ensure_column_exists(engine, table_name, column_name, sql_type):
    inspector = inspect(engine)
    try:
        columns = inspector.get_columns(table_name)
        if not any(col["name"] == column_name for col in columns):
            with engine.begin() as conn:
                conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {sql_type} NULL"))
            print(f"✅ Added missing column '{column_name}' to '{table_name}'")
    except Exception as e:
        print(f"⚠️ Could not ensure column '{column_name}' exists in '{table_name}': {e}")

class OfficeCreate(BaseModel):
    office_name: Optional[str] = None
    office_type: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    pincode: Optional[str] = None
    address: Optional[str] = None

class ContactCreate(BaseModel):
    salutation: Optional[str] = None
    full_name: Optional[str] = "Unknown Contact"
    designation: Optional[str] = None
    office_email: Optional[str] = None
    personal_email: Optional[str] = None
    email: Optional[str] = None
    std_code: Optional[str] = None
    phone: Optional[str] = None
    department: Optional[str] = None
    mobile_1: Optional[str] = None
    mobile_2: Optional[str] = None
    working_time: Optional[str] = None
    time_zone: Optional[str] = None
    description: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    pincode: Optional[str] = None

class CustomerCreate(BaseModel):
    company_name: Optional[str] = "Unknown Company"
    company_type: Optional[str] = None
    currency: Optional[str] = None
    company_revenue: Optional[str] = None
    pan_number: Optional[str] = None
    gst_number: Optional[str] = None
    website_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    employee_count: Optional[str] = None
    company_industry: Optional[str] = None
    offices: List[OfficeCreate] = []
    contacts: List[ContactCreate] = []

# class OldCustomerCreate(BaseModel):
#     company_name: str
#     industry: Optional[str] = None
#     contact_person: Optional[str] = None
#     email: Optional[str] = None
#     account_manager: Optional[str] = None
#     tier: Optional[str] = None

class PartnerCreate(BaseModel):
    partner_name: str
    currency: Optional[str] = None
    partner_revenue: Optional[str] = None
    partner_employee_count: Optional[str] = None
    company_industry: Optional[str] = None
    email_id_boardcast: Optional[str] = None
    partner_website_url: Optional[str] = None
    partner_linkedin_page_url: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    number_of_recruiter: Optional[str] = None
    number_of_employee: Optional[str] = None
    turnover_last_3_yrs: Optional[str] = None
    turnover_year: Optional[str] = None
    turnover_amount: Optional[str] = None
    top_5_technologies: Optional[str] = None
    fte_applicable: Optional[str] = None
    fte_percentage: Optional[str] = None
    c2h_applicable: Optional[str] = None
    c2h_percentage: Optional[str] = None
    c2c_applicable: Optional[str] = None
    c2c_percentage: Optional[str] = None
    offices: List[OfficeCreate] = []
    contacts: List[ContactCreate] = []
 
@app.on_event("startup")
def startup_event():
    print("🚀 Server starting ...")
    return


# Legacy seeding removed.


selected_company = "KPMG"

UPLOAD_FOLDER = "uploaded_resumes"
JD_FOLDER = "JD"
OUTPUT_FOLDER = "output"
OUTPUT_FILEPATH = os.path.join(OUTPUT_FOLDER, "KPMG_Template.pdf")

os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(JD_FOLDER, exist_ok=True)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# embeddings = SentenceTransformer("all-MiniLM-L6-V2")


class TemplateRequest(BaseModel):
    company: str


class CompanyCreate(BaseModel):
    company_name: str


class ConvertTemplateRequest(BaseModel):
    company: str


class CompanyTemplate(Base):
    __tablename__ = "company_templates"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String(255), unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


def get_user_by_email(email: str, db: Session) -> User:
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def get_current_user(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    try:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Authorization header missing")

        token = authorization.split(" ", 1)[1]
        payload = verify_access_token(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user

@app.post("/api/customers")
def create_customer(
    data: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        new_customer = Customer(
            company_name=data.company_name,
            company_type=data.company_type,
            currency=data.currency,
            company_revenue=data.company_revenue,
            pan_number=data.pan_number,
            gst_number=data.gst_number,
            website_url=data.website_url,
            linkedin_url=data.linkedin_url,
            employee_count=data.employee_count,
            company_industry=data.company_industry,
            user_id=current_user.id
        )
        db.add(new_customer)
        db.flush()

        for office in data.offices:
            db.add(CustomerOffice(
                customer_id=new_customer.id,
                company_name=data.company_name,
                **office.dict()
            ))

        for contact in data.contacts:
            db.add(CustomerContact(
                customer_id=new_customer.id,
                customer_name=data.company_name,
                **contact.dict()
            ))

        db.commit()
        db.refresh(new_customer)
        return {"status": "success", "customer_id": new_customer.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/customers/{customer_id}/offices")
def add_office_to_customer(
    customer_id: int,
    office: OfficeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        new_office = CustomerOffice(
            customer_id=customer_id,
            company_name=customer.company_name,
            **office.dict()
        )
        db.add(new_office)
        db.commit()
        db.refresh(new_office)
        return {"status": "success", "office_id": new_office.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/customers/{customer_id}/contacts")
def add_contact_to_customer(
    customer_id: int,
    contact: ContactCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        new_contact = CustomerContact(
            customer_id=customer_id,
            customer_name=customer.company_name,
            **contact.dict()
        )
        db.add(new_contact)
        db.commit()
        db.refresh(new_contact)
        return {"status": "success", "contact_id": new_contact.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/customers")
def get_customers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Customer)
    if current_user.role != "admin":
        query = query.filter(Customer.user_id == current_user.id)
    
    customers = query.order_by(Customer.id.desc()).all()
    return {"customers": customers}

@app.post("/api/partners")
def create_partner(
    data: PartnerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        new_partner = Partner(
            partner_name=data.partner_name,
            currency=data.currency,
            partner_revenue=data.partner_revenue,
            partner_employee_count=data.partner_employee_count,
            company_industry=data.company_industry,
            email_id_boardcast=data.email_id_boardcast,
            partner_website_url=data.partner_website_url,
            partner_linkedin_page_url=data.partner_linkedin_page_url,
            gst_number=data.gst_number,
            pan_number=data.pan_number,
            number_of_recruiter=data.number_of_recruiter,
            number_of_employee=data.number_of_employee,
            turnover_last_3_yrs=data.turnover_last_3_yrs,
            turnover_year=data.turnover_year,
            turnover_amount=data.turnover_amount,
            top_5_technologies=data.top_5_technologies,
            fte_applicable=data.fte_applicable,
            fte_percentage=data.fte_percentage,
            c2h_applicable=data.c2h_applicable,
            c2h_percentage=data.c2h_percentage,
            c2c_applicable=data.c2c_applicable,
            c2c_percentage=data.c2c_percentage,
            user_id=current_user.id
        )
        db.add(new_partner)
        db.flush()

        for office in data.offices:
            db.add(PartnerOffice(
                partner_id=new_partner.id,
                partner_name=data.partner_name,
                **office.dict()
            ))

        for contact in data.contacts:
            db.add(PartnerContact(
                partner_id=new_partner.id,
                partner_name=data.partner_name,
                **contact.dict()
            ))

        db.commit()
        db.refresh(new_partner)
        return {"status": "success", "partner_id": new_partner.id}
    except Exception as e:
        db.rollback()
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/partners")
def get_partners(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Partner)
    if current_user.role != "admin":
        query = query.filter(Partner.user_id == current_user.id)
    
    partners = query.order_by(Partner.id.desc()).all()
    return {"partners": partners}

@app.get("/api/industries")
def get_industries(db: Session = Depends(get_db)):
    industries = db.query(CompanyIndustry).all()
    return {"industries": [i.name for i in industries]}

@app.get("/api/autocomplete")
def autocomplete(query: str, db: Session = Depends(get_db)):
    try:
        results = []
        
        # Search & Autocomplete results for frontend
        inds = db.query(CompanyIndustry).filter(CompanyIndustry.name.ilike(f"%{query}%")).limit(5).all()
        for i in inds:
            results.append({"text": i.name, "category": "Industry", "id": i.id})
            
        cnts = db.query(Country).filter(Country.name.ilike(f"%{query}%")).limit(5).all()
        for c in cnts:
            results.append({"text": c.name, "category": "Country"})
            
        # Search States
        sts = db.query(State).filter(State.name.ilike(f"%{query}%")).limit(5).all()
        for s in sts:
            results.append({"text": s.name, "category": "State"})

        # Search Cities
        cts = db.query(City).filter(City.name.ilike(f"%{query}%")).limit(5).all()
        for c in cts:
            results.append({"text": c.name, "category": "City"})

        # Search Companies
        comp = db.query(CompanyMaster).filter(CompanyMaster.name.ilike(f"%{query}%")).limit(5).all()
        for co in comp:
            results.append({"text": co.name, "category": "Company"})

        # Search Timezones
        tzs = db.query(TimeZone).filter(TimeZone.name.ilike(f"%{query}%")).limit(5).all()
        for t in tzs:
            results.append({"text": t.name, "category": "Timezone"})

        # Search Designations
        des = db.query(Designation).filter(Designation.name.ilike(f"%{query}%")).limit(5).all()
        for d in des:
            results.append({"text": d.name, "category": "Designation"})

        # Search Office Types
        ots = db.query(OfficeType).filter(OfficeType.name.ilike(f"%{query}%")).limit(5).all()
        for ot in ots:
            results.append({"text": ot.name, "category": "Office Type"})

        # Search Currencies
        curs = db.query(Currency).filter(Currency.code.ilike(f"%{query}%")).limit(5).all()
        for c in curs:
            results.append({"text": c.code, "category": "Currency"})
            
        return {"suggestions": results}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

def resume_quality_check(jd_score, capture_score, missing_info_percent, structured_resume):
    missing_fields = []
 
    required_fields = [
        "name",
        "primary_skill_set",
        "education",
        "work_experience",
        "project_experience"
    ]
 
    for field in required_fields:
        if not structured_resume.get(field):
            missing_fields.append(field)
 
    completeness = round((len(required_fields) - len(missing_fields)) / len(required_fields) * 100, 2)
 
    # Quality status rules
    if jd_score >= 70 and capture_score >= 80 and completeness >= 80:
        quality_status = "Excellent"
    elif jd_score >= 50 and capture_score >= 70:
        quality_status = "Good"
    elif jd_score >= 30:
        quality_status = "Average"
    else:
        quality_status = "Poor"
 
    return {
        "jd_match_score": jd_score,
        "capture_accuracy": capture_score,
        "missing_information_percent": missing_info_percent,
        "completeness_percent": completeness,
        "missing_fields": missing_fields,
        "quality_status": quality_status
    }

def find_empty_fields(data, parent_key=""):
    empty_fields = []
 
    if isinstance(data, dict):
        for key, value in data.items():
            full_key = f"{parent_key}.{key}" if parent_key else key
 
            if value is None:
                empty_fields.append(full_key)
 
            elif isinstance(value, str) and not value.strip():
                empty_fields.append(full_key)
 
            elif isinstance(value, (list, dict)) and len(value) == 0:
                empty_fields.append(full_key)
 
            else:
                empty_fields.extend(find_empty_fields(value, full_key))
 
    elif isinstance(data, list):
        for i, item in enumerate(data):
            empty_fields.extend(find_empty_fields(item, f"{parent_key}[{i}]"))
 
    return empty_fields

def calculate_skill_match(jd_text, resume_skills):
 
    # Example: extract JD skills (simple split)
    jd_words = jd_text.lower().replace(",", " ").split()
 
    jd_skills = list(set(jd_words))
 
    resume_skills = [skill.lower() for skill in resume_skills]
 
    matched_skills = set(jd_skills) & set(resume_skills)
 
    if len(jd_skills) == 0:
        return 0
 
    score = (len(matched_skills) / len(jd_skills)) * 100
 
    return round(score, 2)


def require_role(required_role: str):
    def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.role != required_role:
            raise HTTPException(status_code=403, detail="Forbidden: Insufficient role")
        return current_user
    return role_checker


def resume_quality_check(jd_score, capture_score, missing_info_percent, structured_resume):
    missing_fields = []

    required_fields = [
        "name",
        "primary_skill_set",
        "education",
        "work_experience",
        "project_experience",
    ]

    for field in required_fields:
        if not structured_resume.get(field):
            missing_fields.append(field)

    completeness = round((len(required_fields) - len(missing_fields)) / len(required_fields) * 100, 2)

    if jd_score >= 70 and capture_score >= 80 and completeness >= 80:
        quality_status = "Excellent"
    elif jd_score >= 50 and capture_score >= 70:
        quality_status = "Good"
    elif jd_score >= 30:
        quality_status = "Average"
    else:
        quality_status = "Poor"

    return {
        "jd_match_score": jd_score,
        "capture_accuracy": capture_score,
        "missing_information_percent": missing_info_percent,
        "completeness_percent": completeness,
        "missing_fields": missing_fields,
        "quality_status": quality_status,
    }


@app.post("/Generate_different_templets")
def templets_generator(
    req: TemplateRequest,
    current_user: User = Depends(get_current_user),
):
    global selected_company
    selected_company = templet(req.company)
    return {"status": "success", "company": selected_company}


def save_candidateto_db(db: Session, resume_text: str, score2: float, current_user: User):
    candidate_prompt = f"""
You are an AI that extracts structured information from a resume.

Return ONLY JSON with these fields:
- name
- position
- experience

If a field is missing, return "Not Found".
Do not return any extra keys.

Example output:
{{
  "name": "John Doe",
  "position": "Data Scientist",
  "experience": "5 years"
}}

Resume:
{resume_text}
"""

    response_text = llm.invoke(candidate_prompt)

    try:
        response = json.loads(response_text)
        if not isinstance(response, dict):
            raise ValueError("LLM did not return a JSON object")
    except Exception:
        print("Invalid JSON from LLM:", response_text)
        response = {"name": "Not Found", "position": "Not Found", "experience": "Not Found"}

    candidate = Candidate(
        candidate_name=response.get("name", "Not Found"),
        position=response.get("position", "Not Found"),
        experience=response.get("experience", "Not Found"),
        score=score2,
        extracted_on=datetime.now(),
        user_id=current_user.id,
    )

    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate

def extract_field_jd(jd_text: str, status=None, active_till_date=None):
    jd_prompt = f"""
        You are an AI that extracts structured information from Job Descriptions.
 
        Return ONLY valid JSON (no explanation, no text outside JSON).
 
        Fields:
        - company_name
        - number_of_openings
        - domain
        - position
        - Employment_Type
        - years_of_experience
        - number_of_resources
        - number_of_openings
        - office_location
        - budget
        - engagement_type
        - duration
        - mode_of_engagement
        - education
        - good_skills
        - additional_skills
 
        Rules:
        - If missing:
        - string → "Not Found"
        - list → []
        - number → null
        
        # Education
        - Extract degree names like Bachelor's, Master's, PhD if present
        - avoid hallucination and ground truth
        - dont add extra information, only add what present in the resume
        - take entire paragraph,sentece. or featch till another section come
        - dont add personal information,languages,address,date of birth,gender,father name,nationality
 
        # Experience
        - Extract years of experience and map it to years_of_experience
        - Example: "3–5 years of experience" → "3–5 years"
 
        # Skills
        - avoid hallucination and ground truth
        - dont add extra information, only add what present in the resume
        - take entire paragraph,sentece. or featch till another section come
 
 
        # Skill classification
        - good_skills = skills from "Required Skills" section
        - additional_skills = only if explicitly mentioned as "preferred" or "nice-to-have"
        - Do NOT duplicate skills between good_skills and additional_skills
        - If none → return []
 
        JSON format:
        {{
        "company_name":"",
        "domain": "",
        "position": "",
        "years_of_experience": "",
        "number_of_resources": null,
        "number_of_openings":"",
        "office_location":"",
        "Employment_Type":"",
        "budget": "",
        "engagement_type": "",
        "duration": "",
        "mode_of_engagement": "",
        "education": [],
        "good_skills": [],
        "additional_skills": []
        }}
 
        Job Description:
        {jd_text}
        """
 
    response = llm.invoke(jd_prompt)
    response_text = response.content if hasattr(response, "content") else str(response)
    response_text = response_text.strip()
   
    if "```" in response_text:
        response_text = response_text.split("```")[-2].strip()
 
    try:
        parsed = json.loads(response_text)
 
        structured_folder = os.path.join(OUTPUT_FOLDER, "JD_structure")
        os.makedirs(structured_folder, exist_ok=True)
 
        file_name = f"jd_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        file_path = os.path.join(structured_folder, file_name)
 
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(parsed, f, indent=4)
 
    except Exception:
        print("❌ LLM returned invalid JSON:", response_text)
 
        parsed = {
            "company_name": "Not Found",
            "domain": "Not Found",
            "position": "Not Found",
            "years_of_experience": "Not Found",
            "number_of_resources": None,
            "budget": "Not Found",
            "engagement_type": "Not Found",
            "duration": "Not Found",
            "mode_of_engagement": "Not Found",
            "timezones": "Not Found",
            "created_at": None,
            "updated_at": None,
            "education": [],
            "good_skills": [],
            "additional_skills": []
        }
 
    return parsed


@app.post("/compare_input_resume_with_jd")
async def compare_output_resume_with_jd(
    file: UploadFile = File(...),
    jd_text: str = Form(...),
    jd_file: Optional[UploadFile] = File(None),
    location: Optional[str] = Form(None),  
    work_mode: Optional[str] = Form(None),
    status: str = Form("Activate"),
    active_till_date: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        final_jd_text = None

        input_filename = file.filename
        ext = os.path.splitext(input_filename)[1].lower()
        if ext not in [".pdf", ".docx"]:
            raise HTTPException(status_code=400, detail="Only PDF and DOCX resume files are allowed")

        if jd_file is not None:
            jd_filename = jd_file.filename or "jd"
            jd_ext = os.path.splitext(jd_filename)[1].lower()

            if jd_ext not in [".pdf", ".docx"]:
                raise HTTPException(status_code=400, detail="JD file must be PDF or DOCX")

            jd_path = os.path.join(JD_FOLDER, jd_filename)
            with open(jd_path, "wb") as f:
                f.write(await jd_file.read())

            jd_text = extract_resume(jd_path)
            if location:
                jd_text+=f"\nLocation: {location}"
            if work_mode:
                jd_text+=f"\nWork Mode: {work_mode}"
        jd_data = extract_field_jd(jd_text, status, active_till_date)
        print("Extracted JD:", jd_data)

        if jd_text:
            final_jd_text = jd_text

        if final_jd_text is None or not final_jd_text.strip():
            raise HTTPException(status_code=400, detail="Please paste JD text or upload a JD file")

        global selected_company
        company_selected = selected_company

        input_file_path = os.path.join(UPLOAD_FOLDER, input_filename)
        with open(input_file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        print("Extracting the resume .pdf / .docx file...")
        resume_text = extract_resume(input_file_path)

        resume_embedding = embeddings.encode([resume_text])
        jd_embedding = embeddings.encode([final_jd_text])
        score = cosine_similarity(resume_embedding, jd_embedding)[0][0]
        similarity = round(float(score) * 100, 2)

        if similarity >= 50:
            print(f"Resume matches JD successfully by {similarity}%")

            json_schema = json_structure()
            print("Converting structured Resume...")
            structured = parse_resume_with_llm(resume_text, llm, json_schema)
            resume_skills = []
            for skill in structured.get("skills", []):
                # split multi-word skills separated by commas
                terms = skill.split(",")
                resume_skills.extend([t.strip().lower() for t in terms])
            # Extract experience text
            resume_experience_text = ""
            for exp in structured.get("professional_summary", {}).get("experience", []):
                resume_experience_text += exp.get("job_role","") + " "
                resume_experience_text += " ".join(exp.get("roles_and_responsibilities", [])) + " "
            resume_sections = {
                "skills": " ".join(resume_skills),
                "experience": resume_experience_text,
                "education": str(structured.get("education", "")),
                "projects": str(structured.get("project_experience", ""))
            }
            skills_match_score = calculate_skill_match(final_jd_text, resume_skills)
            print("Skills Match Score:", skills_match_score)
            # JD sections (simple split from JD text)
            jd_sections = {
                "skills": jd_text,
                "experience": jd_text,
                "education": jd_text,
                "projects": jd_text
            }
 
            section_similarity = {}
 
            for section in resume_sections:
 
                resume_section_text = resume_sections.get(section, "")
                jd_section_text = final_jd_text
 
                if resume_section_text:
 
                    emb1 = embeddings.encode([resume_section_text])
                    emb2 = embeddings.encode([jd_section_text])
 
                    score = cosine_similarity(emb1, emb2)[0][0] * 100
                    section_similarity[section] = round(float(score), 2)
 
                else:
                    section_similarity[section] = 0
 
            print("Section Similarity:", section_similarity)
            skills_score = skills_match_score
            experience_score = section_similarity.get("experience", 0)
            education_score = section_similarity.get("education", 0)
            project_score = section_similarity.get("projects", 0)
 
            location_score = 100 if location and location.lower() in final_jd_text.lower() else 50
 
            extra_bonus = 0
 
            jd_words = final_jd_text.lower().split()
 
            for skill in resume_skills:
                if skill.lower() not in jd_words:
                    extra_bonus += 1
 
            extra_bonus = min(extra_bonus, 5)  # max bonus 5%
 
            missing_sections = find_empty_fields(structured)
            print("Missing Sections:", missing_sections)
        
            print("TYPE OF structured:", type(structured))
            print("VALUE OF structured:", structured)
            if isinstance(structured, list):
                if structured and isinstance(structured[0], dict):
                    structured = structured[0]
                else:
                    raise HTTPException(status_code=500, detail="Structured resume format is invalid")
            structured_json_path = os.path.join(OUTPUT_FOLDER, "structured_resume.json")
            with open(structured_json_path, "w", encoding="utf-8") as f:
                 json.dump(structured, f, indent=4)

            create_kpmg_template_pdf(structured, company_selected)
            final_ats_score = calculate_weighted_score(
                skills_score,
                experience_score,
                education_score,
                project_score,
                location_score,
                extra_bonus
            )
            if not os.path.exists(OUTPUT_FILEPATH):
                raise HTTPException(status_code=500, detail="Output PDF was not generated")

            output_text = extract_resume(OUTPUT_FILEPATH)
            input_embedding = embeddings.encode([resume_text])
            output_embedding = embeddings.encode([output_text])

            score2 = round(float(cosine_similarity(input_embedding, output_embedding)[0][0]) * 100, 2)
            missing_info_percent = round(100 - score2, 2)

            save_candidateto_db(db, resume_text, similarity, current_user)
            notification_status = "Email Not Sent"

            new_resume = ResumeUpload(
                filename=input_filename,
                output_resume=OUTPUT_FILEPATH,
                score=similarity,
                email=notification_status,
                Time=datetime.now(),
                score2=score2,
                # missing_info=str(missing_info_percent),
                user_id=current_user.id,
            )
            db.add(new_resume)
            db.commit()
            db.refresh(new_resume)

            print("=" * 60)
            print("quality check ...")
            print(f"Resume matches JD by {similarity}%")
            print("Compare_input_output_score", f"{score2}%")
            print("Missing_info_percent", f"{missing_info_percent}%")
            print("=" * 60)

            return JSONResponse(
                content={
                    "filename": input_filename,
                    "message": "Resume processed successfully!",
                    "Resume Upload Time is": f"you uploaded resume time is {datetime.now()}",
                    "Score1": f"Resume matches JD by {similarity}%",
                    "Compare_input_output_score": f"{score2}%",
                    "Missing_info_percent": f"{missing_info_percent}%",
                    "final_ats_score": final_ats_score,
                    "Email": "email not sent yet",
                    "template_used": company_selected,
                }
            )

        print(f"Resume not matched JD by {similarity}% so Template is not created")
        return {
            "Similarity_score_percent": f"Resume not matches JD by {similarity}%",
            "message": "Resume not processed successfully",
            "Resume Upload Time is": f"you uploaded resume time is {datetime.now()}",
            "template_used": company_selected,
        }

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/save_final_jd")
def create_jd(
    # company_name: Optional[str] = Form(None),
    # position: Optional[str] = Form(None),
    years_of_experience: Optional[str] = Form(None),
    status: Optional[str] = Form("Activate"),
    active_till_date: Optional[str] = Form(None),

    work_mode: Optional[str] = Form(None),
    employment_type: Optional[str] = Form(None),
    min_budget_lpa: Optional[str] = Form(None),
    max_budget_lpa: Optional[str] = Form(None),
    company_name: Optional[str] = Form(None),
    position: Optional[str] = Form(None),
    location: Optional[str] = Form(None),
    department: Optional[str] = Form(None),
    # employment_type: Optional[str] = Form(None),
    expiry_date: Optional[str] = Form(None),
    # status: Optional[str] = Form(None),
    openings: Optional[str] = Form(None),
    # work_mode: Optional[str] = Form(None),
    budget: Optional[str] = Form(None),
    # years_of_experience: Optional[str] = Form(None),
    education: Optional[str] = Form(None),
    core_skills: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    jd_text: Optional[str] = Form(None),
    jd_file: Optional[UploadFile] = File(None),
):
    parsed_date = None
    if active_till_date:
        try:
            parsed_date = datetime.fromisoformat(active_till_date)
        except:
            parsed_date = None

    job = JobDescription(
        company_name=company_name,
        position=position,
        years_of_experience=years_of_experience,
        jd=jd_text,
        location=location,
        department=department,
        openings=openings,
        budget=budget,
        education=education,
        core_skills=core_skills,
        active_till_date=parsed_date,
        status=status,
        created_time=datetime.now(),
        updated_time=datetime.now(),

        user_id=current_user.id,  # ✅ FIXED

        work_mode=work_mode,
        employment_type=employment_type,
        min_budget_lpa=min_budget_lpa,
        max_budget_lpa=max_budget_lpa
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    return {
        "message": "JD stored successfully",
        "id": job.id
    }
# @app.post("/api/save-final-jd")
# async def handle_save_jd(
#     payload: JDFinalData, 
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user) # This requires the Token!
# ):
#     try:
#         job = save_job_to_db(db, payload, current_user.id)
#         return {"status": "success", "job_id": job.id}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))
    
@app.get("/get_all_jd")
def get_all_jd(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    print("CURRENT USER ID:", current_user.id)
    print("CURRENT USER ROLE:", current_user.role)

    if current_user.role == "admin":
        jd_list = db.query(JobDescription).order_by(JobDescription.id.desc()).all()
        print("ADMIN MODE - TOTAL JDS:", len(jd_list))
    else:
        jd_list = (
            db.query(JobDescription)
            .filter(JobDescription.user_id == current_user.id)
            .order_by(JobDescription.id.desc())
            .all()
        )
        print("USER MODE - TOTAL JDS:", len(jd_list))

    result = []
    for jd in jd_list:
        jd_text = jd.jd or ""
        result.append({
            "id": jd.id,
            "company_name": jd.company_name,
            "position": jd.position,
            "years_of_experience": jd.years_of_experience,
            "jd": jd_text,
            "description": jd_text,
            "jd_description": jd_text,
            "jd_text": jd_text,
            "status": jd.status,
            "active_till_date": jd.active_till_date.strftime("%Y-%m-%d %H:%M:%S") if jd.active_till_date else None,
            "created_time": jd.created_time.strftime("%Y-%m-%d %H:%M:%S") if jd.created_time else None,
            "updated_time": jd.updated_time.strftime("%Y-%m-%d %H:%M:%S") if jd.updated_time else None,
            "work_mode": jd.work_mode,
            "employment_type": jd.employment_type,
            "min_budget_lpa": jd.min_budget_lpa,
            "max_budget_lpa": jd.max_budget_lpa,
        })

    print("RETURNING JDS:", len(result))
    return {"job_descriptions": result}


@app.post("/send_notification")
def send_notification(
    score: float = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if score < 50:
        return {"message": f"Score is below {score}%, so email is not sent"}

    try:
        send_email_notification()

        latest_resume = (
            db.query(ResumeUpload)
            .filter(ResumeUpload.user_id == current_user.id)
            .order_by(ResumeUpload.Time.desc())
            .first()
        )

        if latest_resume:
            latest_resume.email = "Email Sent"
            db.commit()
            db.refresh(latest_resume)

        return {"message": "Email sent successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send email: {str(e)}")


@app.post("/store_the_resume_in_DB")
def store_the_resume_in_DB(
    score: float = Form(...),
    compare_inputandoutput_resume_score: float = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notification_status = "Email Sent" if score >= 50 else "Email Not Sent"
    output_resume_path = OUTPUT_FILEPATH

    new_resume = ResumeUpload(
        filename=file.filename,
        output_resume=output_resume_path,
        score=score,
        email=notification_status,
        Time=datetime.now(),
        score2=compare_inputandoutput_resume_score,
        user_id=current_user.id,
    )

    db.add(new_resume)
    db.commit()
    db.refresh(new_resume)

    return {
        "message": "Resume stored successfully",
        "score": score,
        "input_vs_output_score": compare_inputandoutput_resume_score,
        "email_status": notification_status,
    }


@app.get("/api/candidates")
def get_candidates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == "admin":
        rows = db.query(Candidate).order_by(Candidate.extracted_on.desc()).all()
    else:
        rows = (
            db.query(Candidate)
            .filter(Candidate.user_id == current_user.id)
            .order_by(Candidate.extracted_on.desc())
            .all()
        )

    return [
        {
            "id": r.id,
            "candidate_name": r.candidate_name,
            "experience": r.experience,
            "score": r.score,
            "extracted_on": r.extracted_on,
            "position": r.position,
            "user_id": r.user_id,
        }
        for r in rows
    ]


@app.get("/dashboard")
def get_database(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == "admin":
        rows = db.query(ResumeUpload).order_by(ResumeUpload.Time.desc()).all()
    else:
        rows = (
            db.query(ResumeUpload)
            .filter(ResumeUpload.user_id == current_user.id)
            .order_by(ResumeUpload.Time.desc())
            .all()
        )

    return [
        {
            "Id": r.id,
            "InputResume": r.filename,
            "OutputResume": r.output_resume,
            "JDScore": r.score,
            "OutputScore": r.score2,
            "Email": r.email,
            "Time": r.Time,
        }
        for r in rows
    ]


@app.get("/download_resume")
async def download_resume(current_user: User = Depends(get_current_user)):
    output_file = os.path.join(OUTPUT_FOLDER, "KPMG_Template.pdf")
    if not os.path.exists(output_file):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(
        path=output_file,
        media_type="application/pdf",
        filename=f"{selected_company}_Template.pdf",
    )


@app.get("/view_resume")
async def view_resume(current_user: User = Depends(get_current_user)):
    output_file = os.path.join(OUTPUT_FOLDER, "KPMG_Template.pdf")
    if not os.path.exists(output_file):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path=output_file, media_type="application/pdf")


@app.delete("/delete_resume/{resume_id}")
def delete_resume(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(ResumeUpload).filter(ResumeUpload.id == resume_id)

    if current_user.role != "admin":
        query = query.filter(ResumeUpload.user_id == current_user.id)

    resume = query.first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    db.delete(resume)
    db.commit()
    return {"message": f"Resume with id {resume_id} deleted successfully"}


@app.get("/company_templates")
def get_company_templates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.query(CompanyTemplate).order_by(CompanyTemplate.id.desc()).all()
    return [{"id": r.id, "company_name": r.company_name} for r in rows]


@app.post("/company_templates")
def create_company_template(
    payload: CompanyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    name = (payload.company_name or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="company_name is required")

    existing = (
        db.query(CompanyTemplate)
        .filter(func.lower(CompanyTemplate.company_name) == name.lower())
        .first()
    )
    if existing:
        return {"id": existing.id, "company_name": existing.company_name}

    row = CompanyTemplate(company_name=name)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "company_name": row.company_name}


@app.delete("/company_templates/{template_id}")
def delete_company_template(
    template_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = db.query(CompanyTemplate).filter(CompanyTemplate.id == template_id).first()

    if not row:
        raise HTTPException(status_code=404, detail="Template not found")

    db.delete(row)
    db.commit()

    return {"message": "Template deleted successfully"}


@app.post("/convert_template")
def convert_template(
    req: ConvertTemplateRequest,
    current_user: User = Depends(get_current_user),
):
    company_selected = req.company.upper()
    json_path = "output/structured_resume.json"
    if not os.path.exists(json_path):
        raise HTTPException(status_code=404, detail="Structured JSON not found")

    with open(json_path, "r", encoding="utf-8") as f:
        structured = json.load(f)

    create_kpmg_template_pdf(structured, company_selected)
    return {"message": "Template converted successfully"}


@app.put("/job_descriptions/{jd_id}")
def update_jd(
    jd_id: int,
    company_name: str = Form(...),
    position: str = Form(...),
    years_of_experience: str = Form(...),
    jd_description: Optional[str] = Form(None),
    status: str = Form(...),
    active_till_date: Optional[str] = Form(None),

    work_mode: Optional[str] = Form(None),
    employment_type: Optional[str] = Form(None),
    min_budget_lpa: Optional[str] = Form(None),
    max_budget_lpa: Optional[str] = Form(None),

    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(JobDescription).filter(JobDescription.id == jd_id)

    if current_user.role != "admin":
        query = query.filter(JobDescription.user_id == current_user.id)

    job = query.first()
    if not job:
        raise HTTPException(status_code=404, detail="JobDescription not found")

    job.company_name = company_name
    job.position = position
    job.years_of_experience = years_of_experience
    job.jd = jd_description
    job.status = status

    job.work_mode = work_mode
    job.employment_type = employment_type
    job.min_budget_lpa = min_budget_lpa
    job.max_budget_lpa = max_budget_lpa

    if active_till_date:
        job.active_till_date = datetime.fromisoformat(active_till_date.replace(" ", "T"))
    else:
        job.active_till_date = None

    job.updated_time = datetime.now()
    db.commit()
    db.refresh(job)

    return {"message": "JD updated successfully", "id": job.id}


@app.delete("/delete_jd/{delete_id}")
def delete_jd(
    delete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(JobDescription).filter(JobDescription.id == delete_id)

    if current_user.role != "admin":
        query = query.filter(JobDescription.user_id == current_user.id)

    job = query.first()
    if not job:
        raise HTTPException(status_code=404, detail="JobDescription not found")

    db.delete(job)
    db.commit()
    return {"message": "JD deleted successfully", "deleted_id": delete_id}


@app.post("/signup")
def signup(
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    encrypted_password = encrypt_password(password)

    new_user = User(
        username=username,
        email=email,
        password_hash=encrypted_password,
        is_logged_in=False,
        role="hr",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": f"Account created for {username} with role hr"}


@app.post("/login")
def login(
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email or password not provided")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid email")

    # Try decryption, but fallback to plain text if it fails (migration)
    try:
        stored_password = decrypt_password(user.password_hash)
        if password != stored_password:
            raise HTTPException(status_code=400, detail="Invalid password")
    except Exception:
        if password != user.password_hash:
            raise HTTPException(status_code=400, detail="Invalid password")
        # Auto-encrypt for the future while we're here
        user.password_hash = encrypt_password(password)
        db.commit()

    user.is_logged_in = True

    db.commit()
    db.refresh(user)

    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.role_name if user.role else "user",
        }
    )

    return {
        "message": f"Login successful! Welcome, {user.username}",
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role.role_name if user.role else "user",
            "is_logged_in": user.is_logged_in,
        }
    }


@app.post("/logout")
def logout(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    current_user.is_logged_in = False
    db.commit()
    db.refresh(current_user)

    return {
        "message": f"{current_user.username} has been logged out",
        "is_logged_in": current_user.is_logged_in,
    }


@app.get("/me")
def me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "role": current_user.role,
        "is_logged_in": current_user.is_logged_in,
    }



@app.post("/forget-password")
def forget_password(
    email: Optional[str] = Form(None),
    new_password: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")

    if not new_password:
        raise HTTPException(status_code=400, detail="New password is required")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=400, detail="Email not registered")

    encrypted_password = encrypt_password(new_password)
    user.password_hash = encrypted_password

    db.commit()
    db.refresh(user)

    return {"message": "Password has been successfully updated"}


from app.model_all_routes import get_all_master_data as master_data_impl

@app.get("/master-data")
def get_master_data_compat(db: Session = Depends(get_db)):
    return master_data_impl(db)
@app.get("/admin/dashboard")
def admin_dashboard(current_user: User = Depends(require_role("admin"))):
    return {"message": f"Welcome Admin {current_user.username}"}


@app.post("/admin/update-role")
def update_role(
    user_id: int = Form(...),
    role: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = role
    db.commit()
    db.refresh(user)
    return {"message": f"Role updated to {role} for {user.username}"}


@app.delete("/admin/delete-user/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(user)
    db.commit()
    return {"message": f"{user.username} deleted successfully"}


@app.get("/admin/users")
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    users = db.query(User).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "role": u.role,
            "is_logged_in": u.is_logged_in,
        }
        for u in users
    ]


@app.post("/admin/logout-user")
def admin_logout_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_logged_in = False
    db.commit()
    db.refresh(user)

    return {
        "message": f"{user.username} has been logged out",
        "is_logged_in": user.is_logged_in,
    }


@app.get("/active-users")
def active_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    users = db.query(User).filter(User.is_logged_in == True).all()
    return [
        {
            "username": u.username,
            "role": u.role,
            "isActive": u.is_active,
        }
        for u in users
    ]

# @app.post('/old-customers')
# def old_customers(
#     data:OldCustomerCreate,
#     db:Session = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ):
#     newcustomer = OldCustomer(
#         company_name=data.company_name,
#         Industry=data.industry,
#         ContactPerson=data.contact_person,
#         Email=data.email,
#         AccountManager=data.account_manager,
#         Tier=data.tier,
#         user_id=current_user.id
#     )
#     db.add(newcustomer)
#     db.commit()
#     db.refresh(newcustomer)
#     return {
#         'message':'Old Customers Database Created Successfully'
#     }
 
# @app.get('/old-customers_data')
# def old_customersdata(
#     db:Session = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ):
#     try:
#         query = db.query(OldCustomer)
#         if current_user.role != "admin":
#             query = query.filter(OldCustomer.user_id == current_user.id)
            
#         customer = query.all()
#         result = []
#         for c in customer:
#             result.append({
#                 "id": c.id,
#                 "company_name": c.company_name,
#                 "industry": c.Industry,
#                 "contact_person": c.ContactPerson,
#                 "email": c.Email,
#                 "account_manager": c.AccountManager,
#                 "tier": c.Tier
#             })
#         return result
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))



# =================================================================

def build_prompt(skills_text):
    return f"""
You are an expert AI system for skill taxonomy generation.
 
Task:
Analyze the given technical skills and organize them into a structured multi-dimensional hierarchy.
 
STRICT RULES:
- Output ONLY valid JSON (no explanation, no markdown)
- Use EXACT structure shown below
- Use lowercase for all keys and values
- Remove duplicates
- Only include relevant skills (do not hallucinate)
 
OUTPUT STRUCTURE:
 
{{
  "by_cloud_provider": {{
    "aws": [],
    "azure": [],
    "gcp": [],
    "multi_cloud": []
  }},
  "by_programming_language": {{
    "java": [],
    "python": [],
    "javascript": [],
    "typescript": []
  }},
  "by_framework": {{
    "backend_frameworks": [],
    "frontend_frameworks": [],
    "ml_frameworks": []
  }},
  "by_use_case": {{
    "web_development": [],
    "machine_learning": [],
    "data_storage": [],
    "devops": [],
    "cloud_compute": []
  }},
  "by_deployment_model": {{
    "serverless": [],
    "containers": [],
    "virtual_machines": [],
    "managed_services": []
  }},
  "relationships": {{
    "alternatives": {{
      "cloud_ml_platforms": [],
      "python_frameworks": [],
      "databases": [],
      "container_orchestration": []
    }},
    "complementary": {{
      "modern_web_stack": [],
      "java_enterprise": [],
      "ml_pipeline": [],
      "cloud_native": []
    }}
  }}
}}
 
Input Skills:
{skills_text}
"""
def group_categories(skills_text):
    prompt = build_prompt(skills_text)
 
    response = llm.invoke(prompt)
 
    try:
        response_text = response.content if hasattr(response, "content") else str(response)
 
        # ✅ CLEAN RESPONSE
        response_text = re.sub(r"```json|```", "", response_text).strip()
        response_text = response_text[response_text.find("{"):]
 
        result = json.loads(response_text)
 
        # ✅ SAVE FILE
        folder = os.path.join(OUTPUT_FOLDER, "JD_structure")
        os.makedirs(folder, exist_ok=True)
 
        file_path = os.path.join(folder, "grouped_categories.json")
 
        with open(file_path, "w") as f:
            json.dump(result, f, indent=4)
 
        print("✅ Structured Categories:", result)
 
        return result
 
    except Exception as e:
        print("❌ Parsing failed:", response_text)
        return {"error": "Invalid JSON", "raw": response_text}
 
@app.post("/extract-jd")
async def extract_jd(
    # company: str = Form(None),
    # location: str = Form(None),
    # workmode: str = Form(None),
    # modelofengagement: str = Form(None),
    # Expiry_date: str = Form(None),
    # Status: str = Form(None),
    # skills: str = Form(None),
    # Education: str = Form(None),
    input_text: Optional[str] = Form(None),
    jd_pdf: Optional[UploadFile] = File(None),
    company_name: Optional[str] = Form(None),
    position: Optional[str] = Form(None),
    location: Optional[str] = Form(None),
    department: Optional[str] = Form(None),
    employment_type: Optional[str] = Form(None),
    expiry_date: Optional[str] = Form(None),
    status: Optional[str] = Form(None),
    openings: Optional[str] = Form(None),
    work_mode: Optional[str] = Form(None),
    budget: Optional[str] = Form(None),
    years_of_experience: Optional[str] = Form(None),
    education: Optional[str] = Form(None),
    core_skills: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    print("Running the JD......")
    content = ""
    jd_filename = None

    try:
        if jd_pdf is not None:
            jd_filename = jd_pdf.filename or "jd"
            jd_ext = os.path.splitext(jd_filename)[1].lower()

            if jd_ext not in [".pdf", ".docx", ".txt"]:
                raise HTTPException(status_code=400, detail="Unsupported file format")

            file_bytes = await jd_pdf.read()

            if jd_ext == ".pdf":
                import PyPDF2
                from io import BytesIO
                reader = PyPDF2.PdfReader(BytesIO(file_bytes))
                content = "\n".join([page.extract_text() or "" for page in reader.pages])

            elif jd_ext == ".docx":
                from docx import Document
                from io import BytesIO
                doc = Document(BytesIO(file_bytes))
                content = "\n".join([p.text for p in doc.paragraphs])

            elif jd_ext == ".txt":
                content = file_bytes.decode("utf-8", errors="ignore")

        elif input_text:
            content = input_text.strip()

        else:
            raise HTTPException(status_code=400, detail="Provide either text input or file")

        if not content.strip():
            raise HTTPException(status_code=400, detail="Extracted JD content is empty")
            

        jd_data = extract_field_jd(content)
        grouped_categories=group_categories(content)
        print("Grouped Categories:", grouped_categories)
        correct_loc = ""

        if jd_data.get("office_location", "") != "Not Found":
            correct_loc = jd_data.get("office_location", "")
        else:
            correct_loc = location

        map_location = get_state(location=correct_loc)

        folder = os.path.join(OUTPUT_FOLDER, "JD_structure")
        os.makedirs(folder, exist_ok=True)

        file_path = os.path.join(folder, "jd_output.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(jd_data, f, indent=4, ensure_ascii=False)

        # jd_record = ExtractedJD(
        #     company=jd_data.get("company_name", ""),
        #     office_location=map_location,
        #     work_mode=jd_data.get("mode_of_engagement", ""),
        #     employment_type=jd_data.get("Employment_Type", ""),
        #     expiry_date=Expiry_date,
        #     status=Status,
        #     skills=", ".join(jd_data.get("good_skills", [])) if isinstance(jd_data.get("good_skills"), list) else jd_data.get("good_skills", ""),
        #     education=", ".join(jd_data.get("education", [])) if isinstance(jd_data.get("education"), list) else jd_data.get("education", ""),
        # )

        # db.add(jd_record)
        # db.commit()
        # db.refresh(jd_record)
        # ✅ Step 1: Save raw JD in JobDescription table FIRST
        new_jd = JobDescription(
            jd=content,
            status="UPLOADED",
            created_time=datetime.now(),
            updated_time=datetime.now(),
            work_mode=work_mode,
            employment_type=employment_type,
            user_id=current_user.id,
            company_name=company_name,
            position=position,
            location=location,
            department=department,
            openings=openings,
            budget=budget,
            education=education,
            core_skills=core_skills
        )

        # Parse expiry_date if provided
        if expiry_date:
            try:
                new_jd.active_till_date = parser.parse(expiry_date)
            except Exception:
                pass

        db.add(new_jd)
        db.commit()
        db.refresh(new_jd)

        # ✅ Step 3: Update records with AI-extracted data (jd_data)
        # Use AI data to fill/override if it extracted something meaningful
        if jd_data.get("company_name"):
            new_jd.company_name = jd_data.get("company_name")
        if jd_data.get("position"):
            new_jd.position = jd_data.get("position")
        if jd_data.get("years_of_experience"):
            new_jd.years_of_experience = str(jd_data.get("years_of_experience"))
        
        if jd_data.get("office_location"):
            new_jd.location = jd_data.get("office_location")

        # Budget split
        extracted_budget = jd_data.get("budget", "")
        if extracted_budget:
            new_jd.budget = extracted_budget
            if "-" in str(extracted_budget):
                parts = str(extracted_budget).split("-")
                new_jd.min_budget_lpa = parts[0].strip()
                new_jd.max_budget_lpa = parts[1].strip()
            else:
                new_jd.min_budget_lpa = str(extracted_budget)

        if jd_data.get("mode_of_engagement"):
            new_jd.work_mode = jd_data.get("mode_of_engagement")
        if jd_data.get("Employment_Type"):
            new_jd.employment_type = jd_data.get("Employment_Type")
        
        # Skills and Education from AI
        extracted_skills = jd_data.get("good_skills", [])
        if isinstance(extracted_skills, list) and extracted_skills:
            new_jd.core_skills = ", ".join(extracted_skills)
        elif isinstance(extracted_skills, str) and extracted_skills:
            new_jd.core_skills = extracted_skills

        extracted_edu = jd_data.get("education", [])
        if isinstance(extracted_edu, list) and extracted_edu:
            new_jd.education = ", ".join(extracted_edu)
        elif isinstance(extracted_edu, str) and extracted_edu:
            new_jd.education = extracted_edu

        new_jd.status = "PROCESSED"
        new_jd.updated_time = datetime.now()

        db.commit()
        db.refresh(new_jd)

        return {
            "message": "JD extracted and stored successfully",
            "jd_id": new_jd.id,
            "jd_data": jd_data,
            "file_saved_at": file_path,
            "file_name": jd_filename,
            "source_text": content
        }

    except HTTPException:
        raise
    except Exception as ex:
        raise HTTPException(status_code=500, detail=f"Failed to extract and save JD: {str(ex)}")

# ─────────────────────────────────────────────────────────────
# ADD NEW COMPANY API
# ─────────────────────────────────────────────────────────────

class CompanyCreate(BaseModel):
    company_name: str
    company_type: Optional[str] =Form(None)
    company_industry: Optional[str] = Form(None)
    company_revenue: Optional[str] = Form(None)
    pan: Optional[str] = Form(None)
    gst: Optional[str] = Form(None)
    employee_count: Optional[str] = Form(None)
    url_linkedin: Optional[str] =Form(None)
    currency: Optional[str] = Form(None)
    website: Optional[str] = Form(None)


@app.post("/add-company")
def add_company(
    company_name: str = Form(...),
    company_type: str = Form(None),
    company_industry: str = Form(None),
    company_revenue: str = Form(None),
    pan: str = Form(None),
    gst: str = Form(None),
    employee_count: str = Form(None),
    url_linkedin: str = Form(None),
    currency: str = Form(None),
    website: str = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_company = Company(
        company_name=company_name,
        company_type=company_type,
        company_industry=company_industry,
        company_revenue=company_revenue,
        pan=pan,
        gst=gst,
        employee_count=employee_count,
        url_linkedin=url_linkedin,
        currency=currency,
        website=website,
        user_id=current_user.id
    )

    db.add(new_company)
    db.commit()
    db.refresh(new_company)

    return {"message": "Company added successfully"}

@app.get("/companies")
def get_companies(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        query = db.query(Company)
        if current_user.role != "admin":
            query = query.filter(Company.user_id == current_user.id)
        
        companies = query.all()
        return companies
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ─────────────────────────────────────────────────────────────
# ADD NEW Customer API
# ─────────────────────────────────────────────────────────────

@app.post("/add-customer")
def add_customer(
    customer_name: str = Form(...),
    company_type: str = Form(None),
    industry: str = Form(None),
    currency: str = Form(None),
    revenue: str = Form(None),
    pan: str = Form(None),
    gst: str = Form(None),
    website: str = Form(None),
    linkedin_url: str = Form(None),
    employee_count: str = Form(None),
    email: str = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        new_customer = Customer(
            company_name=customer_name,
            company_type=company_type,
            company_industry=industry,
            currency=currency,
            company_revenue=revenue,
            pan_number=pan,
            gst_number=gst,
            website_url=website,
            linkedin_url=linkedin_url,
            employee_count=employee_count,
            email=email,
            user_id=current_user.id
        )
        db.add(new_customer)
        db.commit()
        db.refresh(new_customer)
        return {"message": "Customer added successfully", "customer_id": new_customer.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/customers")
def get_customers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        query = db.query(Customer)
        if current_user.role != "admin":
            query = query.filter(Customer.user_id == current_user.id)
        
        customers = query.all()
        return customers
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/customer/{customer_id}")
def get_customer(
    customer_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        query = db.query(Customer).filter(Customer.id == customer_id)
        if current_user.role != "admin":
            query = query.filter(Customer.user_id == current_user.id)
            
        customer = query.first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found or access denied")
        
        # Manually constructing dictionary to include relationships
        return {
            "id": customer.id,
            "company_name": customer.company_name,
            "industry": customer.company_industry,
            "currency": customer.currency,
            "website": customer.website_url,
            "email": customer.email,
            "offices": [
                {
                    "id": o.id,
                    "office_name": o.office_name,
                    "office_type": o.office_type,
                    "address": o.address,
                    "city": o.city,
                    "state": o.state,
                    "country": o.country,
                    "pincode": o.pincode
                } for o in customer.offices
            ],
            "contacts": [
                {
                    "id": c.id,
                    "salutation": c.salutation,
                    "name": c.full_name,
                    "designation": c.designation,
                    "email": c.email,
                    "office_email": c.office_email,
                    "personal_email": c.personal_email,
                    "phone": c.phone,
                    "department": c.department,
                    "city": c.city,
                    "country": c.country
                } for c in customer.contacts
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/add-customer-office")
def add_customer_office(
    customer_id: int = Form(...),
    office_name: str = Form(None),
    office_type: str = Form(None),
    address: str = Form(None),
    city: str = Form(None),
    state: str = Form(None),
    country: str = Form(None),
    pincode: str = Form(None),
    db: Session = Depends(get_db)
):
    try:
        new_office = CustomerOffice(
            customer_id=customer_id,
            office_name=office_name,
            office_type=office_type,
            address=address,
            city=city,
            state=state,
            country=country,
            pincode=pincode
        )
        db.add(new_office)
        db.commit()
        db.refresh(new_office)
        return {"message": "Office added successfully", "office_id": new_office.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/add-customer-contact")
def add_customer_contact(
    customer_id: int = Form(...),
    salutation: str = Form(None),
    name: str = Form(...),
    designation: str = Form(None),
    email: str = Form(None),
    office_email: str = Form(None),
    personal_email: str = Form(None),
    phone: str = Form(None),
    std_code: str = Form(None),
    mobile_1: str = Form(None),
    mobile_2: str = Form(None),
    department: str = Form(None),
    working_time: str = Form(None),
    time_zone: str = Form(None),
    description: str = Form(None),
    city: str = Form(None),
    state: str = Form(None),
    country: str = Form(None),
    pincode: str = Form(None),
    db: Session = Depends(get_db)
):
    try:
        new_contact = CustomerContact(
            customer_id=customer_id,
            salutation=salutation,
            full_name=name,
            designation=designation,
            email=email,
            office_email=office_email,
            personal_email=personal_email,
            phone=phone,
            std_code=std_code,
            mobile_1=mobile_1,
            mobile_2=mobile_2,
            department=department,
            working_time=working_time,
            time_zone=time_zone,
            description=description,
            city=city,
            state=state,
            country=country,
            pincode=pincode
        )
        db.add(new_contact)
        db.commit()
        db.refresh(new_contact)
        return {"message": "Contact added successfully", "contact_id": new_contact.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

# ─────────────────────────────────────────────────────────────
# ADD NEW Partner API
# ─────────────────────────────────────────────────────────────

@app.post("/add-partner")
def add_partner(
    partner_name: str = Form(...),
    # office_type: Optional[str] = None,
    industry: Optional[str] = None,
    currency: Optional[str] = None,
    website: Optional[str] = None,
    email: Optional[str] = None,
    revenue: Optional[str] = None,
    employee_count: Optional[str] = None,
    linkedin_url: Optional[str] = None,
    gst_number: Optional[str] = None,
    pan_number: Optional[str] = None,
    number_of_recruiter: Optional[str] = None,
    number_of_employee: Optional[str] = None,
    turnover_last_3_yrs: Optional[str] = None,
    turnover_year: Optional[str] = None,
    turnover_amount: Optional[str] = None,
    top_5_technologies: Optional[str] = None,
    fte_applicable: Optional[str] = None,
    fte_percentage: Optional[str] = None,
    c2h_applicable: Optional[str] = None,
    c2h_percentage: Optional[str] = None,
    c2c_applicable: Optional[str] = None,
    c2c_percentage: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        new_partner = Partner(
            partner_name=partner_name,
            company_industry=industry,
            currency=currency,
            partner_website_url=website,
            email_id_boardcast=email,
            partner_revenue=revenue,
            partner_employee_count=employee_count,
            partner_linkedin_page_url=linkedin_url,
            gst_number=gst_number,
            pan_number=pan_number,
            number_of_recruiter=number_of_recruiter,
            number_of_employee=number_of_employee,
            turnover_last_3_yrs=turnover_last_3_yrs,
            turnover_year=turnover_year,
            turnover_amount=turnover_amount,
            top_5_technologies=top_5_technologies,
            fte_applicable=fte_applicable,
            fte_percentage=fte_percentage,
            c2h_applicable=c2h_applicable,
            c2h_percentage=c2h_percentage,
            c2c_applicable=c2c_applicable,
            c2c_percentage=c2c_percentage,
            user_id=current_user.id
        )
        db.add(new_partner)
        db.commit()
        db.refresh(new_partner)
        return {"message": "Partner added successfully", "partner_id": new_partner.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/update-partner")
def update_partner(
    partner_id: int = Form(...),
    partner_name:  Optional[str] = None,
    industry: Optional[str] = None,
    currency: Optional[str] = None,
    website: Optional[str] = None,
    email: Optional[str] = None,
    revenue: Optional[str] = None,
    employee_count: Optional[str] = None,
    linkedin_url: Optional[str] = None,
    gst_number: Optional[str] = None,
    pan_number: Optional[str] = None,
    number_of_recruiter: Optional[str] = None,
    number_of_employee: Optional[str] = None,
    turnover_last_3_yrs: Optional[str] = None,
    turnover_year: Optional[str] = None,
    turnover_amount: Optional[str] = None,
    top_5_technologies: Optional[str] = None,
    fte_applicable: Optional[str] = None,
    fte_percentage: Optional[str] = None,
    c2h_applicable: Optional[str] = None,
    c2h_percentage: Optional[str] = None,
    c2c_applicable: Optional[str] = None,
    c2c_percentage: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        partner = db.query(Partner).filter(Partner.id == partner_id).first()
        if not partner:
            raise HTTPException(status_code=404, detail="Partner not found")
        
        if current_user.role != "admin" and partner.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to update this partner")

        if partner_name: partner.partner_name = partner_name
        if industry: partner.company_industry = industry
        if currency: partner.currency = currency
        if website: partner.partner_website_url = website
        if email: partner.email_id_boardcast = email
        if revenue: partner.partner_revenue = revenue
        if employee_count: partner.partner_employee_count = employee_count
        if linkedin_url: partner.partner_linkedin_page_url = linkedin_url
        if gst_number: partner.gst_number = gst_number
        if pan_number: partner.pan_number = pan_number
        if number_of_recruiter: partner.number_of_recruiter = number_of_recruiter
        if number_of_employee: partner.number_of_employee = number_of_employee
        if turnover_last_3_yrs: partner.turnover_last_3_yrs = turnover_last_3_yrs
        if turnover_year: partner.turnover_year = turnover_year
        if turnover_amount: partner.turnover_amount = turnover_amount
        if top_5_technologies: partner.top_5_technologies = top_5_technologies
        if fte_applicable: partner.fte_applicable = fte_applicable
        if fte_percentage: partner.fte_percentage = fte_percentage
        if c2h_applicable: partner.c2h_applicable = c2h_applicable
        if c2h_percentage: partner.c2h_percentage = c2h_percentage
        if c2c_applicable: partner.c2c_applicable = c2c_applicable
        if c2c_percentage: partner.c2c_percentage = c2c_percentage

        db.commit()
        return {"message": "Partner updated successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/partners")
def get_partners(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        query = db.query(Partner)
        if current_user.role != "admin":
            query = query.filter(Partner.user_id == current_user.id)
        
        partners = query.all()
        return partners
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/partner/{partner_id}")
def get_partner(
    partner_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        query = db.query(Partner).filter(Partner.id == partner_id)
        if current_user.role != "admin":
            query = query.filter(Partner.user_id == current_user.id)
            
        partner = query.first()
        if not partner:
            raise HTTPException(status_code=404, detail="Partner not found or access denied")
        
        return {
            "id": partner.id,
            "partner_name": partner.partner_name,
            "industry": partner.company_industry,
            "currency": partner.currency,
            "website": partner.partner_website_url,
            "email": partner.email_id_boardcast,
            "revenue": partner.partner_revenue,
            "employee_count": partner.partner_employee_count,
            "linkedin_url": partner.partner_linkedin_page_url,
            "gst_number": partner.gst_number,
            "pan_number": partner.pan_number,
            "number_of_recruiter": partner.number_of_recruiter,
            "number_of_employee": partner.number_of_employee,
            "turnover_last_3_yrs": partner.turnover_last_3_yrs,
            "turnover_year": partner.turnover_year,
            "turnover_amount": partner.turnover_amount,
            "top_5_technologies": partner.top_5_technologies,
            "fte_applicable": partner.fte_applicable,
            "fte_percentage": partner.fte_percentage,
            "c2h_applicable": partner.c2h_applicable,
            "c2h_percentage": partner.c2h_percentage,
            "c2c_applicable": partner.c2c_applicable,
            "c2c_percentage": partner.c2c_percentage,
            "offices": [
                {
                    "id": o.id,
                    "office_name": o.office_name,
                    "office_type": o.office_type,
                    "address": o.address,
                    "city": o.city,
                    "state": o.state,
                    "country": o.country,
                    "pincode": o.pincode
                } for o in partner.offices
            ],
            "contacts": [
                {
                    "id": c.id,
                    "salutation": c.salutation,
                    "name": c.full_name,
                    "designation": c.designation,
                    "email": c.email,
                    "office_email": c.office_email,
                    "personal_email": c.personal_email,
                    "phone": c.phone,
                    "department": c.department,
                    "city": c.city,
                    "country": c.country
                } for c in partner.contacts
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/add-partner-office")
def add_partner_office(
    partner_id: int = Form(...),
    office_name: str = Form(None),
    office_type: str = Form(None),
    address: str = Form(None),
    city: str = Form(None),
    state: str = Form(None),
    country: str = Form(None),
    pincode: str = Form(None),
    db: Session = Depends(get_db)
):
    try:
        new_office = PartnerOffice(
            partner_id=partner_id,
            office_name=office_name,
            office_type=office_type,
            address=address,
            city=city,
            state=state,
            country=country,
            pincode=pincode
        )
        db.add(new_office)
        db.commit()
        db.refresh(new_office)
        return {"message": "Office added successfully", "office_id": new_office.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/add-partner-contact")
def add_partner_contact(
    partner_id: int = Form(...),
    salutation: str = Form(None),
    name: str = Form(...),
    designation: str = Form(None),
    email: str = Form(None),
    office_email: str = Form(None),
    personal_email: str = Form(None),
    phone: str = Form(None),
    std_code: str = Form(None),
    mobile_1: str = Form(None),
    mobile_2: str = Form(None),
    department: str = Form(None),
    working_time: str = Form(None),
    time_zone: str = Form(None),
    description: str = Form(None),
    city: str = Form(None),
    state: str = Form(None),
    country: str = Form(None),
    pincode: str = Form(None),
    db: Session = Depends(get_db)
):
    try:
        new_contact = PartnerContact(
            partner_id=partner_id,
            salutation=salutation,
            full_name=name,
            designation=designation,
            email=email,
            office_email=office_email,
            personal_email=personal_email,
            phone=phone,
            std_code=std_code,
            mobile_1=mobile_1,
            mobile_2=mobile_2,
            department=department,
            working_time=working_time,
            time_zone=time_zone,
            description=description,
            city=city,
            state=state,
            country=country,
            pincode=pincode
        )
        db.add(new_contact)
        db.commit()
        db.refresh(new_contact)
        return {"message": "Contact added successfully", "contact_id": new_contact.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

# ======================================================
# JD and Resume Skills Comparison & Storage
# ======================================================

@app.post("/comparing_jd_and_skills")
def comparingJDCV(db: Session = Depends(get_db)):
    jd_filepath = os.path.join(OUTPUT_FOLDER, "JD_structure/jd_output.json")
    resume_filepath = os.path.join(OUTPUT_FOLDER, "resume_output.json")
 
    with open(jd_filepath, "r", encoding="utf-8") as f:
        jd = json.load(f)
 
    with open(resume_filepath, "r", encoding="utf-8") as f:
        all_resumes = json.load(f)
 
    final_results = {}
 
    for resume_id, cv in all_resumes.items():
   
        # ----------------------------
        # Flatten CV skills
        # ----------------------------
        SYNONYMS = {
            "core java": "java",
            "selenium web driver": "selenium",
            "api testing using postman": "postman"
        }
 
        flat_resume_skills = []
        for group in cv.get("skills", []):
            if ":" in group:
                _, skills_str = group.split(":", 1)
            else:
                skills_str = group
 
            skills_list = [s.strip().lower() for s in skills_str.split(",")]
            normalized = [SYNONYMS.get(s, s) for s in skills_list]
            flat_resume_skills.extend(normalized)
 
        flat_resume_skills = list(set(flat_resume_skills))
 
        # ----------------------------
        # Normalize JD skills
        # ----------------------------
        jd_skills = jd.get("good_skills", []) + jd.get("additional_skills", [])
        normalized_jd_skills = []
 
        for skill in jd_skills:
            skill = clean_skill(skill)
            skill = re.sub(r"\band\b", "", skill)
 
            parts = [s.strip() for s in skill.split(",") if s.strip()]
       
            for p in parts:
                normalized_jd_skills.extend(split_skills(p))
 
        normalized_jd_skills = list(set(normalized_jd_skills))
 
        # ----------------------------
        # Skill Matching
        # ----------------------------
        results = []
 
        for skill in normalized_jd_skills:
            matched = any(skill in s or s in skill for s in flat_resume_skills)
   
            results.append({
                "skill": skill,
                "matched": matched
            })
 
        # ----------------------------
        # Category Detection
        # ----------------------------
        skill_categories = detect_all_categories(normalized_jd_skills)
 
        category_data = {}
 
        for r in results:
            skill = r["skill"]
            matched = r["matched"]
            category = skill_categories.get(skill, "Other")
 
            if category not in category_data:
                category_data[category] = {
                    "total": 0,
                    "matched": 0,
                    "matched_skills": [],
                    "missing_skills": []
                }
 
            category_data[category]["total"] += 1
 
            if matched:
                category_data[category]["matched"] += 1
                category_data[category]["matched_skills"].append(skill)
            else:
                category_data[category]["missing_skills"].append(skill)
 
        # ----------------------------
        # Category Summary
        # ----------------------------
        category_summary = {}
 
        for cat, data in category_data.items():
            if not data["matched_skills"]:
                continue  
 
            total = data["total"]
            matched = data["matched"]
 
            pct = (matched / total) * 100 if total > 0 else 0
            score = round(pct, 2)
 
            if pct >= 80:
                level = "Excellent"
            elif pct >= 60:
                level = "Good"
            elif pct >= 40:
                level = "Moderate"
            else:
                level = "Weak"
 
            category_summary[cat] = {
                "level": level,
                "score": score,
                "matched": data["matched_skills"],
                "missing": data["missing_skills"]
            }
 
        # ----------------------------
        # Education Matching
        # ----------------------------
        jd_education = [e.lower() for e in jd.get("education", [])]
        cv_education = [e.lower() for e in cv.get("education", [])]
 
        matched_edu = [e for e in jd_education if any(e in c or c in e for c in cv_education)]
        missing_edu = [e for e in jd_education if e not in matched_edu]
 
        if jd_education:
            edu_score = (len(matched_edu) / len(jd_education)) * 100
        else:
            edu_score = 0
 
        edu_score = round(edu_score, 2)
 
        if edu_score >= 80:
            edu_level = "Excellent"
        elif edu_score >= 60:
            edu_level = "Good"
        elif edu_score >= 40:
            edu_level = "Moderate"
        else:
            edu_level = "Weak"
 
        category_summary["Education"] = {
            "level": edu_level,
            "score": edu_score,
            "matched": matched_edu,
            "missing": missing_edu,
            "reason": f"JD requires {jd.get('education')} vs CV has {cv.get('education')}"
        }
 
        # ----------------------------
        # Role Matching
        # ----------------------------
        jd_role = jd.get("position", "").lower()
        cv_roles = cv.get("position", [])
 
        if isinstance(cv_roles, str):
            cv_roles = [cv_roles]
 
        role_score = 0
 
        for role in cv_roles:
            role = role.lower()
            if jd_role == role:
                role_score = 100
            elif any(word in role for word in jd_role.split()):
                role_score = max(role_score, 50)
            else:
                role_score = max(role_score, 20)
 
        role_level = "Excellent" if role_score >= 80 else "Moderate" if role_score >= 50 else "Weak"
 
        category_summary["Role / Position"] = {
            "level": role_level,
            "score": role_score,
            "reason": f"JD role '{jd.get('position')}' vs CV role '{cv.get('position')}'"
        }
 
        # ----------------------------
        # Experience Matching
        # ----------------------------
        jd_min, _ = parse_experience(jd.get("years_of_experience", ""))
        _, cv_max = parse_experience(cv.get("years_of_experience", ""))
 
        if cv_max >= jd_min:
            exp_score = 100
        elif cv_max >= 0.7 * jd_min:
            exp_score = 60
        else:
            exp_score = 30
 
        exp_level = "Excellent" if exp_score >= 80 else "Moderate" if exp_score >= 50 else "Weak"
 
        category_summary["Experience"] = {
            "level": exp_level,
            "score": exp_score,
            "reason": f"JD requires {jd.get('years_of_experience')} vs CV has {cv.get('years_of_experience')}"
        }
 
        # ----------------------------
        # Overall Score
        # ----------------------------
        scores = [v["score"] for v in category_summary.values() if "score" in v]
        overall_score = round(sum(scores) / len(scores), 2) if scores else 0
 
        # ✅ UPDATED FILTER LOGIC (ONLY CHANGE)
        total_matched_skills = 0
 
        for cat, data in category_summary.items():
            if cat not in ["Education", "Role / Position", "Experience"]:
                total_matched_skills += len(data["matched"])
 
        if total_matched_skills >= 1:
            final_results[resume_id] = {
                "overall_score": overall_score,
                "category_summary": category_summary
            }
            
            # ✅ STORE THE COMPARISON INTO THE DATABASE FOR EACH RESUME
            try:
                new_match = JDResumeMatch(
                    resume_id=int(resume_id),
                    overall_score=overall_score,
                    category_summary=category_summary
                )
                db.add(new_match)
            except Exception as ex:
                print(f"Failed to save db match for resume {resume_id}: {ex}")
                
    db.commit()
 
    return final_results
 
# ----------------------------
# Experience Parser
# ----------------------------
def parse_experience(exp_str):
    nums = re.findall(r'\d+\.?\d*', str(exp_str))
    if not nums:
        return (0, 0)
 
    nums = [float(n) for n in nums]
 
    if len(nums) == 1:
        return (nums[0], nums[0])
    else:
        return (min(nums), max(nums))
 
 
# ----------------------------
# Category Detection
# ----------------------------
def detect_all_categories(skills):
    categories = {}
 
    for skill in skills:
        s = skill.lower()
 
        if any(k in s for k in ["python", "java", "c++", "javascript"]):
            categories[skill] = "Programming"
 
        elif any(k in s for k in ["react", "angular", "html", "css"]):
            categories[skill] = "Frontend"
 
        elif any(k in s for k in ["node", "express", "rest", "api"]):
            categories[skill] = "Backend"
 
        elif any(k in s for k in ["sql", "mysql", "postgresql"]):
            categories[skill] = "Database"
 
        elif any(k in s for k in ["aws", "azure", "docker", "kubernetes", "ci/cd", "gcp"]):
            categories[skill] = "Cloud / DevOps"
 
        elif any(k in s for k in ["selenium", "testng", "cucumber"]):
            categories[skill] = "Testing"
 
        else:
            categories[skill] = "Other"
 
    return categories
 
def clean_skill(skill: str) -> str:
    skill = skill.lower().strip()
 
    # remove junk words
    skill = re.sub(r"\b(proficiency in|experience with|knowledge of|hands-on)\b", "", skill)
 
    return skill.strip()
 
def split_skills(skill):
    skill = skill.lower()
 
    # special cases
    if "ci/cd" in skill:
        return ["ci/cd pipelines"]
 
    if "javascript/typescript" in skill:
        return ["javascript", "typescript"]
 
    # split by symbols
    parts = re.split(r"[,/()]", skill)
 
    return [p.strip() for p in parts if p.strip()]
 
def parse_date(date_str):
    if not date_str:
        return None
 
    if "present" in date_str.lower():
        return datetime.today()
 
    try:
        return parser.parse(date_str, fuzzy=True)
    except:
        return None
   
 
# ======================================================
@app.post("/upload_resume_DB")
async def save_resume(
    Resume: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from database.resume_storage import Resume_Storage
 
    filename = Resume.filename
    ext = os.path.splitext(filename)[1].lower()
 
    if ext not in [".pdf", ".docx"]:
        return {"error": "Only PDF/DOCX allowed"}
 
    file_bytes = await Resume.read()
 
    resume = Resume_Storage(
        filename=filename,
        file_data=file_bytes,
        user_id=current_user.id
    )
 
    db.add(resume)
    db.commit()
    db.refresh(resume)
 
    return {"message": "Resume stored successfully"}
 
@app.post('/get_resume_DB')
def get_all_resumes(
    file: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from database.resume_storage import Resume_Storage
    JD_Path = os.path.join(OUTPUT_FOLDER,"JD_structure/jd_output.json")
    with open(JD_Path, "r", encoding="utf-8") as f:
        jd = json.load(f)
 
    query = db.query(Resume_Storage)
    if current_user.role != "admin":
        query = query.filter(Resume_Storage.user_id == current_user.id)
        
    resume = query.all()
    results = []
    
    os.makedirs('uploaded_resumes', exist_ok=True)
    
    for r in resume:
        file = r.filename
        file_data = r.file_data
        temp_path = os.path.join('uploaded_resumes',file)
        with open(temp_path,"wb") as f:
            f.write(file_data)
        resume_text = extract_resume(temp_path)
        print(resume_text)
        resume_text = re.sub(r'([A-Za-z]{3,9})\s*\n\s*(\d{4})', r'\1 \2', resume_text)
        resume_text = re.sub(r'(\d{4})\s*\n\s*[-–]\s*\n\s*(\d{4})', r'\1 - \2', resume_text)
        resume_text = re.sub(r'\n+', ' ', resume_text)
        resume_text = resume_text.replace("–", "-").replace("—", "-")
       
        date_ranges = re.findall(
            r'([A-Za-z]{3,9}\s*\d{4}\s*(?:-|to)\s*(?:[A-Za-z]{3,9}\s*\d{4}|present))',
            resume_text,
            re.IGNORECASE
        )
        print("DATE RANGES:", date_ranges)
        durations = []
        for dr in date_ranges:
            parts = re.split(r'(?:-|to)', dr, maxsplit=1)
 
            if len(parts) != 2:
                continue
 
            start_str, end_str = parts[0].strip(), parts[1].strip()
 
            print("START:", start_str, "| END:", end_str)  # DEBUG
 
            start_date = parse_date(start_str)
            end_date = parse_date(end_str)
 
            if start_date and end_date:
                durations.append({
                    "start": start_date.strftime("%b %Y"),
                    "end": "Present" if "present" in end_str.lower()
                    else end_date.strftime("%b %Y")
                })
        
        # NOTE: If durations is unhashable dicts, set-comprehension below might fail.
        try:
            durations = [dict(t) for t in {tuple(d.items()) for d in durations}]
        except:
            pass
        
        durations_sorted = sorted(
            durations,
            key=lambda x: parser.parse(x['start'])
        )
        gaps = []
        for i in range(len(durations_sorted) - 1):
            prev_end = (
                parser.parse(durations_sorted[i]['end'])
                if durations_sorted[i]['end'] != "Present"
                else datetime.today()
            )
 
            next_start = parser.parse(durations_sorted[i + 1]['start'])
 
            gap_months = (
                (next_start.year - prev_end.year) * 12 +
                (next_start.month - prev_end.month)
            )
 
            if gap_months > 1:
                gaps.append({
                    "from": prev_end.strftime("%b %Y"),
                    "to": next_start.strftime("%b %Y"),
                    "months": gap_months
                })
 
        # CAUTION: extract_resume_data must be defined. If standard extract_resume returns text, ensure extract_resume_data is valid in your environment.
        try:
            resume_data = extract_resume_data(resume_text)
        except NameError:
            print("Warning: extract_resume_data not defined globally!")
            resume_data = {}
            
        resume_data['durations'] = durations_sorted
        resume_data['gaps'] = gaps if gaps else "NO Gap is Found!"
        os.makedirs("output", exist_ok=True)
 
        file_path = os.path.join("output", "resume_output.json")
 
        # load existing data if file exists
        if os.path.exists(file_path):
            with open(file_path, "r") as f:
                all_data = json.load(f)
        else:
            all_data = {}
 
        # add new resume with ID
        all_data[r.id] = resume_data
 
        # save back
        with open(file_path, "w") as f:
            json.dump(all_data, f, indent=4)
            
        print("DATE RANGES:", date_ranges)
        # print("TEXT SAMPLE:", resume_text)
        results.append({
            "id": r.id,
            "filename": file
        })
    return results

# ======================================================
# SINGLE RESUME EXTRACTION & KEYWORD PARSING
# ======================================================

def extract_resume_data(resume_text: str) -> dict:
    # Initialize the Ollama model (using the typical default here)
    llm = OllamaLLM(model="llama3.2:3b")
    # Parse resume into structured JSON
    return parse_resume_with_llm(resume_text, llm, json_structure())

@app.post('/extract-resume-keyword')
def extract_resume_keyword(file: UploadFile = File(None)):

    if file is None:
        raise HTTPException(status_code=400, detail="No file provided")

    cvfile = file.filename
    ext = os.path.splitext(cvfile)[1].lower()
 
    if ext not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX resume files are allowed"
        )
 
    UPLOAD_FOLDER = "uploaded_resumes"
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    input_file_path = os.path.join(UPLOAD_FOLDER, cvfile)
 
    with open(input_file_path, "wb") as f:
        f.write(file.file.read())
 
    # ----------------------------
    # EXTRACT TEXT
    # ----------------------------
    resume_text = extract_resume(input_file_path)
 
    # ----------------------------
    # CLEAN TEXT 
    # ----------------------------
    resume_text = re.sub(r'([A-Za-z]{3,9})\s*\n\s*(\d{4})', r'\1 \2', resume_text)
    resume_text = re.sub(r'(\d{4})\s*\n\s*[-–]\s*\n\s*(\d{4})', r'\1 - \2', resume_text)
    resume_text = re.sub(r'\n+', ' ', resume_text)
    resume_text = resume_text.replace("–", "-").replace("—", "-")
 
    # ----------------------------
    # EXTRACT DATE RANGES
    # ----------------------------
    date_ranges = re.findall(
        r'([A-Za-z]{3,9}\s*\d{4}\s*(?:-|to)\s*(?:[A-Za-z]{3,9}\s*\d{4}|present))',
        resume_text,
        re.IGNORECASE
    )
    # print("DATE RANGES:", date_ranges)
 
    durations = []
    for dr in date_ranges:
        parts = re.split(r'(?:-|to)', dr, maxsplit=1)
        if len(parts) != 2: continue
 
        start_str, end_str = parts[0].strip(), parts[1].strip()
        start_date = parse_date(start_str)
        end_date = parse_date(end_str)
 
        if start_date and end_date:
            durations.append({
                "start": start_date.strftime("%b %Y"),
                "end": "Present" if "present" in end_str.lower() else end_date.strftime("%b %Y")
            })
 
    try:
        durations = [dict(t) for t in {tuple(d.items()) for d in durations}]
    except:
        pass
        
    durations_sorted = sorted(durations, key=lambda x: parser.parse(x['start']))
 
    gaps = []
    for i in range(len(durations_sorted) - 1):
        prev_end = (
            parser.parse(durations_sorted[i]['end'])
            if durations_sorted[i]['end'] != "Present"
            else datetime.today()
        )
        next_start = parser.parse(durations_sorted[i + 1]['start'])
        gap_months = ((next_start.year - prev_end.year) * 12 + (next_start.month - prev_end.month))
 
        if gap_months > 1:
            gaps.append({
                "from": prev_end.strftime("%b %Y"),
                "to": next_start.strftime("%b %Y"),
                "months": gap_months
            })
 
    # ----------------------------
    # Extract AI Data Using LLM
    # ----------------------------
    resume_data = extract_resume_data(resume_text)
    resume_data['durations'] = durations_sorted
    resume_data['gaps'] = gaps if gaps else "NO Gap is Found!"
 
    os.makedirs("output", exist_ok=True)
    file_path = os.path.join("output", "resume_output.json")
    with open(file_path, "w") as f:
        json.dump(resume_data, f, indent=4)

    return {"data": resume_data}
