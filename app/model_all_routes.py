from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator, AliasChoices
from typing import Optional, List, Union, Any
from datetime import datetime, date
from dateutil import parser
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from database.models.db import get_db
from database.model_all import (
    MCompany, MPartner, MIndustry, MCurrency, MTimezone, MSalutation,
    MDepartment, MDesignation, MCountry, MState, MCity, MRole, MUser,
    Company, Partner, Office, Contact, MOfficeType, MCompanyType,
    JobDescription, Candidate, JDResumeMatch, ResumeUpload, Resume_Storage, MSkill,CV
)


router = APIRouter()

from pydantic.alias_generators import to_camel

class BaseORM(BaseModel):
    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
        "alias_generator": to_camel,
    }

# --- Schemas ---

class MasterBase(BaseORM):
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    status_flag: Optional[int] = 1

class RoleSchema(MasterBase):
    id: int = Field(validation_alias="id_role")
    role_name: str
    created_on: datetime
    updated_on: datetime

class UserBase(BaseORM):
    username: str
    email: Optional[str] = None
    id_role: int
    is_active: Optional[int] = 1

class UserSchema(UserBase, MasterBase):
    id: int = Field(validation_alias="id_user")
    created_on: datetime
    updated_on: datetime

class CandidateBase(BaseORM):
    candidate_name: Optional[str] = None
    candidate_deus_id: Optional[str] = None
    email_id: Optional[str] = None
    phone_number: Optional[str] = None
    current_company: Optional[str] = None
    notice_period_status: Optional[str] = None
    notice_period_days: Optional[int] = None
    last_working_days: Optional[datetime] = None
    joining_date: Optional[datetime] = None
    certification_type: Optional[str] = None
    completion_date: Optional[datetime] = None
    education_marks: Optional[str] = None
    current_location: Optional[str] = None
    willing_to_relocate: Optional[str] = None
    work_type_preference: Optional[str] = None
    engagement_type: Optional[str] = None
    candidate_source: Optional[str] = None
    domain: Optional[str] = None
    skillset: Optional[str] = None
    total_experience: Optional[int] = None
    relevant_exp: Optional[Decimal] = None
    current_ctc: Optional[Decimal] = None
    expected_ctc: Optional[Decimal] = None
    notes: Optional[str] = None
    cv_file_path: Optional[str] = None
    experience: Optional[str] = None
    score: Optional[Decimal] = None
    user_id: Optional[int] = None
    job_description_id: Optional[int] = None
    id_cv: Optional[int] = None

class CandidateSchema(CandidateBase):
    id: int
    extracted_on: datetime

class CandidateResponse(CandidateSchema):
    job_position: Optional[str] = None
    company_name: Optional[str] = None

class CVBase(BaseORM):
    idjob_description: int = Field(..., validation_alias=AliasChoices("idjob_description", "id_job_description", "job_description_id", "idJobDescription"))
    candidate_name: Optional[str] = Field(None, validation_alias=AliasChoices("candidate_name", "candidateName", "full_name", "fullName", "name"))
    total_experience: Optional[int] = Field(None, validation_alias=AliasChoices("total_experience", "totalExperience", "total_exp", "totalExp"))
    years_of_experience: Optional[int] = Field(None, validation_alias=AliasChoices("years_of_experience", "yearsOfExperience", "experience"))
    current_location: Optional[str] = Field(None, validation_alias=AliasChoices("current_location", "currentLocation", "location"))
    email_id: Optional[str] = Field(None, validation_alias=AliasChoices("email_id", "emailId", "email"))
    phone_number: Optional[str] = Field(None, validation_alias=AliasChoices("phone_number", "phoneNumber", "phone"))
    skillset: Optional[Union[List[str], str]] = None
    work_type_preference: Optional[str] = Field(None, validation_alias=AliasChoices("work_type_preference", "workTypePreference", "work_preference", "workPreference"))
    engagement_type: Optional[str] = Field(None, validation_alias=AliasChoices("engagement_type", "engagementType"))
    
    # Newly Requested Fields
    candidate_deus_id: Optional[str] = Field(None, validation_alias=AliasChoices("candidate_deus_id", "candidateDeusId"))
    current_company: Optional[str] = Field(None, validation_alias=AliasChoices("current_company", "currentCompany"))
    notice_period_status: Optional[str] = Field(None, validation_alias=AliasChoices("notice_period_status", "noticePeriodStatus"))
    notice_period_days: Optional[int] = Field(None, validation_alias=AliasChoices("notice_period_days", "noticePeriodDays"))
    last_working_days: Optional[datetime] = Field(None, validation_alias=AliasChoices("last_working_days", "lastWorkingDays"))
    joining_date: Optional[datetime] = Field(None, validation_alias=AliasChoices("joining_date", "joiningDate"))
    certification_type: Optional[str] = Field(None, validation_alias=AliasChoices("certification_type", "certificationType"))
    completion_date: Optional[datetime] = Field(None, validation_alias=AliasChoices("completion_date", "completionDate"))
    education_marks: Optional[str] = Field(None, validation_alias=AliasChoices("education_marks", "educationMarks", "marks"))
    willing_to_relocate: Optional[str] = None
    candidate_source: Optional[str] = None
    domain: Optional[str] = None
    relevant_exp: Optional[Decimal] = None
    current_ctc: Optional[Decimal] = None
    expected_ctc: Optional[Decimal] = None
    notes: Optional[str] = None
    cv_file_path: Optional[str] = None
    score: Optional[int] = None
    created_by: Optional[int] = Field(None, validation_alias=AliasChoices("created_by", "createdBy", "user_id", "userId"))
    updated_by: Optional[int] = Field(None, validation_alias=AliasChoices("updated_by", "updatedBy"))

    @field_validator("last_working_days", "joining_date", "completion_date", mode="before")
    @classmethod
    def validate_date(cls, v):
        if v == "Not Found" or v == "" or v is None or v == "Present":
            return None
        if isinstance(v, (datetime, date)):
            return v
        try:
            return parser.parse(str(v))
        except:
            return None

    @field_validator("total_experience", "notice_period_days", "score", mode="before")
    @classmethod
    def validate_int(cls, v):
        if v == "Not Found" or v == "" or v is None:
            return 0
        try:
            return int(float(v))
        except:
            return 0

    @field_validator("relevant_exp", "current_ctc", "expected_ctc", mode="before")
    @classmethod
    def validate_decimal(cls, v):
        if v == "Not Found" or v == "" or v is None:
            return Decimal("0.0")
        try:
            return Decimal(str(v))
        except:
            return Decimal("0.0")

    @field_validator("skillset", mode="before")
    @classmethod
    def validate_skillset(cls, v):
        if isinstance(v, list):
            return ", ".join(v)
        return v

    status_flag: Optional[int] = 1

class CVSchema(CVBase):
    id_cv: int
    created_on: datetime
    updated_on: datetime

class SkillSchema(MasterBase):
    id: int = Field(validation_alias="id_skill")
    skill_name: str
    display_name: Optional[str] = None
    created_on: datetime
    updated_on: datetime

