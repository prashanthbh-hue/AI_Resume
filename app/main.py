from decimal import Decimal
import json
import os
import traceback
import re
import numpy as np
import requests
from datetime import datetime
from typing import Optional, List, Dict
from fastapi import FastAPI, File, UploadFile, HTTPException, Form, Depends, Header, Body, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, RedirectResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Column, Integer, String, DateTime, func, inspect, text
from sqlalchemy.orm import Session
from database.model_all import (
    Company, Partner, Office, Contact, User,
    Candidate, JobDescription, JDResumeMatch, ResumeUpload, Resume_Storage,MCandidateSource,
    MOfficeType, MCountry, MState, MCity, MCompany,MUser,CV,JdCandidateMapping,MSkill, PartnerJDPublish,MEducation
)
from src.export_to_pdf import create_kpmg_template_pdf
from openai import OpenAI
from dotenv import  load_dotenv
import os 
load_dotenv()

API_KEY = os.getenv("LLM_API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "openai/gpt-4o-mini")
Embedding_model = os.getenv("EMBEDDING_MODEL","openai/text-embedding-3-large")

client = OpenAI(api_key=API_KEY,base_url="https://openrouter.ai/api/v1")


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
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


from dateutil import parser
from datetime import date
def templet(company: str = "KPMG"):
    return company.strip().upper()

llm = OllamaLLM(model="mistral:latest", temperature=0.0,num_ctx=8192)
embeddings = SentenceTransformer("all-MiniLM-L6-V2")



app = FastAPI()



@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    print(f"❌ Validation Error: {exc.errors()}")
    print(f"❌ Body: {await request.body()}")
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors(), "body": str(await request.body())},
    )

@app.get("/")
def read_root():
    # Redirect the root url to the Swagger UI API documentation
    return RedirectResponse(url="/docs")

from app.model_all_routes import router as model_all_router
app.include_router(model_all_router, prefix="/api")
init_db()

 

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
            # Map names to IDs
            office_data = {
                "idcompany": new_customer.id,
                "office_name": office.office_name,
                "address": office.address,
                "pincode": office.pincode,
                "status_flag": 1
            }
            
            # Look up office type ID
            if office.office_type:
                otype = db.query(MOfficeType).filter(MOfficeType.office_type_name == office.office_type).first()
                if otype:
                    office_data["id_office_type"] = otype.id_office_type
            
            # Look up country ID
            if office.country:
                country = db.query(MCountry).filter(MCountry.country_name == office.country).first()
                if country:
                    office_data["id_country"] = country.id_country
            
            # Look up state ID
            if office.state:
                state = db.query(MState).filter(MState.state_name == office.state).first()
                if state:
                    office_data["id_state"] = state.id_state
            
            # Look up city ID
            if office.city:
                city = db.query(MCity).filter(MCity.city_name == office.city).first()
                if city:
                    office_data["id_city"] = city.id_city
            
            db.add(CustomerOffice(**office_data))

        for contact in data.contacts:
            db.add(CustomerContact(
                customer_id=new_customer.id,
                customer_name=data.company_name,
                **contact.dict()
            ))

        db.commit()
        db.refresh(new_customer)
        return {"status": "success", "customer_id": new_customer.id}
    except HTTPException:
        raise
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
        
        # Map names to IDs
        office_data = {
            "idcompany": customer_id,
            "office_name": office.office_name,
            "address": office.address,
            "pincode": office.pincode,
            "status_flag": 1
        }
        
        # Look up office type ID
        if office.office_type:
            otype = db.query(MOfficeType).filter(MOfficeType.office_type_name == office.office_type).first()
            if otype:
                office_data["id_office_type"] = otype.id_office_type
        
        # Look up country ID
        if office.country:
            country = db.query(MCountry).filter(MCountry.country_name == office.country).first()
            if country:
                office_data["id_country"] = country.id_country
        
        # Look up state ID
        if office.state:
            state = db.query(MState).filter(MState.state_name == office.state).first()
            if state:
                office_data["id_state"] = state.id_state
        
        # Look up city ID
        if office.city:
            city = db.query(MCity).filter(MCity.city_name == office.city).first()
            if city:
                office_data["id_city"] = city.id_city
        
        new_office = CustomerOffice(**office_data)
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
            # Map names to IDs
            office_data = {
                "idpartner": new_partner.id,
                "office_name": office.office_name,
                "address": office.address,
                "pincode": office.pincode,
                "status_flag": 1
            }
            
            # Look up office type ID
            if office.office_type:
                otype = db.query(MOfficeType).filter(MOfficeType.office_type_name == office.office_type).first()
                if otype:
                    office_data["id_office_type"] = otype.id_office_type
            
            # Look up country ID
            if office.country:
                country = db.query(MCountry).filter(MCountry.country_name == office.country).first()
                if country:
                    office_data["id_country"] = country.id_country
            
            # Look up state ID
            if office.state:
                state = db.query(MState).filter(MState.state_name == office.state).first()
                if state:
                    office_data["id_state"] = state.id_state
            
            # Look up city ID
            if office.city:
                city = db.query(MCity).filter(MCity.city_name == office.city).first()
                if city:
                    office_data["id_city"] = city.id_city
            
            db.add(PartnerOffice(**office_data))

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
- experience

If a field is missing, return "Not Found".
Do not return any extra keys.