class JobDescriptionBase(BaseORM):
    idm_company: Optional[int] = None
    company_name: Optional[str] = None
    id_department: Optional[int] = None
    id_currency: Optional[int] = None
    years_of_experience: Optional[str] = Field(None, validation_alias=AliasChoices("years_of_experience", "total_experience", "totalExperience", "yearsOfExperience"))
    work_mode: Optional[str] = None
    employment_type: Optional[str] = None
    min_budget_lpa: Optional[Decimal] = None
    max_budget_lpa: Optional[Decimal] = None
    jd: Optional[str] = None
    status: Optional[str] = "OPEN"
    active_till_date: Optional[datetime] = None
    education: Optional[str] = None
    user_id: Optional[int] = None
    jd_file_path: Optional[str] = None

class JobDescriptionSchema(JobDescriptionBase):
    idjob_description: int
    department_name: Optional[str] = None
    currency_code: Optional[str] = None
    created_on: datetime
    updated_on: datetime
class IndustrySchema(MasterBase):
    id: int = Field(validation_alias="id_industry")
    industry_name: str
    created_on: datetime
    updated_on: datetime

class CurrencySchema(MasterBase):
    id: int = Field(validation_alias="id_currency")
    currency_code: Optional[str] = None
    currency_name: Optional[str] = None
    symbol: Optional[str] = None
    created_on: datetime
    updated_on: datetime

class TimezoneSchema(MasterBase):
    id: int = Field(validation_alias="id_timezone")
    timezone_name: Optional[str] = None
    timezone_code: Optional[str] = None
    utc_offset: Optional[str] = None
    created_on: datetime
    updated_on: datetime

class SalutationSchema(MasterBase):
    id: int = Field(validation_alias="id_salutation")
    salutation_name: str
    created_on: datetime
    updated_on: datetime

class DepartmentSchema(MasterBase):
    id: int = Field(validation_alias="id_department")
    department_name: str
    created_on: datetime
    updated_on: datetime

class DesignationSchema(MasterBase):
    id: int = Field(validation_alias="id_designation")
    designation_name: str
    created_on: datetime
    updated_on: datetime

class CountrySchema(MasterBase):
    id: int = Field(validation_alias="id_country")
    country_name: str
    created_on: datetime
    updated_on: datetime
    model_config = ConfigDict(from_attributes=True)

class StateSchema(MasterBase):
    id: int = Field(validation_alias="id_state")
    state_name: str
    id_country: Optional[int] = None
    created_on: datetime
    updated_on: datetime
    model_config = ConfigDict(from_attributes=True)

class CitySchema(MasterBase):
    id: int = Field(validation_alias="id_city")
    city_name: str
    id_state: Optional[int] = None
    id_country: Optional[int] = None
    created_on: datetime
    updated_on: datetime

class OfficeTypeSchema(BaseORM):
    id: int = Field(validation_alias="id_office_type")
    office_type_name: str
    created_on: datetime
    updated_on: datetime

class CompanyTypeSchema(BaseORM):
    id: int = Field(validation_alias="id_company_type")
    company_type_name: str
    created_on: datetime
    updated_on: datetime
    
class OfficeBase(BaseORM):
    office_name: str
    # IDs
    idcompany: Optional[int] = None
    idpartner: Optional[int] = None
    id_city: Optional[int] = None
    id_state: Optional[int] = None
    id_country: Optional[int] = None
    id_office_type: Optional[int] = None
    # Names (from frontend)
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    office_type: Optional[str] = None
    # Other fields
    address: Optional[str] = None
    pincode: Optional[str] = None
    status_flag: Optional[int] = 1

class OfficeSchema(OfficeBase):
    id: int = Field(validation_alias="idoffice")
    city_name: Optional[str] = None
    state_name: Optional[str] = None
    country_name: Optional[str] = None
    created_on: datetime
    updated_on: datetime

class ContactBase(BaseORM):
    idoffice: int
    idcompany: Optional[int] = None
    idpartner: Optional[int] = None
    id_salutation: Optional[int] = None
    id_designation: Optional[int] = None
    id_department: Optional[int] = None
    first_name: Optional[str] = "Unknown"
    last_name: Optional[str] = None
    office_email: Optional[str] = None
    personal_email: Optional[str] = None
    phone_number: Optional[str] = None
    mobile_number_1: Optional[str] = None
    description: Optional[str] = None
    # Names (from frontend for auto-mapping)
    salutation_name: Optional[str] = None
    designation_name: Optional[str] = None
    department_name: Optional[str] = None
    status_flag: Optional[int] = 1

class ContactSchema(ContactBase):
    id: int = Field(validation_alias="idcontact")
    salutation_name: Optional[str] = None
    designation_name: Optional[str] = None
    department_name: Optional[str] = None
    created_on: datetime
    updated_on: datetime
class OfficeBase(BaseORM):
    office_name: str
    # IDs for incoming data (POST/PUT)
    idcompany: Optional[int] = None
    idpartner: Optional[int] = None
    id_city: Optional[int] = None
    id_state: Optional[int] = None
    id_country: Optional[int] = None
    id_office_type: Optional[int] = None
    
    # Other fields
    address: Optional[str] = None
    pincode: Optional[str] = None
    status_flag: Optional[int] = 1

class OfficeSchema(OfficeBase):
    id: int = Field(validation_alias="idoffice")
    
    # CHANGE THESE: Use the actual Schema classes instead of Optional[str]
    # This allows Pydantic to "reach into" the DB object and find 'city_name', etc.
    city: Optional[CitySchema] = None
    state: Optional[StateSchema] = None
    country: Optional[CountrySchema] = None
    
    # You can keep these if you are manually mapping them in your route
    city_name: Optional[str] = None
    state_name: Optional[str] = None
    country_name: Optional[str] = None
    
    created_on: datetime
    updated_on: datetime

class CompanyBase(BaseORM):
    idm_company: Optional[int] = None
    company_name: str
    industry_id: Optional[int] = None
    currency_id: Optional[int] = None
    company_type: Optional[str] = None
    id_company_type: Optional[int] = None
    # Names (from frontend)
    industry_name: Optional[str] = None
    currency_code: Optional[str] = None
    # Nested data for combined save
    offices: List[OfficeBase] = []
    contacts: List[ContactBase] = []
    status_flag: Optional[int] = 1

class CompanySchema(CompanyBase):
    id: int = Field(validation_alias="idcompany")
    created_on: datetime
    updated_on: datetime
    offices: List[OfficeSchema] = []
    contacts: List[ContactSchema] = []

class PartnerBase(BaseORM):
    id_mpartner: Optional[int] = None
    partner_name: str
    industry_id: Optional[int] = None
    currency_id: Optional[int] = None
    industry_name: Optional[str] = None
    currency_code: Optional[str] = None
    email_broadcast: Optional[str] = None
    website_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    gst: Optional[str] = None
    pan: Optional[str] = None
    partner_revenue: Optional[Decimal] = None
    employee_count: Optional[int] = None
    recruiter_count: Optional[int] = None
    turnover_last_3yrs: Optional[Decimal] = None
    current_turnover: Optional[Decimal] = None
    turnover_amount: Optional[Decimal] = None
    annual_revenue: Optional[Decimal] = None
    c2h_percentage: Optional[Decimal] = None
    c2c_applicable: Optional[int] = None
    top_skills: Optional[str] = None
    # Nested data for combined save
    offices: List[OfficeBase] = []
    contacts: List[ContactBase] = []
    status_flag: Optional[int] = 1

    @field_validator(
        "partner_revenue", "employee_count", "recruiter_count", 
        "turnover_last_3yrs", "current_turnover", "turnover_amount", 
        "annual_revenue", "c2h_percentage", "c2c_applicable", 
        mode="before"
    )
    @classmethod
    def empty_string_to_none(cls, v: Any) -> Any:
        if v == "" or v is None:
            return None
        return v
class CVSchema(CVBase):
    id_cv: Optional[int] = Field(None, validation_alias="id")
 
    created_on: Optional[datetime]
    updated_on: Optional[datetime]
class PartnerSchema(PartnerBase):
    id: int = Field(validation_alias="idpartner")
    created_on: datetime
    updated_on: datetime
    offices: List[OfficeSchema] = []
    contacts: List[ContactSchema] = []

class MCompanySchema(MasterBase):
    id: int = Field(validation_alias="id_mcompany")
    company_name: str
    created_on: datetime
    updated_on: datetime

class MPartnerSchema(MasterBase):
    id: int = Field(validation_alias="id_mpartner")
    partner_name: str
    created_on: datetime
    updated_on: datetime

class JDResumeMatchSchema(BaseORM):
    id: int
    resume_id: Optional[int] = None
    overall_score: Optional[Decimal] = None
    created_at: datetime

class ResumeUploadSchema(BaseORM):
    id: int
    file_path: Optional[str] = None
    upload_time: datetime

class ResumeStorageSchema(BaseORM):
    id: int
    candidate_id: Optional[int] = None
    parsed_data: Optional[str] = None
    uploaded_time: datetime

# --- Helper for Generic Master Data ---
def get_all_master(model, db: Session):
    return db.query(model).filter(model.status_flag == 1).all()

# --- Generic CRUD Helpers ---

def get_one(model, id_field, id_val, db: Session):
    obj = db.query(model).filter(getattr(model, id_field) == id_val).first()
    if not obj:
        raise HTTPException(status_code=404, detail=f"{model.__name__} not found")
    return obj

def create_one(model, data, db: Session):
    new_obj = model(**data.model_dump())
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)
    return new_obj

def update_one(model, id_field, id_val, data, db: Session):
    obj = get_one(model, id_field, id_val, db)
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(obj, key, value)
    db.commit()
    db.refresh(obj)
    return obj

def delete_one(model, id_field, id_val, db: Session, soft=True):
    obj = get_one(model, id_field, id_val, db)
    if soft and hasattr(obj, 'status_flag'):
        obj.status_flag = 0
        db.commit()
    else:
        db.delete(obj)
        db.commit()
    return {"status": "success", "message": f"{model.__name__} deleted"}

# --- Routes ---

# Roles
@router.get("/roles", response_model=List[RoleSchema])
def get_roles(db: Session = Depends(get_db)):
    return get_all_master(MRole, db)

@router.get("/roles/{id}", response_model=RoleSchema)
def get_role(id: int, db: Session = Depends(get_db)):
    return get_one(MRole, 'id_role', id, db)

@router.post("/roles", response_model=RoleSchema)
def create_role(data: MasterBase, db: Session = Depends(get_db)): # Assuming Role uses name too
    # Custom creation if needed, but generic works
    return create_one(MRole, data, db)

# Users
@router.get("/users")
def get_users(db: Session = Depends(get_db)):
    data = db.query(MUser).filter(MUser.status_flag == 1).all()
    return {"users": [UserSchema.model_validate(u) for u in data]}

@router.get("/users/{id}", response_model=UserSchema)
def get_user(id: int, db: Session = Depends(get_db)):
    return get_one(MUser, 'id_user', id, db)

# Skills
@router.get("/skills")
def get_skills(db: Session = Depends(get_db)):
    data = get_all_master(MSkill, db)
    return {"skills": [SkillSchema.model_validate(i) for i in data]}

@router.post("/skills", response_model=SkillSchema)
def create_skill(name: str = Query(...), display_name: Optional[str] = Query(None), db: Session = Depends(get_db)):
    # Check if already exists
    existing = db.query(MSkill).filter(MSkill.skill_name == name).first()
    if existing:
        return existing
    new_obj = MSkill(
        skill_name=name, 
        display_name=display_name or name.title(),
        status_flag=1
    )
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)
    return new_obj

# Master Companies (Explicit Routes)
@router.get("/master-companies")
def get_m_companies(db: Session = Depends(get_db)):
    data = get_all_master(MCompany, db)
    return {"companies": data}

@router.post("/master-companies", response_model=MCompanySchema)
def create_m_company(data: MasterBase, db: Session = Depends(get_db)):
    return create_one(MCompany, data, db)

# Industries
@router.get("/industries")
def get_industries(db: Session = Depends(get_db)):
    data = get_all_master(MIndustry, db)
    return {"industries": [IndustrySchema.model_validate(i) for i in data]}

@router.post("/industries", response_model=IndustrySchema)
def create_industry(data: MasterBase, name: str = Query(...), db: Session = Depends(get_db)):
    # Using Query for simple names if needed, but MasterBase is better for JSON
    new_obj = MIndustry(industry_name=name, status_flag=1)
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)
    return new_obj

@router.get("/industries/{id}", response_model=IndustrySchema)
def get_industry(id: int, db: Session = Depends(get_db)):
    return get_one(MIndustry, 'id_industry', id, db)

# Company Types
@router.get("/company-types")
def get_company_types(db: Session = Depends(get_db)):
    data = get_all_master(MCompanyType, db)
    return {"companyTypes": [CompanyTypeSchema.model_validate(i) for i in data]}

@router.post("/company-types", response_model=CompanyTypeSchema)
def create_company_type(name: str = Query(...), db: Session = Depends(get_db)):
    new_obj = MCompanyType(company_type_name=name, status_flag=1)
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)
    return new_obj

@router.get("/company-types/{id}", response_model=CompanyTypeSchema)
def get_company_type(id: int, db: Session = Depends(get_db)):
    return get_one(MCompanyType, 'id_company_type', id, db)

@router.put("/company-types/{id}", response_model=CompanyTypeSchema)
def update_company_type(id: int, name: str = Query(...), db: Session = Depends(get_db)):
    obj = get_one(MCompanyType, 'id_company_type', id, db)
    obj.company_type_name = name
    db.commit()
    db.refresh(obj)
    return obj

@router.delete("/company-types/{id}")
def delete_company_type(id: int, db: Session = Depends(get_db)):
    return delete_one(MCompanyType, 'id_company_type', id, db)

# Office Types
@router.get("/office-types")
def get_office_types(db: Session = Depends(get_db)):
    data = get_all_master(MOfficeType, db)
    return {"officeTypes": [OfficeTypeSchema.model_validate(i) for i in data]}

@router.post("/office-types", response_model=OfficeTypeSchema)
def create_office_type(name: str = Query(...), db: Session = Depends(get_db)):
    new_obj = MOfficeType(office_type_name=name, status_flag=1)
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)
    return new_obj

@router.get("/office-types/{id}", response_model=OfficeTypeSchema)
def get_office_type(id: int, db: Session = Depends(get_db)):
    return get_one(MOfficeType, 'id_office_type', id, db)

@router.put("/office-types/{id}", response_model=OfficeTypeSchema)
def update_office_type(id: int, name: str = Query(...), db: Session = Depends(get_db)):
    obj = get_one(MOfficeType, 'id_office_type', id, db)
    obj.office_type_name = name
    db.commit()
    db.refresh(obj)
    return obj