Example output:
{{
  "name": "John Doe",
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
        response = {"name": "Not Found", "experience": "Not Found"}

    candidate = Candidate(
        candidate_name=response.get("name", "Not Found"),
        experience=response.get("experience", "Not Found"),
        score=score2,
        extracted_on=datetime.now(),
        user_id=current_user.id,
    )

    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate

def extract_field_jd(jd_text, status=None, active_till_date=None):
    prompt = f"""
You are an expert Job Description (JD) information extraction system.

Your task is to extract structured information from a Job Description (JD) text.

Return ONLY valid JSON. Do NOT include explanations, comments, or extra text.

----------------------------------
FIELDS TO EXTRACT
----------------------------------
company_name
job_title
employment_type
years_of_experience
number_of_resources
number_of_openings
location
min_budget_lpa
max_budget_lpa
work_arrangement
education
skills
department

----------------------------------
EXTRACTION RULES
----------------------------------

1. GENERAL:
- Extract accurate and complete information from the JD.
- If a field is missing, return null.
- Do NOT hallucinate or assume values.

2. COMPANY NAME:
- Extract the hiring company name.
- Ignore consultancy/recruiter names unless explicitly stated as the company.

3. JOB TITLE:
- Extract the exact role title.

4. EMPLOYMENT TYPE:
- Examples: Full-time, Contract, Part-time, Internship, Freelance.

5. YEARS OF EXPERIENCE:
- Extract as a string (e.g., "3-5 years", "5+ years").

6. NUMBER OF RESOURCES / OPENINGS:
- Extract numeric values if available.
- If not mentioned, return null.

7. LOCATION:
- Extract city, state, or country.
- If multiple, return as comma-separated string.

8. BUDGET (IMPORTANT):
- Extract salary only if clearly mentioned.
- Convert into LPA (Lakhs Per Annum).
- Example:
  - "10-15 LPA" → min_budget_lpa: 10, max_budget_lpa: 15
  - "$120k" → convert approximately if possible, otherwise null
- If unclear, return null.

9. WORK ARRANGEMENT:
- Remote / Hybrid / Onsite

10. EDUCATION:
- Extract degrees like B.Tech, M.Tech, MBA, etc.

11. SKILLS (VERY IMPORTANT):
- Extract ONLY technical and professional skills.
- DO NOT include soft skills.
- Extract from sections like:
  - "Required Skills"
  - "Technical Skills"
  - "Key Skills"
  - "Responsibilities" (if skills appear)
- Return as a LIST of clean skill names.
- Remove duplicates.

12. DEPARTMENT:
- Examples: Engineering, Data Science, HR, Finance, Marketing.

----------------------------------
STRICT OUTPUT FORMAT
----------------------------------

Return ONLY this JSON structure:

{
  "company_name": "",
  "job_title": "",
  "employment_type": "",
  "years_of_experience": "",
  "number_of_resources": null,
  "number_of_openings": null,
  "location": "",
  "min_budget_lpa": null,
  "max_budget_lpa": null,
  "work_arrangement": "",
  "education": "",
  "skills": [],
  "department": ""
}

----------------------------------
INPUT JD:
----------------------------------
{jd_text}
"""
    response = llm.invoke(prompt)
    try:
        response_text = response.content if hasattr(response, "content") else str(response)
        response_text = re.sub(r"```json|```", "", response_text).strip()
        json_match = re.search(r"\{.*\}", response_text, re.DOTALL)
        if not json_match:
            raise ValueError("No JSON object found in LLM response")
        return json.loads(json_match.group(0))
    except Exception as e:
        print("❌ JSON PARSE ERROR:", e)
        print("===== RAW JD LLM RESPONSE =====")
        print(response_text if "response_text" in locals() else response)
        return None

def extract_field_cv(cv_text: str):
    cv_prompt =f"""
Role: Resume parsing engine

Task:
Extract structured information from the given resume text.

Input:
{cv_text}

Output:
Return ONLY a valid JSON object that strictly matches the schema below:
{{
    "name": "",
    "domain": "",
    "position": "",
    "years_of_experience": "",
    "email": "",
    "phone_number": "",
    "skillset": [],
    "education": [
    {{
        "degree_name": "",
        "year_of_passout": "",
        "cgpa_or_percentage": ""
    }}
],
    "work_preference": "",
    "current_company": ""
}}

Rules:
1. Do NOT include any explanation, markdown, or extra text.
2. Output must be valid JSON only.
3. Do NOT hallucinate or infer missing data.
4. If a field is missing:
   - return "" for string fields
   - return [] for list fields
5. Extract values exactly as present in the resume.

Field guidelines:
- name: Full name of the candidate
- position: Current or most recent job title
- years_of_experience: Total experience (numeric or text)
- email: Valid email address
- phone_number: Contact number
- skillset: List of all explicitly mentioned skills (no duplication, no inference)
- education: List of objects.
  Each object must contain:
    - degree_name (e.g., "B.Tech", "MBA")
    - year_of_passout (e.g., "2020")
    - cgpa_or_percentage (e.g., "8.5 CGPA" or "78%")

If missing:
- use "" for strings
- work_preference: Remote / onsite / hybrid if mentioned
- current_company: Current or most recent company name if mentioned
- domain: Industry/domain if explicitly mentioned (e.g., "healthcare", "finance")
Return only JSON.
"""
    response = client.chat.completions.create(
    model=MODEL_NAME,
    messages=[
        {
            "role": "system",
            "content": "You are a precise CV parsing engine that returns only valid JSON."
        },
        {
            "role": "user",
            "content": cv_prompt
        }
    ],
    temperature=0.0
)

    raw_response = response.choices[0].message.content

    print("===== RAW LLM RESPONSE =====")
    print(raw_response)

    # =========================
    # SAFE JSON EXTRACTION
    # =========================
    json_match = re.search(r"\{[\s\S]*\}", raw_response)

    if not json_match:
        print("No JSON found")
        data = {}
    else:
        try:
            data = json.loads(json_match.group(0))
        except json.JSONDecodeError:
            print("Invalid JSON")
            data = {}

    # =========================
    # NORMALIZATION
    # =========================
    data.setdefault("name", "")
    data.setdefault("position", "")
    data.setdefault("years_of_experience", "")
    data.setdefault("email", "")
    data.setdefault("phone_number", "")
    data.setdefault("skillset", [])
    data.setdefault("education", [])
    data.setdefault("work_preference", "")
    data.setdefault("domain", "")
    data.setdefault("current_company", "")

    return data
    # raw_response = llm.invoke(cv_prompt)

    # print("===== RAW LLM RESPONSE =====")
    # print(raw_response)

    # # Extract JSON safely
    # json_match = re.search(r"\{.*\}", raw_response, re.DOTALL)
    # if not json_match:
    #     return {}

    # try:
    #     data = json.loads(json_match.group(0))
    # except json.JSONDecodeError:
    #     return {}

    # # Normalize missing fields
    # data.setdefault("name", "")
    # data.setdefault("position", "")
    # data.setdefault("years_of_experience", "")
    # data.setdefault("email", "")
    # data.setdefault("phone_number", "")
    # data.setdefault("skillset", [])
    # data.setdefault("education", [])
    # data.setdefault("work_preference", "")
    # data.setdefault("domain", "")
    # return data


@app.post("/Resume_comparing")
async def upload_resume(file: UploadFile = File(...)):

    # ✅ Save uploaded resume
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    file_path = os.path.join(UPLOAD_FOLDER, file.filename)

    with open(file_path, "wb") as f:
        f.write(await file.read())

    print(f"Processing resume: {file.filename}")

    # ✅ Load JD JSON
    jd_path = os.path.join(OUTPUT_FOLDER, "JD_structure/jd_output.json")

    if not os.path.exists(jd_path):
        return {"error": "JD file not found"}

    with open(jd_path, "r", encoding="utf-8") as f:
        jd_data = json.load(f)

    # ✅ Get JD skills
    jd_skills = list(set(
        jd_data.get("good_to_have_skills", []) +
        jd_data.get("additional_skills", [])
    ))

    if not jd_skills:
        return {"error": "No JD skills found"}

    jdskills_embedding = embeddings.encode(jd_skills)

    # ========================
    # Resume Processing
    # ========================
    resume_text = extract_resume(file_path)

    response = parse_resume_with_llm(resume_text, llm, json_structure)

    resume_skills = response.get("skillset", [])
    resume_skills_lowering = [skill.strip().lower() for skill in resume_skills]

    if not resume_skills:
        return {
            "filename": file.filename,
            "error": "No skills extracted"
        }

    resumeskills_embedding = embeddings.encode(resume_skills_lowering)

    similarity_matrix = cosine_similarity(jdskills_embedding, resumeskills_embedding)

    matched_scores = []
    matched_details = {}
    matched_skills = []
    missing_skills = []

    # ========================
    # Matching Logic (UNCHANGED)
    # ========================
    for i, jd_skill in enumerate(jd_skills):
        best_idx = np.argmax(similarity_matrix[i])
        best_score = similarity_matrix[i][best_idx]
        matched_resume_skill = resume_skills[best_idx]

        matched_details[jd_skill] = {
            "matched_with": matched_resume_skill,
            "score": round(float(best_score), 3)
        }

        matched_scores.append(float(best_score))

    for jd_skill, details in matched_details.items():
        if details["score"] >= 0.5:
            matched_skills.append(jd_skill)
        else:
            missing_skills.append(jd_skill)

    total_jd_skills = len(jd_skills)
    total_matched = len(matched_skills)

    final_score = float((sum(matched_scores) / len(matched_scores)) * 100) if matched_scores else 0.0

    response["skillset"] = resume_skills_lowering

    # ✅ Final response (single resume)
    return {
        "filename": file.filename,
        "matching_score": final_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "total_jd_skills": total_jd_skills,
        "total_matched": total_matched,
        "responses": response
    }

@app.post("/save_final_jd")
async def create_jd(
    idm_company: Optional[int] = Form(None),
    id_department: Optional[int] = Form(None),
    id_currency: Optional[int] = Form(None),

    years_of_experience: Optional[str] = Form(None),
    work_mode: Optional[str] = Form(None),
    employment_type: Optional[str] = Form(None),

    min_budget_lpa: Optional[float] = Form(None),
    max_budget_lpa: Optional[float] = Form(None),

    status: Optional[str] = Form("Active"),
    active_till_date: Optional[str] = Form(None),
    education: Optional[str] = Form(None),

    jd_text: Optional[str] = Form(None),
    jd_file: Optional[UploadFile] = File(None),

    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        file_path = None

        # 📄 Handle file upload
        if jd_file:
            filename = f"{datetime.now().timestamp()}_{jd_file.filename}"
            file_path = os.path.join("uploads/jd", filename)

            os.makedirs("uploads/jd", exist_ok=True)

            with open(file_path, "wb") as f:
                f.write(await jd_file.read())

        # 📅 Parse date
        parsed_date = None
        if active_till_date:
            try:
                parsed_date = datetime.fromisoformat(active_till_date)
            except:
                pass

        # 🧠 Create JD
        job = JobDescription(
                idm_company=idm_company,
                id_department=id_department,
                id_currency=id_currency or 1,

                years_of_experience=years_of_experience,
                work_mode=work_mode,
                employment_type=employment_type,

                min_budget_lpa=min_budget_lpa,
                max_budget_lpa=max_budget_lpa,

                jd=jd_text,
                jd_file_path=file_path,

                status=status,
                education=education,
                active_till_date=parsed_date,

                user_id=current_user.id_user,
                created_by=current_user.id_user,
                updated_by=current_user.id_user
        )

        db.add(job)
        db.commit()
        db.refresh(job) 

        return {
            "message": "JD stored successfully",
            "id": job.idjob_description
        }   

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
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
        jd_list = db.query(JobDescription).order_by(JobDescription.idjob_description.desc()).all()
        print("ADMIN MODE - TOTAL JDS:", len(jd_list))
    else:
        jd_list = (
            db.query(JobDescription)
            .filter(JobDescription.user_id == current_user.id)
            .order_by(JobDescription.idjob_description.desc())
            .all()
        )
        print("USER MODE - TOTAL JDS:", len(jd_list))

    result = []
    for jd in jd_list:
        jd_text = jd.jd or ""
        result.append({
            "id": jd.idjob_description,
            "idm_company": jd.idm_company,
            "company_name": jd.m_company.company_name if jd.m_company else "Unknown",
            "years_of_experience": jd.years_of_experience,
            "jd": jd_text,
            "description": jd_text,
            "jd_description": jd_text,
            "jd_text": jd_text,
            "status": jd.status,
            "active_till_date": jd.active_till_date.strftime("%Y-%m-%d %H:%M:%S") if jd.active_till_date else None,
            "created_on": jd.created_on.strftime("%Y-%m-%d %H:%M:%S") if jd.created_on else None,
            "updated_on": jd.updated_on.strftime("%Y-%m-%d %H:%M:%S") if jd.updated_on else None,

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
            "candidate_deus_id": r.candidate_deus_id,
            "email_id": r.email_id,
            "phone_number": r.phone_number,
            "current_company": r.current_company,
            "notice_period_status": r.notice_period_status,
            "notice_period_days": r.notice_period_days,
            "last_working_days": r.last_working_days.isoformat() if r.last_working_days else None,
            "joining_date": r.joining_date.isoformat() if r.joining_date else None,
            "certification_type": r.certification_type,
            "completion_date": r.completion_date.isoformat() if r.completion_date else None,
            "education_marks": r.education_marks,
            "current_location": r.current_location,
            "willing_to_relocate": r.willing_to_relocate,
            "work_type_preference": r.work_type_preference,
            "engagement_type": r.engagement_type,
            "candidate_source": r.candidate_source,
            "domain": r.domain,
            "skillset": r.skillset,
            "total_experience": r.total_experience,
            "relevant_exp": float(r.relevant_exp) if r.relevant_exp else 0,
            "current_ctc": float(r.current_ctc) if r.current_ctc else 0,
            "expected_ctc": float(r.expected_ctc) if r.expected_ctc else 0,
            "notes": r.notes,
            "cv_file_path": r.cv_file_path,
            "experience": r.experience,
            "score": float(r.score) if r.score else 0,
            "extracted_on": r.extracted_on.isoformat() if r.extracted_on else None,
            "user_id": r.user_id,
            "job_description_id": r.job_description_id,
        }
        for r in rows
    ]

@app.put("/api/candidates/{candidate_id}")
def update_candidate(
    candidate_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    # Update fields from payload
    for key, value in payload.items():
        if hasattr(candidate, key):
            # Handle specific type conversions if needed
            if key in ["last_working_days", "joining_date", "completion_date"] and value:
                try:
                    setattr(candidate, key, datetime.fromisoformat(value.replace("Z", "")))
                except:
                    pass
            else:
                setattr(candidate, key, value)
    
    db.commit()
    db.refresh(candidate)
    return {"message": "Candidate updated successfully", "id": candidate.id}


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
    query = db.query(JobDescription).filter(JobDescription.idjob_description == jd_id)

    if current_user.role != "admin":
        query = query.filter(JobDescription.user_id == current_user.id)

    job = query.first()
    if not job:
        raise HTTPException(status_code=404, detail="JobDescription not found")
    
    job.updated_by = current_user.id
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

    job.updated_on = datetime.now()
    db.commit()
    db.refresh(job)

    return {"message": "JD updated successfully", "id": job.idjob_description}


@app.delete("/delete_jd/{delete_id}")
def delete_jd(
    delete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(JobDescription).filter(JobDescription.idjob_description == delete_id)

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
 
def extract_field_jd(jd_text, status=None, active_till_date=None):
    prompt = f"""
You are an expert Job Description (JD) information extraction system.

Your task is to extract structured information from a JD.

Return ONLY valid JSON. No explanations.

----------------------------------
FIELDS TO EXTRACT
----------------------------------
company_name
job_title
employment_type
years_of_experience
number_of_resources
number_of_openings
location
min_budget_lpa
max_budget_lpa
work_arrangement
education
skills
department

----------------------------------
SKILLS EXTRACTION RULE  (MOST IMPORTANT FIX)
----------------------------------

You must extract skills using 3 sources:

1. EXPLICIT SKILLS:
- Skills written directly under sections like:
  "Skills", "Required Skills", "Technical Skills","Required Technical Skills","Required Skills and Experience","Optional (Preferred) Skills","Preferred Skills"

2. IMPLIED SKILLS (IMPORTANT):
- Only extract skills from responsibilities if they are explicitly named tools/technologies/frameworks.
Do NOT convert general actions into skills.
- Every action verb MUST become a skill.
1. HIGHEST PRIORITY SECTION:
- "Required Technical Skills" section MUST be fully extracted.
- Every tool, framework, cloud service, and language in this section MUST appear in skills list.
- DO NOT skip or generalize any item from this section.

2. SECOND PRIORITY:
- Skills mentioned in Required Skills / Experience section.

3. THIRD PRIORITY:
- Responsibilities (only convert into skills if not already present above).

4. STRICT RULE:
- If a skill exists in "Required Technical Skills", it must NEVER be missed or removed.
Examples:
"Build and optimize data pipelines"
→ Data pipeline development
→ Data pipeline optimization

"Handle data migration"
→ Data migration
→ Data integration

"Develop AI applications"
→ AI application development

3. DOMAIN / SYSTEM SKILLS
Only include system-level terms if explicitly written in JD
Do NOT generate or assume architecture or performance terms
Examples:
- scalable systems
- high-throughput pipelines
- low-latency systems
- performance tuning

4. DO NOT MISS:
- tools
- frameworks
- cloud platforms
- databases

5. REMOVE:
- duplicate skills
- full sentences
- soft skills unless critical (communication, leadership only if key role)

----------------------------------
GENERAL RULES
----------------------------------
- If field missing → return null
- Skills must be CLEAN SHORT PHRASES only
- Do NOT copy long sentences
- Do NOT ignore responsibilities section

----------------------------------
OUTPUT FORMAT
----------------------------------

{{
  "company_name": "",
  "job_title": "",
  "employment_type": "",
  "years_of_experience": "",
  "number_of_resources": null,
  "number_of_openings": null,
  "location": "",
  "min_budget_lpa": null,
  "max_budget_lpa": null,
  "work_arrangement": "",
  "education": "",
  "skills": [],
  "department": ""
}}

----------------------------------
INPUT JD:
----------------------------------
{jd_text}
"""
    # response = llm.invoke(prompt)
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.0
    )
    try:
        response_text = response.choices[0].message.content
        response_text = re.sub(r"```json|```", "", response_text).strip()
        json_match = re.search(r"\{.*\}", response_text, re.DOTALL)
        if not json_match:
            raise ValueError("No JSON object found in LLM response")
        return json.loads(json_match.group(0))
        # response_text = response.content if hasattr(response, "content") else str(response)
        # response_text = re.sub(r"```json|```", "", response_text).strip()
        # json_match = re.search(r"\{.*\}", response_text, re.DOTALL)
        # if not json_match:
        #     raise ValueError("No JSON object found in LLM response")
        # return json.loads(json_match.group(0))
    except Exception as e:
        print("❌ JSON PARSE ERROR:", e)
        print("===== RAW JD LLM RESPONSE =====")
        print(response_text if "response_text" in locals() else response)
        return None

@app.post("/api/extract-jd")
async def extract_jd(
    input_text: Optional[str] = Form(None),
    jd_pdf: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    print("🚀 Running AI JD Parser ...")

    content = ""
    temp_path = None
    jd_file_name = None 
    try:
        # 📂 FILE INPUT
        if jd_pdf:
            print(f"📂 Processing file: {jd_pdf.filename}")
            os.makedirs("temp_jd", exist_ok=True)
            jd_file_name = jd_pdf.filename
            temp_path = os.path.join("temp_jd", jd_pdf.filename)

            with open(temp_path, "wb") as f:
                f.write(await jd_pdf.read())

            content = extract_resume(temp_path)

        # 📝 TEXT INPUT
        elif input_text:
            print("📝 Processing text input")
            content = input_text.strip()

        else:
            raise HTTPException(status_code=400, detail="Provide text or file")

        if not content:
            raise HTTPException(status_code=400, detail="Empty JD content")

        # 🧠 AI CALL
        print("🧠 Calling AI Parser...")
        jd_data = extract_field_jd(content)
        with open("output/cv_data/jd_data.json","w") as f:
            json.dump(jd_data, f, indent=4, ensure_ascii=False)           
        if not isinstance(jd_data, dict):
            raise HTTPException(
                status_code=500,
                detail="JD extraction failed: invalid JSON output"
            )
        json_skills_raw = jd_data.get("skills", [])
        print("===== FINAL JD DATA =====")
        print(jd_data)

        # Parse budget values
        def parse_budget(value):
            if not value or not isinstance(value, str):
                return None
            try:
                # Remove 'K', 'LPA', etc. and convert to float
                cleaned = value.replace('K', '').replace('LPA', '').replace('L', '').strip()
                return float(cleaned)
            except ValueError:
                return None

        min_budget = parse_budget(jd_data.get("min_budget_lpa"))
        max_budget = parse_budget(jd_data.get("max_budget_lpa"))

        # Handle education as list or string
        education_data = jd_data.get("education", [])
        if isinstance(education_data, list):
            education_str = ", ".join(education_data)
        else:
            education_str = str(education_data) if education_data else ""

        # 🗄️ SAVE TO DB
        if not isinstance(jd_data, dict):
            raise HTTPException(
                status_code=502,
                detail="AI parser did not return valid JD JSON"
            )

        with open("output/cv_data/jd_data.json","r") as f:
            j = json.load(f)
        return {
            "message": "JD parsed successfully",
            "jd_data": j,
            "jd_file_path":jd_file_name,
            "jd_text":content
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/save-jd-data")
def JDDataSave(
    idm_company: Optional[int] = Form(None),
    id_department: Optional[int] = Form(None),
    id_currency: Optional[int] = Form(None),

    company_name: Optional[str] = Form(None),
    job_title: Optional[str] = Form(None),
    years_of_experience: Optional[str] = Form(None),
    work_arrangement: Optional[str] = Form(None),
    employment_type: Optional[str] = Form(None),

    core_skills: Optional[str] = Form(None),  # receive as string

    min_budget_lpa: Optional[float] = Form(None),
    max_budget_lpa: Optional[float] = Form(None),

    job_description: Optional[str] = Form(None),

    status: Optional[str] = Form(None),
    expiry_date: Optional[datetime] = Form(None),

    education: Optional[str] = Form(None),
    user_id: Optional[int] = Form(None),
    jd_file_path: Optional[str] = Form(None),
    location: Optional[str] = Form(None),

    created_by: Optional[int] = Form(None),
    updated_by: Optional[int] = Form(None),
    number_of_resources: Optional[int] = Form(None),
    openings: Optional[int] = Form(None),
    currency: Optional[str] = Form(None),
    db:Session=Depends(get_db)
):
    
    jd_file_pathss = "output/cv_data/jd_data.json"
    with open(jd_file_pathss, "r") as f:
        JD_data_mapping = json.load(f) 
    JDDB = JobDescription(
            idm_company = idm_company,
            id_department = id_department,
            id_currency  = id_currency,
            company_name = company_name or JD_data_mapping.get("company_name"),
            job_title = job_title or JD_data_mapping.get("job_title"),
            years_of_experience = years_of_experience or JD_data_mapping.get("years_of_experience"),
            work_arrangement =work_arrangement or JD_data_mapping.get("work_arrangement"),
            employment_type = employment_type or JD_data_mapping.get("employment_type"),
            core_skills =core_skills or JD_data_mapping.get("skills"),
            min_budget_lpa = min_budget_lpa or  JD_data_mapping.get("min_budget_lpa"),
            max_budget_lpa =  max_budget_lpa or JD_data_mapping.get("max_budget_lpa"),
            job_description = job_description,
            education = education or JD_data_mapping.get("education"),
            jd_file_path  = jd_file_path,
            location =location or JD_data_mapping.get("location"),
            number_of_resources = number_of_resources or JD_data_mapping.get("number_of_resources"),
            openings =openings or  JD_data_mapping.get("number_of_openings"),
            currency = currency,
            status = status,
            user_id = user_id,
            expiry_date = expiry_date
    )
    db.add(JDDB)
    db.commit()
    db.refresh(JDDB)
    return {
        "message": "successfully data stored ",
        "IdJd":JDDB.idjob_description
    }
# ─────────────────────────────────────────────────────────────
@app.get("/api/job-descriptions")
async def get_job_descriptions(db: Session = Depends(get_db)):
    jobs = db.query(JobDescription).all()
    result = []
    for job in jobs:
        job_dict = {
            "id": job.idjob_description,
            "position": job.position,
            "company_name": job.company_name,
            "tags": job.skillset if job.skillset else [],  # ✅ ADD THIS
            "skillset": job.skillset,  # ✅ Keep original
            "status": job.status,
            "work_mode": job.work_mode,
            "employment_type": job.employment_type,
            "years_of_experience": job.years_of_experience,
            "min_budget_lpa": job.min_budget_lpa,
            "max_budget_lpa": job.max_budget_lpa,
            "education": job.education,
            "jd": job.jd,
            "created_on": job.created_on,
            "idm_company": job.idm_company,
            "id_department": job.id_department,
            "id_currency": job.id_currency,
        }
        result.append(job_dict)
    return result

@app.get("/api/cvs/job/{job_id}")
def get_candidates_by_job(job_id: int, db: Session = Depends(get_db)):
    candidates = db.query(CV).filter(CV.idjob_description == job_id).all()
    
    result = []
    for c in candidates:
        result.append({
            "id_cv": c.id_cv,  # ✅ Explicitly include this
            "id": c.id_cv,      # ✅ Also include as id for compatibility
            "candidate_name": c.candidate_name,
            "email": c.email,
            "phone_number": c.phone_number,
            "score": c.score,
            "total_experience": c.total_experience,
            "cv_file_path": c.cv_file_path,
        })
    
    return result

@app.post("/api/extract-cv")
async def extract_cv(
    idjob_description: Optional[str] = Form(None),
    input_text: Optional[str] = Form(None),
    cv_file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    print(f"🚀 Running AI CV Parser for JD ID: {idjob_description}")

    content = ""
    temp_path = None

    # =========================
    # AUTH (SAFE DEFAULT)
    # =========================
    current_user_id = 1
    if authorization and authorization.startswith("Bearer "):
        try:
            token = authorization.split(" ", 1)[1]
            payload = verify_access_token(token)
            uid = payload.get("sub")
            if uid:
                current_user_id = int(uid)
        except Exception as e:
            print("⚠️ Auth error:", e)

    try:

        # =========================
        # 1. LOAD CV INPUT
        # =========================
        if cv_file:
            print(f"📂 Processing CV file: {cv_file.filename}")
            os.makedirs("temp_cv", exist_ok=True)

            temp_path = os.path.join("temp_cv", cv_file.filename)
            with open(temp_path, "wb") as f:
                f.write(await cv_file.read())

            content = extract_resume(temp_path)

        elif input_text:
            print("📝 Processing CV text input")
            content = input_text.strip()

        else:
            raise HTTPException(status_code=400, detail="Provide CV file or text input")

        if not content.strip():
            raise HTTPException(status_code=400, detail="Empty CV content")

        # =========================
        # 2. LLM CV PARSING
        # =========================
        print("🧠 Extracting CV fields using LLM...")
        cv_data = extract_field_cv(content)

        raw_skills = cv_data.get("skillset", [])
        print("=========================================")
        print(raw_skills)
        print("=========================================")

        if isinstance(raw_skills, str):
            raw_skills = [s.strip() for s in raw_skills.split(",")]

        resume_skills = [
            s.strip().lower()
            for s in raw_skills
            if isinstance(s, str) and s.strip()
        ]

        if not resume_skills:
            cv_data["matching_score"] = 0
            cv_data["matched_skills"] = []
            cv_data["missing_skills"] = []
            return {
                "message": "CV parsed but no skills found",
                "data": cv_data
            }

        # =========================
        # 3. LOAD JD SKILLS
        # =========================
        jd_file_path = "output/cv_data/cv_data.json"

        jd_skills = []

        if os.path.exists(jd_file_path):
            with open(jd_file_path, "r", encoding="utf-8") as f:
                jd_json = json.load(f)

            raw_skills = jd_json.get("skillset", "")

            if isinstance(raw_skills, str):
                jd_skills = [
                    s.strip().lower()
                    for s in raw_skills.split(",")
                    if s.strip()
                ]
            if isinstance(raw_skills, list):
                jd_skills = [s.strip().lower() for s in raw_skills if s]

        if not jd_skills:
            return {
                "message": "JD skills not found",
                "data": cv_data
            }
        
        print("🔍 Calculating skill similarity...")

        jd_embeddings = embeddings.encode(jd_skills)
        resume_embeddings = embeddings.encode(resume_skills)

        similarity_matrix = cosine_similarity(jd_embeddings, resume_embeddings)
        print(similarity_matrix)
        matched_scores = []
        # matched_details = {}
        # matched_skills = []
        # missing_skills = []

        for i, jd_skill in enumerate(jd_skills):
            best_idx = int(np.argmax(similarity_matrix[i]))
            best_score = float(similarity_matrix[i][best_idx])

            matched_resume_skill = resume_skills[best_idx]

            # matched_details[jd_skill] = {
            #     "matched_with": matched_resume_skill,
            #     "score": round(best_score, 3)
            # }

            matched_scores.append(best_score)

            # if best_score >= 0.5:
            #     matched_skills.append(jd_skill)
            # else:
            #     missing_skills.append(jd_skill)

        final_score = (
            float((sum(matched_scores) / len(matched_scores)) * 100)
            if matched_scores else 0.0
        )

        # =========================
        # 5. ATTACH RESULTS
        # =========================
        skills_json = {
            "matching_score": final_score,
            # "matched_skills": matched_skills,
            # "missing_skills": missing_skills,
            # "matched_details": matched_details
        }
        print("saving cv data....")
        os.makedirs("output/cv_data", exist_ok=True)

        file_path = os.path.join("output/cv_data", "cv_data.json")

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(cv_data, f, indent=4, ensure_ascii=False)

        def safe_decimal(value):
            if value is None:
                return None
            text = str(value).strip()
            if text == "":
                return None
            cleaned = re.sub(r"[^0-9.\-]", "", text)
            if cleaned in ["", "-", ".", "-."]:
                return None
            try:
                return float(cleaned)
            except ValueError:
                return None

        # db_entry = CV(
        #     idjob_description=idjob_description,
        #     candidate_name=cv_data.get("name"),
        #     total_experience=cv_data.get("years_of_experience"),
        #     current_location="banglore",
        #     email_id=cv_data.get("email"),
        #     phone_number=cv_data.get("phone_number"),
        #     skillset=raw_skills,
        #     work_type_preference="HYbrid",
        #     engagement_type="full time",
        #     current_company=cv_data.get("current_company"),
        #     notice_period_status=None,
        #     notice_period_days=None,
        #     relevant_exp=None,
        #     current_ctc=None,
        #     expected_ctc=None,
        #     score=final_score
        # )
        # db.add(db_entry)
        # db.commit()
        # db.refresh(db_entry)
        print(f"💾 CV data saved at: {file_path}")
        # =========================
        # 6. RETURN RESPONSE
        # =========================
        return {
            # "message": "CV parsed and matched successfully",``
            # "jd_id": idjob_description,
            # "matching_score": final_score,
            # "matched_skills": matched_skills,
            # "missing_skills": missing_skills,
            "final_score":final_score,
            "Jobdesc_id": idjob_description,
            # "cv_id": db_entry.id_cv,
            "data": cv_data
        }

    except Exception as e:
        print("❌ CV Extraction Error:", str(e))
        raise HTTPException(status_code=500, detail=str(e))

def parse_date(date_str):
    if date_str:
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except:
            return None
    return None


def parse_json(value):
    if value:
        try:
            return json.loads(value)
        except:
            return []
    return []

def clean_experience(value):
    if not value:
        return None
    try:
        return float(str(value).replace("Years", "").strip())
    except:
        return None

@app.post("/api/candidate-save")
def CandidateDataSave(
    candidate_name: str = Form(None),
    email_id: str = Form(None),
    phone_number: str = Form(None),

    total_experience: float = Form(None),

    current_company: str = Form(None),
    current_location: str = Form(None),

    notice_period_status: str = Form(None),
    notice_period_days: int = Form(None),

    last_working_days: str = Form(None),
    joining_date: str = Form(None),

    id_meducation: int = Form(None),
    completion_date: int = Form(None),
    education_marks: str = Form(None),

    willing_to_relocate: str = Form(None),
    work_type_preference: str = Form(None),

    id_mengagement_type: int = Form(None),
    id_mcandidate_source: int = Form(None),
    id_partner: int = Form(None),

    skillset: str = Form(None),

    current_ctc: float = Form(None),
    expected_ctc: float = Form(None),

    position: str = Form(None),
    notes: str = Form(None),
    cv_file_path: str = Form(None),

    created_by: int = Form(None),
    updated_by: int = Form(None),

    status_flag: int = Form(1),

    db: Session = Depends(get_db)
):
    # ----------------------------
    # Load fallback JSON safely
    # ----------------------------
    try:
        with open("output/cv_data/cv_data.json", "r") as f:
            candidate_datas = json.load(f)
    except Exception:
        candidate_datas = {}

    education = candidate_datas.get("education", [])
    edu = education[0] if education else {}
    cgpa_or_percentage = edu.get("cgpa_or_percentage")

    # ----------------------------
    # Safe JSON parse
    # ----------------------------
    try:
        skillset_data = json.loads(skillset) if skillset else None
    except Exception:
        skillset_data = None

    if not skillset_data:
        skillset_data = candidate_datas.get("skillset", [])

    # ----------------------------
    # Safe date parsing
    # ----------------------------
    def parse_date_safe(date_str):
        if not date_str:
            return None
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except Exception:
            return None

    # ----------------------------
    # Candidate object
    # ----------------------------
    candidate = Candidate(
        candidate_name=candidate_name or candidate_datas.get("name", ""),
        email_id=email_id or candidate_datas.get("email", ""),
        phone_number=phone_number or candidate_datas.get("phone_number", ""),

        total_experience = clean_experience(total_experience or candidate_datas.get("years_of_experience")),

        current_company=current_company or candidate_datas.get("current_company"),
        current_location=current_location,

        notice_period_status=notice_period_status,
        notice_period_days=notice_period_days,

        last_working_days=parse_date_safe(last_working_days),
        joining_date=parse_date_safe(joining_date),

        id_meducation=id_meducation,
        id_mengagement_type=id_mengagement_type,
        id_mcandidate_source=id_mcandidate_source,
        id_partner=id_partner,

        completion_date=completion_date,
        education_marks=education_marks or cgpa_or_percentage,

        willing_to_relocate=willing_to_relocate,
        work_type_preference=work_type_preference,

        skillset=skillset_data,

        current_ctc=current_ctc,
        expected_ctc=expected_ctc,

        position=position or candidate_datas.get("position"),
        notes=notes,
        cv_file_path=cv_file_path,

        created_by=created_by,
        updated_by=updated_by,

        status_flag=status_flag
    )

    # ----------------------------
    # DB Save
    # ----------------------------
    db.add(candidate)
    db.commit()
    db.refresh(candidate)

    return {
        "message": "Candidate saved successfully",
        "id_candidate": candidate.id_candidate
    }

def normalize(skill: str) -> str:
    if not skill:
        return ""

    # Lowercase
    skill = skill.lower()

    # Replace underscores & hyphens with space
    skill = re.sub(r"[_\-]", " ", skill)

    # Remove special characters (keep letters, numbers, spaces, +, #)
    skill = re.sub(r"[^a-z0-9+#\s]", "", skill)

    # Remove extra spaces
    skill = re.sub(r"\s+", " ", skill).strip()

    return skill

def matched_score(skills_matching_score):
    matched_scores = []
    for row in skills_matching_score:
        best_score = max(row)
        matched_scores.append(best_score)
    sum_matched_score = sum(matched_scores)
    len_matched_score = len(matched_scores)
    match_score = (sum_matched_score/len_matched_score)*100
    match_score_int = int(round(match_score))
    return match_score_int

def Analysis_score(
    skills_matching_score,
    jd_skills,
    candidate_skills,
    role_score,
    experience_score,
    location_score,
    jd_role,
    candidate_role,
    jd_exp,
    cv_exp,
    jd_location,
    cv_location
):
    import numpy as np
    import os
    import json

    score_analysis = []
    best_scores = []

    # ---------------- SKILLS ----------------
    for i, row in enumerate(skills_matching_score):
        row = np.array(row)

        best_idx = int(np.argmax(row))
        best_score = float(row[best_idx])

        best_scores.append(best_score)

        all_matches = []
        for j, score in enumerate(row):
            all_matches.append({
                "candidate_skill": candidate_skills[j],
                "score": int(round(float(score) * 100))
            })

        all_matches.sort(key=lambda x: x["score"], reverse=True)

        score_analysis.append({
            "jd_skill": jd_skills[i],
            "best_match": candidate_skills[best_idx],
            "best_score": int(round(best_score * 100)),
            "all_matches": all_matches
        })

    # ---------------- ROLE ----------------
    role_score_int = int(round(float(role_score)))

    score_analysis.append({
        "section": "ROLE",
        "jd_role": jd_role,
        "candidate_role": candidate_role,
        "role_score": role_score_int,
        "comment":
            "Strong match" if role_score_int >= 70 else
            "Moderate match" if role_score_int >= 40 else
            "Weak role match"
    })

    # ---------------- EXPERIENCE ----------------
    experience_score_int = int(round(float(experience_score)))

    score_analysis.append({
        "section": "EXPERIENCE",
        "jd_experience": jd_exp,
        "candidate_experience": cv_exp,
        "experience_score": experience_score_int,
        "comment":
            "Good match" if experience_score_int >= 80 else
            "Under qualified" if cv_exp < jd_exp else
            "Over qualified"
    })

    # ---------------- LOCATION ----------------
    location_score_int = int(round(float(location_score)))

    score_analysis.append({
        "section": "LOCATION",
        "jd_location": jd_location,
        "candidate_location": cv_location,
        "location_score": location_score_int,
        "comment":
            "Good location match" if location_score_int >= 70 else
            "Moderate location match" if location_score_int >= 40 else
            "Location mismatch"
    })

    # ---------------- FINAL SCORE (WEIGHTED) ----------------
    skills_score = int(round((sum(best_scores) / len(best_scores)) * 100)) if best_scores else 0

    final_score = int(round(
        (skills_score * 0.60) +
        (experience_score_int * 0.25) +
        (role_score_int * 0.25) +
        (location_score_int * 0.20)
    ))

    # ---------------- SAVE FILE ----------------
    output_path = "output/cv_data/score_analysis.json"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(score_analysis, f, indent=4)

    return {
        "final_score": int(round(final_score)),
        "score_analysis": score_analysis
    }

def experience_to_months(exp):
    if not exp:
        return 0
    exp = str(exp).strip()
    exp = exp.replace("–", "-").replace("—", "-")
    if "-" in exp:
        years, months = exp.split("-")
        return int(years)
    if "." in exp:
        years, months = exp.split(".")
        return int(years)
    return int(exp)

def experience_score(jd_y, cv_y):

    if not jd_y:
        return 100

    if cv_y >= jd_y:
        gap = cv_y - jd_y

        if gap == 0:
            return 100
        elif gap == 1:
            return 95
        elif gap == 2:
            return 90
        elif gap == 3:
            return 85
        else:
            return 80   # overqualified penalty

    gap = jd_y - cv_y

    if gap == 1:
        return 90
    elif gap == 2:
        return 80
    elif gap == 3:
        return 70
    elif gap == 4:
        return 60
    else:
        return 50

@app.post("/api/JdCandidateMapping")
def Jd_Candidate_Mapping(
    candidate_id: Optional[str] = Query(None),
    jd_id: Optional[str] = Query(None),
    status_flag:Optional[str] = Query(None),
    created_by: Optional[int] = Query(None),
    updated_by: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    candidate = db.query(Candidate).filter(Candidate.id_candidate == candidate_id).first()
    jobdescription = db.query(JobDescription).filter(JobDescription.idjob_description == jd_id).first()
# ---------------- LOCATION ----------------
    candidate_location = candidate.current_location
    jd_location = jobdescription.location

    candidate_loc_normalization = candidate_location.lower().strip() if candidate_location else ""
    jd_loc_normalization = jd_location.lower().strip() if jd_location else ""
    candidate_loc_emb = embeddings.encode(candidate_loc_normalization)
    jd_loc_emb = embeddings.encode(jd_loc_normalization)
    location_score = cosine_similarity(
        [candidate_loc_emb],
        [jd_loc_emb]
    )[0][0] * 100
    print("Candidate Location:",candidate_loc_normalization)
    print("JD Location:",jd_loc_normalization)
    print("location score:",location_score)

# ---------------- ROLE ----------------
    candidate_position = candidate.position
    jd_position = jobdescription.job_title
    cand_pos_normal = (candidate_position or "").lower().strip()
    jd_pos_normal = (jd_position or "").lower().strip()
    cand_pos_emb = embeddings.encode(cand_pos_normal)
    jd_pos_emb = embeddings.encode(jd_pos_normal)
    sim_pos = cosine_similarity(
        [jd_pos_emb],
        [cand_pos_emb]
    )[0][0] * 100

    print("JD Position:", jd_pos_normal)
    print("Candidate Position:", cand_pos_normal)
    print("Position Score:", sim_pos)
# ---------------- EXPERIENCE ----------------
    candidate_yoe = candidate.total_experience
    jd_yoe = jobdescription.years_of_experience
    candidate_y =  experience_to_months(candidate_yoe)
    jd_y =  experience_to_months(jd_yoe)
    experience =  experience_score(jd_y, candidate_y)
    print("JD Experience:",jd_yoe,"converting to year",jd_y)
    print("candidate Experience:",candidate_yoe,"converting to year",candidate_y)
    print("YOE Score:", experience)    

#-------------Skills---------------------
    jd_core_skills = jobdescription.core_skills
    candidate_skillset = candidate.skillset
    Jd_skills_normalization = [s.lower().strip() for s in jd_core_skills]
    candidate_skills_normalization = [s.lower().strip() for s in candidate_skillset]
    print("JD Skill Normalization: ",Jd_skills_normalization)
    print("Candidate Skill Normalization: ",candidate_skills_normalization)
    Jd_skills_embeddings = embeddings.encode(Jd_skills_normalization)
    Cv_skills_ebeddings = embeddings.encode(candidate_skills_normalization)
    skills_matching_score = cosine_similarity(Jd_skills_embeddings,Cv_skills_ebeddings)

# ---------------- Match Score ----------------
    matched_Score = matched_score(skills_matching_score)
    final_match_score = (
    matched_Score * 0.60 +
    experience * 0.25 +
    sim_pos * 0.25 +
    location_score * 0.20
)
    match_score_int = int(round(final_match_score))
# ---------------- Score Analysis ----------------
    analysis_result = Analysis_score(
    skills_matching_score,
    Jd_skills_normalization,
    candidate_skills_normalization,
    sim_pos,                      # role_score
    experience,                   # experience_score
    location_score,              # location_score
    jd_pos_normal,               # jd_role
    cand_pos_normal,             # candidate_role
    jd_y,                        # jd_exp (numeric)
    candidate_y,                 # cv_exp (numeric)
    jd_loc_normalization,        # jd_location
    candidate_loc_normalization  # cv_location
)
    print(f"Matched Score: {match_score_int}%")
    print("Final Score Analysis:",analysis_result["final_score"])
    mapping = JdCandidateMapping(
        idjob_description = jd_id,
        id_candidate= candidate_id,
        match_score= match_score_int,
        score_analysis = analysis_result["final_score"],
        status_flag = status_flag,
        created_by =  created_by ,
        updated_by = updated_by
    )
    db.add(mapping)
    db.commit()
    db.refresh(mapping)
    return analysis_result['score_analysis']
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

# =================================================================
    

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
    First_name: str = Form(...),
    last_name: str = Form(...),
    designation: str = Form(None),
    office_email: str = Form(None),
    personal_email: str = Form(None),
    phone: str = Form(None),
    std_code: str = Form(None),
    mobile_1: str = Form(None),
    department: str = Form(None),
    working_time: str = Form(None),
    time_zone: str = Form(None),
    description: str = Form(None),
    db: Session = Depends(get_db)
):
    try:
        new_contact = CustomerContact(
            customer_id=customer_id,
            salutation=salutation,
            First_name=First_name,
            last_name=last_name,
            designation=designation,
            office_email=office_email,
            personal_email=personal_email,
            phone=phone,
            std_code=std_code,
            mobile_1=mobile_1,
            department=department,
            working_time=working_time,
            time_zone=time_zone,
            description=description,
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
        # Experience Matching
        # ----------------------------
        
        jd_min, _ = parse_experience(jd.get("total_experience", ""))
        _, cv_max = parse_experience(cv.get("total_experience", ""))
 
 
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
            "reason": f"JD requires {jd.get('total_experience')} vs CV has {cv.get('total_experience')}",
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
            if cat not in ["Education", "Experience"]:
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
@app.post("api/cvs")
def save_analyze_match():
    print("📁 Fetching CV data from JSON file...")
    CV_FILE_PATH = "output/cv_data/cv_data.json"
    try:
        # Check file exists
        if not os.path.exists(CV_FILE_PATH):
            raise HTTPException(status_code=404, detail="CV JSON file not found")

        # Read JSON file
        with open(CV_FILE_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)

        # Extract required fields safely
        response = {
            "matching_score": data.get("matching_score", 0),
            "matched_skills": data.get("matched_skills", []),
            "missing_skills": data.get("missing_skills", [])
        }

        return {
            "status": "success",
            "data": response
        }

    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Invalid JSON format in cv.json")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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

def normalize_agent(skills):
    prompt = f"""
    You are a Skill Normalization Agent.

    Task:
    - Standardize skill names
    - Fix spelling variations
    - Remove duplicates
    - Return ONLY JSON list

    Input:
    {skills}
    """

    response = llm.invoke(prompt)

    cleaned = response.replace("```json", "").replace("```", "").strip()
    return json.loads(cleaned)

def categorizer_agent(normalized_skills):
    prompt = f"""
    You are a Skill Categorization Agent.

    Task:
    Group skills into meaningful categories like:
    - Frontend
    - Backend
    - Data Engineering
    - DevOps
    - Cloud
    - AI/ML

    Rules:
    - Do not invent skills
    - Output STRICT JSON format

    Input:
    {normalized_skills}
    """

    response = llm.invoke(prompt)

    cleaned = response.replace("```json", "").replace("```", "").strip()
    return json.loads(cleaned)

def partner_match_agent(grouped_skills, partner_skills):
    prompt = f"""
    You are a Matching Agent.

    Task:
    Compare JD grouped skills with partner skills and return:
    - match_score (0 to 100)
    - matched categories
    - missing skills

    Input JD:
    {grouped_skills}

    Input Partners:
    {partner_skills}

    Output STRICT JSON.
    """

    response = llm.invoke(prompt)

    cleaned = response.replace("```json", "").replace("```", "").strip()
    return json.loads(cleaned)

# ============================
def map_roles_to_skills_llm(role):
    prompt = f"""
    #role
    you are a expert industry skill extraction using the role.
    #task
    you are task is to extract technical skills related to role
    #follow the rules
    1. dont add other role skills
    2. avoid hallucination
    3. extract every skills related to the role 
    4. include only real word industry skills.
    5. must cover all categories
    6. Avoid duplicates and generic words like "Technology", "IT skills".
    7. Only include skills actually used in industry job roles.
    8. If role is AI Engineer → MUST include LLM or GenAI-related skills.
    #input
    {role}
    # OUTPUT
    Return ONLY JSON array
"""
    # response = llm.invoke(prompt)
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You are a senior ATS skill extraction engine."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.2
    )

    content = response.choices[0].message.content
    cleaned = content.strip()
    # cleaned = response.strip() if hasattr(response, 'strip') else str(response).strip()
    # cleaned = cleaned.replace("```json", "").replace("```", "").strip()

    try:
        skills = json.loads(cleaned)

        if isinstance(skills, list):
            return skills
        else:
            print("Response is not a JSON array:", cleaned)
            return []   # 🔥 FIX

    except json.JSONDecodeError:
        array_match = re.search(r'\[(.*?)\]', cleaned, re.DOTALL)

        if array_match:
            try:
                skills = json.loads(array_match.group())
                print(f"{role}:{skills}")
                return skills
            except json.JSONDecodeError:
                skills = re.findall(r'"([^"]+)"', array_match.group(1))
                print(skills)
                return skills

        else:
            print("No JSON array found in response:", cleaned)
            return []   # 🔥 FIX
    
def normalize_skills(skills):
    return [skill.strip().lower() for skill in skills]
def normalize_city(city: str):
    if not city:
        return ""

    city = city.strip().lower()

    mapping = {
        "bangalore": "bengaluru",
        "bengaluru": "bengaluru",
        "bombay": "mumbai",
        "mumbai": "mumbai",
        "madras": "chennai",
        "chennai": "chennai",
    }

    return mapping.get(city, city)

def location_score(jd_city, partner_cities, weight=2):

    jd_city = normalize_city(jd_city)

    scores = []

    for city in partner_cities:
        city = normalize_city(city)

        if jd_city == city:
            scores.append(weight)
        else:
            scores.append(1)   
    return scores

@app.post("/pattern_skill_mapping")
def pattern_skill_mapping(jdid: int, db: Session = Depends(get_db)):

    partners = db.query(Partner).all()
    partner_locations = db.query(MCity).all()
    partner_location_cities = []
    for office in partner_locations:
        if office.city_name:
            city = office.city_name.strip().lower()
            partner_location_cities.append(city)

    jobdescription = db.query(JobDescription).filter(
        JobDescription.idjob_description == jdid
    ).first()

    jd_loction = jobdescription.location
    jd_loction = jd_loction.strip().lower()


    jd_skills = jobdescription.skillset  # this is list
    jd_skills = [s.strip().lower() for s in jd_skills]
    jd_text = " ".join(jd_skills)        # convert to string
    print("JDSKill:",jd_text)
    jd_emb = embeddings.encode(jd_text)  # single vector
    jd_loc_emb = embeddings.encode([jd_loction])

#   Location
    partner_locations = db.query(MCity).all()

    partner_location_cities = [
        office.city_name for office in partner_locations if office.city_name
    ]

    location_scores = location_score(
        jd_loction,
        partner_location_cities,
        weight=2
    )
    # location_scores = []
    # for loc in partner_location_cities:
    #     loc = loc.strip().lower()
    #     if jd_loction == loc:
    #         score =2
    #     else:
    #         score = 1 
    #     location_scores.append(score)
    
#  Skills
    all_results = []
    i = 0
    for partner in partners:

        role_skill_map = {}

        for role in partner.functions:
            role = role.lower()
            skills = map_roles_to_skills_llm(role)
            i += 1
            print("Convert Partner Role to SKill",i)
            print(f"{role}: {skills}")
            skill_scores = []
            for skill in skills:
                skill = skill.strip().lower()
                skill_emb = embeddings.encode(skill)
                score = float(cosine_similarity([jd_emb], [skill_emb])[0][0])
                skill_scores.append(score)
            if len(skill_scores) > 0:
                avg_score = sum(skill_scores) / len(skill_scores)
            else:
                avg_score = 0
            final_score = 5 + (avg_score * 5)
            # final_score = (sum(skill_scores) / len(skill_scores)) * 10
            role_skill_map[role] = round(final_score, 2)

        all_results.append({
            # "partner_id": partner.idpartner,
            "mapped_skills": role_skill_map
        })
    print("JDLocation:",jd_loction)
    print("partner location:",partner_location_cities)
    return {
        "all_result":all_results,
        "location_score":location_scores,
        "JDID":jdid
    }

# =====================================================
# templet
# ======================================================
def parse_resume_with_llm(clean_text: str, llm, json_schema) -> dict:
    prompt = f"""
       You are a professional resume parser.

       Extract information from the resume text below and return ONLY a valid JSON object
       that strictly matches this schema:

       {json.dumps(json_schema, indent=4)}

       IMPORTANT:
       - If no explicit summary heading exists, extract the first descriptive paragraph before Skills or Experience as summary.
       - Do not return empty summary if descriptive text exists at the top.

       IMPORTANT GLOBAL RULES:
       - Extract ONLY information that exists in the resume text.
       - NEVER create or assume data.
       - NEVER use placeholder values like "John Doe".
       - Preserve original wording exactly as in resume.
       - If a section is missing, return an empty array [].
       - Output ONLY valid JSON. No explanations. No markdown. No comments.


       =====================
       1. NAME & PRIMARY SKILLS
       =====================
       - Name: Extract the full name exactly as written in the resume (first occurrence at top).

      - Primary Skill Set (Title):
     Extract ONLY the short headline skill set that appears next to or immediately below the candidate name.

     Examples:
     - "IT Procurement and Vendor Management"
     - "Staffing Solutions, Vendor Development & Management, Team Management"

     Rules:
     - Must be a short phrase (1 line only).
     - Do NOT extract long comma-separated skill lists.
     - Do NOT extract bullet-point skill sections.
     - Do NOT extract Skills section content.
     - Prefer the line near the candidate name/header.
     - Preserve wording exactly as in the resume.
     - If not found, return empty string "".

       =====================
       3. PROFESSIONAL EXPERIENCE
       =====================
       - Detect job roles from "Experience" or "Professional Experience" section.
       - FORCE: 1 job role = 1 object.
       - DO NOT merge multiple job roles into a single object.
       - Order experiences in descending order (current job first).

       For each job:
       - job_role
       - department (if present)
       - duration
       - project_description → bullet points
       - roles_and_responsibilities → bullet points


       =====================
       4. SKILLS
       =====================
       - Look for headings:
         "Skills", "Key Skills", "Technical Skills", "Skill Set", "Core Skills"

       - Extract ALL lines after the heading until one of these headings appears:
         "Certifications"
         "Education"
         "Personal Information"
         "Projects"
         "Work Experience"
         "Professional Experience"

       Rules:
       - Each bullet or full line = ONE array item.
       - Keep category labels.
       - Do NOT split comma-separated values.
       - Preserve punctuation and case.
       - Flatten into single array.
       - If missing, return [].


       =====================
       5. TOOLS & TECHNOLOGIES
       =====================
       - Extract any tools, platforms, software, or technologies mentioned under:
         "Tools", "Technologies", "Technical Skills", "Environment", "Platforms".
       - Return as array.
       - If missing, return [].


       =====================
       6. CERTIFICATIONS
       =====================
       - Look for headings:
         "Certifications", "Certs"

       - Extract all lines until next section heading:
         "Education"
         "Skills"
         "Work Experience"
         "Professional Experience"
         "Projects"


       =====================
       7. EDUCATION
       =====================
       - Detect headings: "Education", "Professional Qualification"
       - Extract all sentences or paragraphs exactly as written.
       - Do NOT swap degree and institution.
       - Do NOT invent any data.
       - Preserve order and wording.
       - Return as array of dictionaries with keys: degree, institution, passout_year
       - If any field is missing, fill with "Not Provided" 


       =====================
       RESUME TEXT
       =====================
       \"\"\"{clean_text}\"\"\"


       =====================
       OUTPUT FORMAT
       =====================
       Return ONLY a valid JSON object following the schema.
       Do not add explanations.
       Do not add markdown.
       Do not add comments.
       """
    # raw_response = llm.invoke(prompt)
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.2
    )

    raw_response = response.choices[0].message.content
    print("===== RAW LLM RESPONSE =====")
    print(raw_response)

    json_match = re.search(r"\{.*\}", raw_response, re.DOTALL)
    if not json_match:
        return json_schema

    try:
        data = json.loads(json_match.group(0))
    except json.JSONDecodeError:
        return json_schema

    # Normalize empty fields
    data.setdefault("skills_set", [])
    data.setdefault("summary", [])
    data.setdefault("skills", [])
    data.setdefault("certifications", [])
    data.setdefault("education", [])

    # If skills_set is empty but skills has values, copy skills to skills_set
    if not data["skills_set"] and data["skills"]:
        data["skills_set"] = data["skills"].copy()

    ps = data.get("professional_summary", {})
    ps.setdefault("years_of_experience", "")
    ps.setdefault("experience", [])

    return data



@app.post("/compare_input_resume_with_jd")
async def compare_output_resume_with_jd(Resume: UploadFile = File(...)):
    resumefilename = Resume.filename
    ext = os.path.splitext(resumefilename)[1].lower()
    if ext not in [".pdf", ".docx"]:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX resume files are allowed")
    global selected_company
    company_selected =  selected_company
    resume_file_path = os.path.join(UPLOAD_FOLDER, resumefilename)
    with open(resume_file_path, "wb") as f:
            content = await Resume.read()
            f.write(content)
    print("Extracting the resume .pdf / .docx file...")
    resume_text = extract_resume(resume_file_path)
    json_schema = json_structure()
    structured_resume_prompt = parse_resume_with_llm(resume_text,llm, json_schema)
    structured_json_path = os.path.join(OUTPUT_FOLDER,"structured_resume.json")
    with open(structured_json_path,"w") as f:
        json.dump(structured_resume_prompt,f,indent=4)
    print("Converting structured Resume to PDF Format......")
    create_kpmg_template_pdf(structured_resume_prompt, company_selected)
    return "successfully convert resume into structured format"