@router.delete("/office-types/{id}")
def delete_office_type(id: int, db: Session = Depends(get_db)):
    return delete_one(MOfficeType, 'id_office_type', id, db)


# Currencies
@router.get("/currencies")
def get_currencies(db: Session = Depends(get_db)):
    data = get_all_master(MCurrency, db)
    return {"currencies": [CurrencySchema.model_validate(i) for i in data]}

@router.post("/currencies", response_model=CurrencySchema)
def create_currency(name: str = Query(...), code: str = Query(...), db: Session = Depends(get_db)):
    new_obj = MCurrency(currency_name=name, currency_code=code, status_flag=1)
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)
    return new_obj

@router.get("/currencies/{id}", response_model=CurrencySchema)
def get_currency(id: int, db: Session = Depends(get_db)):
    return get_one(MCurrency, 'id_currency', id, db)

# Timezones
@router.get("/timezones")
def get_timezones(db: Session = Depends(get_db)):
    data = get_all_master(MTimezone, db)
    return {"timezones": [TimezoneSchema.model_validate(i) for i in data]}

@router.post("/timezones", response_model=TimezoneSchema)
def create_timezone(name: str = Query(...), db: Session = Depends(get_db)):
    new_obj = MTimezone(timezone_name=name, status_flag=1)
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)
    return new_obj

# Countries
@router.get("/countries")
def get_countries(db: Session = Depends(get_db)):
    data = get_all_master(MCountry, db)
    return {"countries": [CountrySchema.model_validate(i) for i in data]}

# States
@router.get("/states")
def get_states(country_id: Optional[int] = Query(None, alias="countryId"), db: Session = Depends(get_db)):
    query = db.query(MState).filter(MState.status_flag == 1)
    if country_id:
        query = query.filter(MState.id_country == country_id)
    data = query.all()
    return {"states": [StateSchema.model_validate(i) for i in data]}

# Cities
@router.get("/cities")
def get_cities(state_id: Optional[int] = Query(None, alias="stateId"), db: Session = Depends(get_db)):
    query = db.query(MCity).filter(MCity.status_flag == 1)
    if state_id:
        query = query.filter(MCity.id_state == state_id)
    data = query.all()
    return {"cities": [CitySchema.model_validate(i) for i in data]}



# Companies
@router.get("/companies")
def get_companies(db: Session = Depends(get_db)):
    data = db.query(Company).filter(Company.status_flag == 1).all()
    return {"companies": data}
@router.post("/companies", response_model=CompanySchema)
def create_company(data: CompanyBase, db: Session = Depends(get_db)):
    company_dict = data.model_dump()
    offices_data = company_dict.pop("offices", [])
    contacts_data = company_dict.pop("contacts", [])

    # ===============================
    # 1. AUTO MAP COMPANY MASTER DATA
    # ===============================
    if not company_dict.get('idm_company') and company_dict.get('company_name'):
        master = db.query(MCompany).filter(
            MCompany.company_name == company_dict['company_name']
        ).first()
        if master:
            company_dict['idm_company'] = master.id_mcompany

    if not company_dict.get('id_company_type') and company_dict.get('company_type'):
        ctype = db.query(MCompanyType).filter(
            MCompanyType.company_type_name == company_dict['company_type']
        ).first()
        if ctype:
            company_dict['id_company_type'] = ctype.id_company_type

    if not company_dict.get('industry_id') and company_dict.get('industry_name'):
        ind = db.query(MIndustry).filter(
            MIndustry.industry_name == company_dict['industry_name']
        ).first()
        if ind:
            company_dict['industry_id'] = ind.id_industry

    if not company_dict.get('currency_id') and company_dict.get('currency_code'):
        curr = db.query(MCurrency).filter(
            MCurrency.currency_code == company_dict['currency_code']
        ).first()
        if curr:
            company_dict['currency_id'] = curr.id_currency

    if not company_dict.get('idm_company'):
        raise HTTPException(status_code=400, detail="Master Company selection is required.")

    # ===============================
    # 2. SAVE COMPANY
    # ===============================
    new_company = Company(**company_dict)
    db.add(new_company)
    db.commit()
    db.refresh(new_company)

    # ===============================
    # 3. SAVE OFFICES (CLEAN + SAFE)
    # ===============================
    saved_offices = []

    for o_data in offices_data:
        o_data['idcompany'] = new_company.idcompany

        # ---- ID MAPPING ----
        if not o_data.get('id_office_type') and o_data.get('office_type'):
            otype = db.query(MOfficeType).filter(
                MOfficeType.office_type_name == o_data['office_type']
            ).first()
            if otype:
                o_data['id_office_type'] = otype.id_office_type

        # 🚨 FINAL CHECK (IMPORTANT)
        if not o_data.get('id_office_type'):
            raise HTTPException(
                status_code=400,
                detail="Office Type is required (id_office_type missing)"
            )

        if not o_data.get('id_country') and o_data.get('country'):
            country = db.query(MCountry).filter(
                MCountry.country_name == o_data['country']
            ).first()
            if country:
                o_data['id_country'] = country.id_country

        if not o_data.get('id_state') and o_data.get('state'):
            state = db.query(MState).filter(
                MState.state_name == o_data['state']
            ).first()
            if state:
                o_data['id_state'] = state.id_state

        if not o_data.get('id_city') and o_data.get('city'):
            city = db.query(MCity).filter(
                MCity.city_name == o_data['city']
            ).first()
            if city:
                o_data['id_city'] = city.id_city

        # ---- CLEAN DATA (ONLY REQUIRED FIELDS) ----
        clean_office = {
            "idcompany": new_company.idcompany,
            "office_name": o_data.get("office_name"),
            "id_city": o_data.get("id_city"),
            "id_state": o_data.get("id_state"),
            "id_country": o_data.get("id_country"),
            "id_office_type": o_data.get("id_office_type"),
            "address": o_data.get("address"),
            "pincode": o_data.get("pincode"),
            "status_flag": 1
        }

        new_office = Office(**clean_office)
        db.add(new_office)
        db.flush()  # get idoffice
        saved_offices.append(new_office)

    db.commit()

    # ===============================
    # 4. SAVE CONTACTS (CLEAN + SAFE)
    # ===============================
    for c_data in contacts_data:
        c_data['idcompany'] = new_company.idcompany

        # Assign office
        if saved_offices:
            c_data['idoffice'] = saved_offices[0].idoffice

        # ---- MAP MASTER DATA ----
        if not c_data.get('id_designation') and c_data.get('designation_name'):
            d = db.query(MDesignation).filter(
                MDesignation.designation_name == c_data['designation_name']
            ).first()
            if d:
                c_data['id_designation'] = d.id_designation

        if not c_data.get('id_department') and c_data.get('department_name'):
            dep = db.query(MDepartment).filter(
                MDepartment.department_name == c_data['department_name']
            ).first()
            if dep:
                c_data['id_department'] = dep.id_department

        if not c_data.get('id_salutation') and c_data.get('salutation_name'):
            sal = db.query(MSalutation).filter(
                MSalutation.salutation_name == c_data['salutation_name']
            ).first()
            if sal:
                c_data['id_salutation'] = sal.id_salutation
        if not c_data.get("timezone_id") and c_data.get("timezone_name"):
            tz = db.query(MTimezone).filter(
                MTimezone.timezone_name == c_data["timezone_name"]
            ).first()
            if tz:
                c_data["timezone_id"] = tz.id_timezone

        # ---- CLEAN CONTACT DATA ----
        # clean_contact = {
        #     "idcompany": new_company.idcompany,
        #     "idoffice": c_data.get("idoffice"),
        #     "first_name": c_data.get("first_name"),
        #     "last_name": c_data.get("last_name"),
        #     "office_email": c_data.get("office_email"),
        #     "personal_email": c_data.get("personal_email"),
        #     "std_code": c_data.get("std_code"),
        #     "phone_number": c_data.get("phone_number"),
        #     "mobile_number_1": c_data.get("mobile_number_1"),
        #     "id_designation": c_data.get("id_designation"),
        #     "id_department": c_data.get("id_department"),
        #     "id_salutation": c_data.get("id_salutation"),
        #     "working_time": c_data.get("working_time"),
        #     "timezone": c_data.get("timezone"),
        #     "description": c_data.get("description"),
        #     "status_flag": 1
        # }
        clean_contact = {
            "idcompany": new_company.idcompany,
            "idoffice": c_data.get("idoffice"),

            "first_name": c_data.get("first_name"),
            "last_name": c_data.get("last_name"),

            "office_email": c_data.get("office_email"),
            "personal_email": c_data.get("personal_email"),

            "std_code": c_data.get("std_code"),
            "phone_number": c_data.get("phone_number"),
            "mobile_number_1": c_data.get("mobile_number_1"),

            "id_designation": c_data.get("id_designation"),
            "id_department": c_data.get("id_department"),
            "id_salutation": c_data.get("id_salutation"),

            # ✅ ADD HERE
            "timezone_id": c_data.get("timezone_id"),
            "working_time": c_data.get("working_time"),

            "description": c_data.get("description"),
            "status_flag": 1
        }

        new_contact = Contact(**clean_contact)
        db.add(new_contact)

    db.commit()

    db.refresh(new_company)
      # ===============================
    # 5. FIX RESPONSE (IMPORTANT)
    # # ===============================
    for office in new_company.offices:
        office.city_name = office.city.city_name if office.city else None
        office.state_name = office.state.state_name if office.state else None
        office.country_name = office.country.country_name if office.country else None

    return new_company
# @router.post("/companies", response_model=CompanySchema)
# def create_company(data: CompanyBase, db: Session = Depends(get_db)):
#     company_dict = data.model_dump()
#     offices_data = company_dict.pop("offices", [])
#     contacts_data = company_dict.pop("contacts", [])
    
#     # --- Auto-map Company IDs ---
#     if not company_dict.get('idm_company') and company_dict.get('company_name'):
#         master = db.query(MCompany).filter(MCompany.company_name == company_dict['company_name']).first()
#         if master:
#             company_dict['idm_company'] = master.id_mcompany
            
#     if not company_dict.get('id_company_type') and company_dict.get('company_type'):
#         ctype = db.query(MCompanyType).filter(MCompanyType.company_type_name == company_dict['company_type']).first()
#         if ctype:
#             company_dict['id_company_type'] = ctype.id_company_type
            
#     if not company_dict.get('industry_id') and company_dict.get('industry_name'):
#         ind = db.query(MIndustry).filter(MIndustry.industry_name == company_dict['industry_name']).first()
#         if ind:
#             company_dict['industry_id'] = ind.id_industry
            
#     if not company_dict.get('currency_id') and company_dict.get('currency_code'):
#         curr = db.query(MCurrency).filter(MCurrency.currency_code == company_dict['currency_code']).first()
#         if curr:
#             company_dict['currency_id'] = curr.id_currency

#     if not company_dict.get('idm_company'):
#         raise HTTPException(status_code=400, detail="Master Company selection is required.")

#     # 1. Save Company
#     new_company = Company(**company_dict)
#     db.add(new_company)
#     db.commit()
#     db.refresh(new_company)

#     # 2. Save Offices
#     for o_data in offices_data:
#         o_data['idcompany'] = new_company.idcompany
#         # Reuse mapping logic here or call a helper
#         if not o_data.get('id_office_type') and o_data.get('office_type'):
#             otype = db.query(MOfficeType).filter(MOfficeType.office_type_name == o_data['office_type']).first()
#             if otype: o_data['id_office_type'] = otype.id_office_type
#     # 2. Save Offices
# saved_offices = []

# for o_data in offices_data:
#     o_data['idcompany'] = new_company.idcompany

#     # ===============================
#     # ✅ ADD THIS BLOCK (ID MAPPING)
#     # ===============================

#     # Office Type Mapping
#     if not o_data.get('id_office_type') and o_data.get('office_type'):
#         otype = db.query(MOfficeType).filter(
#             MOfficeType.office_type_name == o_data['office_type']
#         ).first()
#         if otype:
#             o_data['id_office_type'] = otype.id_office_type

#     # Country Mapping
#     if not o_data.get('id_country') and o_data.get('country'):
#         country = db.query(MCountry).filter(
#             MCountry.country_name == o_data['country']
#         ).first()
#         if country:
#             o_data['id_country'] = country.id_country

#     # State Mapping
#     if not o_data.get('id_state') and o_data.get('state'):
#         state = db.query(MState).filter(
#             MState.state_name == o_data['state']
#         ).first()
#         if state:
#             o_data['id_state'] = state.id_state

#     # City Mapping
#     if not o_data.get('id_city') and o_data.get('city'):
#         city = db.query(MCity).filter(
#             MCity.city_name == o_data['city']
#         ).first()
#         if city:
#             o_data['id_city'] = city.id_city

#     # ===============================
#     # ❌ REMOVE STRING FIELDS (VERY IMPORTANT)
#     # ===============================
#     o_data.pop("office_type", None)
#     o_data.pop("country", None)
#     o_data.pop("state", None)
#     o_data.pop("city", None)

#     # ===============================
#     # ✅ CREATE OFFICE
#     # ===============================
#     new_office = Office(**o_data)
#     db.add(new_office)
#     db.flush()  # ✅ get idoffice

#     saved_offices.append(new_office)

#     db.commit()
#     # 3. Save Contacts
#     for idx, c_data in enumerate(contacts_data):
#         c_data['idcompany'] = new_company.idcompany
#         # Assign office automatically
#         if saved_offices:
#             c_data['idoffice'] = saved_offices[0].idoffice
#         c_data.pop("city", None)
#         c_data.pop("state", None)
#         c_data.pop("country", None)
#         new_contact = Contact(**c_data)
#         db.add(new_contact)
#         db.commit()           
#         # Mapping city/state/country...
#         if not o_data.get('id_country') and o_data.get('country'):
#             c = db.query(MCountry).filter(MCountry.country_name == o_data['country']).first()
#             if c: o_data['id_country'] = c.id_country

#         new_office = Office(**o_data)
#         db.add(new_office)
    
#     db.commit()
#     db.refresh(new_company)
# return new_company

@router.get("/companies/{id}", response_model=CompanySchema)
def get_company(id: int, db: Session = Depends(get_db)):
    return get_one(Company, 'idcompany', id, db)

@router.put("/companies/{id}", response_model=CompanySchema)
def update_company(id: int, data: CompanyBase, db: Session = Depends(get_db)):
    return update_one(Company, 'idcompany', id, data, db)

@router.delete("/companies/{id}")
def delete_company(id: int, db: Session = Depends(get_db)):
    # 1. Archive the company
    response = delete_one(Company, 'idcompany', id, db)
    
    # 2. Archive all related offices
    db.query(Office).filter(Office.idcompany == id).update({"status_flag": 0}, synchronize_session=False)
    
    # 3. Archive all related contacts
    db.query(Contact).filter(Contact.idcompany == id).update({"status_flag": 0}, synchronize_session=False)
    
    db.commit()
    return response

@router.get("/customers/{id}", response_model=CompanySchema)
def get_customer(id: int, db: Session = Depends(get_db)):
    return get_company(id, db)

@router.put("/customers/{id}", response_model=CompanySchema)
def update_customer(id: int, data: CompanyBase, db: Session = Depends(get_db)):
    return update_company(id, data, db)

@router.delete("/customers/{id}")
def delete_customer(id: int, db: Session = Depends(get_db)):
    return delete_company(id, db)

# Alias for Frontend (Customers)
@router.get("/customers")
def get_customers(db: Session = Depends(get_db)):
    data = db.query(Company).filter(Company.status_flag == 1).all()
    return {"customers": data}

@router.post("/customers", response_model=CompanySchema)
def create_customer(data: CompanyBase, db: Session = Depends(get_db)):
    return create_company(data, db)

@router.get("/customers/{id}", response_model=CompanySchema)
def get_customer(id: int, db: Session = Depends(get_db)):
    return get_company(id, db)

# Partners
@router.get("/partners")
def get_partners(db: Session = Depends(get_db)):
    data = db.query(Partner).filter(Partner.status_flag == 1).all()
    return {"partners": data}

@router.post("/partners", response_model=PartnerSchema)
def create_partner(data: PartnerBase, db: Session = Depends(get_db)):
    partner_dict = data.model_dump()
    offices_data = partner_dict.pop("offices", [])
    contacts_data = partner_dict.pop("contacts", [])

    # --- Auto-map Partner Master Data ---
    if not partner_dict.get('id_mpartner') and partner_dict.get('partner_name'):
        master = db.query(MPartner).filter(MPartner.partner_name == partner_dict['partner_name']).first()
        if master:
            partner_dict['id_mpartner'] = master.id_mpartner
            
    if not partner_dict.get('industry_id') and partner_dict.get('industry_name'):
        ind = db.query(MIndustry).filter(MIndustry.industry_name == partner_dict['industry_name']).first()
        if ind:
            partner_dict['industry_id'] = ind.id_industry
            
    if not partner_dict.get('currency_id') and partner_dict.get('currency_code'):
        curr = db.query(MCurrency).filter(MCurrency.currency_code == partner_dict['currency_code']).first()
        if curr:
            partner_dict['currency_id'] = curr.id_currency

    # 1. Save Partner
    new_partner = Partner(**partner_dict)
    db.add(new_partner)
    db.commit()
    db.refresh(new_partner)

    # 2. Save Offices
    saved_offices = []
    for o_data in offices_data:
        o_data['idpartner'] = new_partner.idpartner
        
        # Map Office Type
        if not o_data.get('id_office_type') and o_data.get('office_type'):
            otype = db.query(MOfficeType).filter(MOfficeType.office_type_name == o_data['office_type']).first()
            if otype: o_data['id_office_type'] = otype.id_office_type
            
        # Map Locations
        if not o_data.get('id_country') and o_data.get('country'):
            c = db.query(MCountry).filter(MCountry.country_name == o_data['country']).first()
            if c: o_data['id_country'] = c.id_country
        if not o_data.get('id_state') and o_data.get('state'):
            s = db.query(MState).filter(MState.state_name == o_data['state']).first()
            if s: o_data['id_state'] = s.id_state
        if not o_data.get('id_city') and o_data.get('city'):
            ci = db.query(MCity).filter(MCity.city_name == o_data['city']).first()
            if ci: o_data['id_city'] = ci.id_city

        # Clean string fields
        o_data.pop("office_type", None)
        o_data.pop("city", None)
        o_data.pop("state", None)
        o_data.pop("country", None)

        new_office = Office(**o_data)
        db.add(new_office)
        db.flush()
        saved_offices.append(new_office)

    db.commit()

    # 3. Save Contacts
    for c_data in contacts_data:
        c_data['idpartner'] = new_partner.idpartner
        if saved_offices:
            c_data['idoffice'] = saved_offices[0].idoffice

        # Map Master Data
        if not c_data.get('id_designation') and c_data.get('designation_name'):
            d = db.query(MDesignation).filter(MDesignation.designation_name == c_data['designation_name']).first()
            if d: c_data['id_designation'] = d.id_designation
        if not c_data.get('id_department') and c_data.get('department_name'):
            dep = db.query(MDepartment).filter(MDepartment.department_name == c_data['department_name']).first()
            if dep: c_data['id_department'] = dep.id_department
        if not c_data.get('id_salutation') and c_data.get('salutation_name'):
            sal = db.query(MSalutation).filter(MSalutation.salutation_name == c_data['salutation_name']).first()
            if sal: c_data['id_salutation'] = sal.id_salutation

        # Clean string fields
        c_data.pop("salutation_name", None)
        c_data.pop("designation_name", None)
        c_data.pop("department_name", None)

        new_contact = Contact(**c_data)
        db.add(new_contact)

    db.commit()
    db.refresh(new_partner)
    return new_partner

@router.get("/partners/{id}", response_model=PartnerSchema)
def get_partner(id: int, db: Session = Depends(get_db)):
    return get_one(Partner, 'idpartner', id, db)

@router.put("/partners/{id}", response_model=PartnerSchema)
def update_partner(id: int, data: PartnerBase, db: Session = Depends(get_db)):
    return update_one(Partner, 'idpartner', id, data, db)

@router.delete("/partners/{id}")
def delete_partner(id: int, db: Session = Depends(get_db)):
    return delete_one(Partner, 'idpartner', id, db)

# Offices
@router.get("/offices")
def get_offices(company_id: Optional[int] = Query(None, alias="countryId"), 
                partner_id: Optional[int] = Query(None, alias="partnerId"), 
                db: Session = Depends(get_db)):
    query = db.query(Office).filter(Office.status_flag == 1)
    if company_id:
        query = query.filter(Office.idcompany == company_id)
    if partner_id:
        query = query.filter(Office.idpartner == partner_id)
    return {"offices": query.all()}

# @router.post("/offices", response_model=OfficeSchema)
# def create_office(data: OfficeBase, db: Session = Depends(get_db)):
#     office_data = data.model_dump()
    
#     # Auto-map id_office_type
#     if not office_data.get('id_office_type') and office_data.get('office_type'):
#         otype = db.query(MOfficeType).filter(MOfficeType.office_type_name == data.office_type).first()
#         if otype:
#             office_data['id_office_type'] = otype.id_office_type
            
#     # Auto-map identifiers from names for city, state, country if needed
#     if not office_data.get('id_city') and office_data.get('city_name'):
#         city = db.query(MCity).filter(MCity.city_name == data.city_name).first()
#         if city:
#             office_data['id_city'] = city.id_city
            
#     if not office_data.get('id_state') and office_data.get('state_name'):
#         state = db.query(MState).filter(MState.state_name == data.state_name).first()
#         if state:
#             office_data['id_state'] = state.id_state
            
#     if not office_data.get('id_country') and office_data.get('country_name'):
#         country = db.query(MCountry).filter(MCountry.country_name == data.country_name).first()
#         if country:
#             office_data['id_country'] = country.id_country

#     new_obj = Office(**office_data)
#     db.add(new_obj)
#     db.commit()
#     db.refresh(new_obj)
#     return new_obj
@router.post("/offices", response_model=OfficeSchema)
def create_office(data: OfficeBase, db: Session = Depends(get_db)):
    office_data = data.model_dump()

    # =========================
    # ✅ OFFICE TYPE
    # =========================
    if not office_data.get('id_office_type') and office_data.get('office_type'):
        otype = db.query(MOfficeType).filter(
            MOfficeType.office_type_name == office_data['office_type']
        ).first()
        if otype:
            office_data['id_office_type'] = otype.id_office_type

    # =========================
    # ✅ COUNTRY
    # =========================
    if not office_data.get('id_country') and office_data.get('country'):
        country = db.query(MCountry).filter(
            MCountry.country_name == office_data['country']
        ).first()
        if country:
            office_data['id_country'] = country.id_country

    # =========================
    # ✅ STATE
    # =========================
    if not office_data.get('id_state') and office_data.get('state'):
        state = db.query(MState).filter(
            MState.state_name == office_data['state']
        ).first()
        if state:
            office_data['id_state'] = state.id_state

    # =========================
    # ✅ CITY
    # =========================
    if not office_data.get('id_city') and office_data.get('city'):
        city = db.query(MCity).filter(
            MCity.city_name == office_data['city']
        ).first()
        if city:
            office_data['id_city'] = city.id_city

  
    # =========================
    # ❗ VALIDATIONS
    # =========================

    if not office_data.get('office_name'):
        raise HTTPException(status_code=400, detail="Office name is required")

    if not office_data.get('id_country'):
        raise HTTPException(status_code=400, detail="Invalid country")

    if not office_data.get('id_state'):
        raise HTTPException(status_code=400, detail="Invalid state")

    if not office_data.get('id_city'):
        raise HTTPException(status_code=400, detail="Invalid city")

    if not office_data.get('id_office_type'):
        raise HTTPException(status_code=400, detail="Invalid office type")

    # =========================
    # ❗ COMPANY / PARTNER CHECK
    # =========================
    if not office_data.get('idcompany') and not office_data.get('idpartner'):
        raise HTTPException(
            status_code=400,
            detail="Either company or partner must be provided"
        )

    # =========================
    # 🚀 INSERT
    # =========================
    new_office = Office(**office_data)
    db.add(new_office)
    db.commit()
    db.refresh(new_office)

    return new_office

@router.get("/offices/{id}", response_model=OfficeSchema)
def get_office(id: int, db: Session = Depends(get_db)):
    return get_one(Office, 'idoffice', id, db)

@router.put("/offices/{id}", response_model=OfficeSchema)
def update_office(id: int, data: OfficeBase, db: Session = Depends(get_db)):
    return update_one(Office, 'idoffice', id, data, db)

@router.delete("/offices/{id}")
def delete_office(id: int, db: Session = Depends(get_db)):
    return delete_one(Office, 'idoffice', id, db)

# Contacts
@router.get("/contacts")
def get_contacts(company_id: Optional[int] = Query(None, alias="companyId"), 
                 partner_id: Optional[int] = Query(None, alias="partnerId"), 
                 office_id: Optional[int] = Query(None, alias="officeId"), 
                 db: Session = Depends(get_db)):
    query = db.query(Contact).filter(Contact.status_flag == 1)
    if company_id:
        query = query.filter(Contact.idcompany == company_id)
    if partner_id:
        query = query.filter(Contact.idpartner == partner_id)
    if office_id:
        query = query.filter(Contact.idoffice == office_id)
    return {"contacts": query.all()}

# @router.post("/contacts", response_model=ContactSchema)
# def create_contact(data: ContactBase, db: Session = Depends(get_db)):
#     return create_one(Contact, data, db)
@router.post("/contacts", response_model=ContactSchema)
def create_contact(data: ContactBase, db: Session = Depends(get_db)):
    contact_data = data.model_dump()

    # ✅ SALUTATION mapping
    if not contact_data.get('id_salutation') and contact_data.get('salutation_name'):
        sal = db.query(MSalutation).filter(
            MSalutation.salutation_name == contact_data['salutation_name']
        ).first()
        if sal:
            contact_data['id_salutation'] = sal.id_salutation

    # ✅ DESIGNATION mapping
    if not contact_data.get('id_designation') and contact_data.get('designation_name'):
        des = db.query(MDesignation).filter(
            MDesignation.designation_name == contact_data['designation_name']
        ).first()
        if des:
            contact_data['id_designation'] = des.id_designation

    # ✅ DEPARTMENT mapping
    if not contact_data.get('id_department') and contact_data.get('department_name'):
        dept = db.query(MDepartment).filter(
            MDepartment.department_name == contact_data['department_name']
        ).first()
        if dept:
            contact_data['id_department'] = dept.id_department

    # ❗ VALIDATION
    if not contact_data.get('id_salutation'):
        raise HTTPException(status_code=400, detail="Invalid salutation")

    if not contact_data.get('id_designation'):
        raise HTTPException(status_code=400, detail="Invalid designation")

    if not contact_data.get('id_department'):
        raise HTTPException(status_code=400, detail="Invalid department")

    # ❗ Ensure office exists
    office = db.query(Office).filter(Office.idoffice == contact_data['idoffice']).first()
    if not office:
        raise HTTPException(status_code=400, detail="Invalid office ID")

    new_obj = Contact(**contact_data)
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)

    return new_obj
    
@router.get("/contacts/{id}", response_model=ContactSchema)
def get_contact(id: int, db: Session = Depends(get_db)):
    return get_one(Contact, 'idcontact', id, db)

@router.put("/contacts/{id}", response_model=ContactSchema)
def update_contact(id: int, data: ContactBase, db: Session = Depends(get_db)):
    return update_one(Contact, 'idcontact', id, data, db)

@router.delete("/contacts/{id}")
def delete_contact(id: int, db: Session = Depends(get_db)):
    return delete_one(Contact, 'idcontact', id, soft=True)

# Salutations
@router.get("/salutations")
def get_salutations(db: Session = Depends(get_db)):
    data = get_all_master(MSalutation, db)
    return {"salutations": data}

@router.post("/salutations", response_model=SalutationSchema)
def create_salutation(name: str = Query(...), db: Session = Depends(get_db)):
    new_obj = MSalutation(salutation_name=name, status_flag=1)
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)
    return new_obj

# Departments
@router.get("/departments")
def get_departments(db: Session = Depends(get_db)):
    data = get_all_master(MDepartment, db)
    return {"departments": data}

@router.post("/departments", response_model=DepartmentSchema)
def create_department(name: str = Query(...), db: Session = Depends(get_db)):
    new_obj = MDepartment(department_name=name, status_flag=1)
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)
    return new_obj

# Designations
@router.get("/designations")
def get_designations(db: Session = Depends(get_db)):
    data = get_all_master(MDesignation, db)
    return {"designations": data}

@router.post("/designations", response_model=DesignationSchema)
def create_designation(name: str = Query(...), db: Session = Depends(get_db)):
    new_obj = MDesignation(designation_name=name, status_flag=1)
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)
    return new_obj

# Candidates
@router.get("/candidates", response_model=List[CandidateResponse])
def get_candidates(db: Session = Depends(get_db)):
    candidates = db.query(Candidate).all()
    results = []
    for c in candidates:
        obj = CandidateResponse.model_validate(c)
        if c.job_description:
            obj.job_position = c.job_description.years_of_experience # Or whatever field represents position
            obj.company_name = c.job_description.company_name
        results.append(obj)
    return results

@router.get("/candidates/{id}", response_model=CandidateSchema)
def get_candidate(id: int, db: Session = Depends(get_db)):
    return get_one(Candidate, 'id', id, db)

# CV Routes
@router.get("/cvs", response_model=List[CVSchema])
def get_cvs(db: Session = Depends(get_db)):
    from database.model_all import CV
    return db.query(CV).all()

@router.get("/cvs/{id}", response_model=CVSchema)
def get_cv(id: int, db: Session = Depends(get_db)):
    from database.model_all import CV
    return get_one(CV, 'id_cv', id, db)


# Job Descriptions
@router.get("/job-descriptions", response_model=List[JobDescriptionSchema])
def get_jds(db: Session = Depends(get_db)):
    return db.query(JobDescription).all()

@router.post("/job-descriptions", response_model=JobDescriptionSchema)
def create_jd(data: JobDescriptionBase, db: Session = Depends(get_db)):
    from database.model_all import MCompany
    new_data = data.model_dump()
    if new_data.get("idm_company") and not new_data.get("company_name"):
        company = db.query(MCompany).filter(MCompany.id_mcompany == new_data["idm_company"]).first()
        if company:
            new_data["company_name"] = company.company_name
    
    new_obj = JobDescription(**new_data)
    db.add(new_obj)
    db.commit()
    db.refresh(new_obj)
    return new_obj

@router.get("/job-descriptions/{id}", response_model=JobDescriptionSchema)
def get_jd(id: int, db: Session = Depends(get_db)):
    return get_one(JobDescription, 'idjob_description', id, db)

@router.put("/job-descriptions/{id}", response_model=JobDescriptionSchema)
def update_jd(id: int, data: JobDescriptionBase, db: Session = Depends(get_db)):
    from database.model_all import MCompany
    obj = get_one(JobDescription, 'id', id, db)
    update_data = data.model_dump(exclude_unset=True)
    
    if update_data.get("idm_company") and not update_data.get("company_name"):
        company = db.query(MCompany).filter(MCompany.id_mcompany == update_data["idm_company"]).first()
        if company:
            update_data["company_name"] = company.company_name

    for key, value in update_data.items():
        setattr(obj, key, value)
    db.commit()
    db.refresh(obj)
    return obj



# Resume Management
@router.get("/resume-matches", response_model=List[JDResumeMatchSchema])
def get_resume_matches(db: Session = Depends(get_db)):
    from database.model_all import JDResumeMatch
    return db.query(JDResumeMatch).all()

@router.get("/resume-uploads", response_model=List[ResumeUploadSchema])
def get_resume_uploads(db: Session = Depends(get_db)):
    from database.model_all import ResumeUpload
    return db.query(ResumeUpload).all()

# CV Routes
@router.post("/cvs", response_model=CVSchema)
def create_cv(data: CVBase, db: Session = Depends(get_db)):
    from database.model_all import CV, Candidate
    # Extract data excluding technical alias fields that don't exist in SQL model
    # Extract data
    cv_obj_data = data.model_dump(exclude={"years_of_experience", "created_by", "updated_by"})
    
    # Ensure total_experience is populated from alias if needed
    if data.years_of_experience is not None and (data.total_experience is None or data.total_experience == 0):
        cv_obj_data["total_experience"] = data.years_of_experience
        
    # ===============================
    # 🚨 REGISTER SKILLS IN M_SKILL
    # ===============================
    if data.skillset:
        # Split skills (could be list or comma-separated string)
        skills_to_process = []
        if isinstance(data.skillset, list):
            skills_to_process = data.skillset
        else:
            skills_to_process = [s.strip() for s in data.skillset.split(",") if s.strip()]

        for skill_name in skills_to_process:
            # Check if skill exists (case-insensitive check might be better, but exact for now)
            existing_skill = db.query(MSkill).filter(MSkill.skill_name == skill_name).first()
            if not existing_skill:
                new_skill_master = MSkill(
                    skill_name=skill_name,
                    display_name=skill_name.title(), # Default display name to title case
                    status_flag=1,
                    created_by=data.created_by or 1
                )
                db.add(new_skill_master)
        
        db.commit() # Save all new skills

    new_cv = CV(**cv_obj_data)
    db.add(new_cv)
    db.commit()
    db.refresh(new_cv)
    
    # Save to Candidate Table as well (mapping based on CV data)
    candidate_data = {
        "candidate_name": data.candidate_name,
        "experience": str(data.total_experience or (data.years_of_experience if hasattr(data, 'years_of_experience') else 0)),
        "score": data.score,
        "user_id": data.created_by or 1,
        "job_description_id": data.idjob_description
    }
    new_candidate = Candidate(**candidate_data)
    db.add(new_candidate)
    db.commit()
    
    return new_cv

@router.get("/resume-storage", response_model=List[ResumeStorageSchema])
def get_resume_storage(db: Session = Depends(get_db)):
    return db.query(Resume_Storage).all()

@router.get("/cvs/job/{jd_id}", response_model=List[CVSchema])
def get_cvs_by_job(jd_id: int, db: Session = Depends(get_db)):
    # Check both potential primary key names
    return db.query(CV).filter(CV.idjob_description == jd_id).all()

@router.get("/candidates/job/{jd_id}", response_model=List[CandidateSchema])
def get_candidates_by_job(jd_id: int, db: Session = Depends(get_db)):
    return db.query(Candidate).filter(Candidate.job_description_id == jd_id).all()

# Consolidated Master Data
@router.get("/all")
def get_all_master_data(db: Session = Depends(get_db)):
    """Consolidated endpoint for all master data for the frontend."""
    # Define a simple helper to get records by model
    def get_records(model, schema):
        data = db.query(model).filter(model.status_flag == 1).all()
        return [schema.model_validate(i) for i in data]

    return {
        "companies": get_records(MCompany, MCompanySchema),
        "partners": get_records(MPartner, MPartnerSchema),
        "industries": get_records(MIndustry, IndustrySchema),
        "currencies": get_records(MCurrency, CurrencySchema),
        "timezones": get_records(MTimezone, TimezoneSchema),
        "salutations": get_records(MSalutation, SalutationSchema),
        "departments": get_records(MDepartment, DepartmentSchema),
        "designations": get_records(MDesignation, DesignationSchema),
        "countries": get_records(MCountry, CountrySchema),
        "states": get_records(MState, StateSchema),
        "cities": get_records(MCity, CitySchema),
        "officeTypes": get_records(MOfficeType, OfficeTypeSchema),
        "companyTypes": get_records(MCompanyType, CompanyTypeSchema),
        "skills": get_records(MSkill, SkillSchema)
    }

