def json_structure():
    return {
        "name": "",
        "position": "",
        "summary": [],
        "professional_summary": {
            "years_of_experience": "",
            "experience": [
                {
                    "company": "",
                    "job_role": "",
                    "department": "",
                    "duration": "",
                    "project_description": [],
                    "roles_and_responsibilities": []
                }
            ]
        },
        "skills": [],
        "certifications": [],
        "education": [
            {
                "degree_name": "",  # Changed from "degree"
                "institute_name": "",  # Changed from "institute"
                "university_name": "",  # Changed from "university"
                "passout_year": ""  # Keep as is (matches)
            }
        ]
    }

from pydantic import BaseModel, EmailStr, HttpUrl
from typing import Optional, List
from datetime import datetime
from enum import Enum

class EntityType(str, Enum):
    COMPANY = "company"
    PARTNER = "partner"

class YesNo(str, Enum):
    YES = "yes"
    NO = "no"

class UserRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    EMPLOYEE = "employee"

# Audit Fields
class AuditBase(BaseModel):
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

# --- Master Tables (Removed) ---

# User
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[UserRole] = UserRole.EMPLOYEE

class UserSchema(BaseModel):
    id: int
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    phone: Optional[str] = None
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

# Office
class OfficeBase(BaseModel):
    office_name: Optional[str] = None
    office_type: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    pincode: Optional[str] = None
    address: Optional[str] = None
class OfficeCreate(OfficeBase):
    entity_type: EntityType
    entity_id: int
from typing import Optional

class OfficeSchema(BaseModel):
    office_name: Optional[str]
    address: Optional[str]
    pincode: Optional[str]

    # ❌ REMOVE city/state/country
    # ✅ ADD THESE
    city_name: Optional[str] = None
    state_name: Optional[str] = None
    country_name: Optional[str] = None

    id_city: Optional[int]
    id_state: Optional[int]
    id_country: Optional[int]

    class Config:
        from_attributes = True
class OfficeSchema(OfficeBase, AuditBase):
    id: int
    entity_type: EntityType
    entity_id: int
    class Config:
        from_attributes = True

# Contact
class ContactBase(BaseModel):
    salutation: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    full_name: Optional[str] = "Unknown Contact"
    designation: Optional[str] = None
    office_email: Optional[str] = None
    personal_email: Optional[str] = None
    std_code: Optional[str] = None
    phone_number: Optional[str] = None
    phone: Optional[str] = None      # Alias
    mobile_number_1: Optional[str] = None
    mobile_1: Optional[str] = None   # Alias
    mobile_number_2: Optional[str] = None
    mobile_2: Optional[str] = None   # Alias
    department: Optional[str] = None
    working_time: Optional[str] = None
    time_zone: Optional[str] = None
    description: Optional[str] = None
    office_id: Optional[int] = None

class ContactCreate(ContactBase):
    entity_type: EntityType
    entity_id: int

class ContactSchema(ContactBase, AuditBase):
    id: int
    entity_type: EntityType
    entity_id: int
    class Config:
        from_attributes = True

# Company
class CompanyBase(BaseModel):
    company_name: Optional[str] = "Unknown Company"
    company_type: Optional[str] = None
    currency: Optional[str] = None
    currency_code: Optional[str] = None # Alias
    industry: Optional[str] = None
    industry_name: Optional[str] = None # Alias
    company_industry: Optional[str] = None # Alias
    company_revenue: Optional[str] = None
    pan: Optional[str] = None
    pan_number: Optional[str] = None # Alias
    gst: Optional[str] = None
    gst_number: Optional[str] = None # Alias
    website_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    employee_count: Optional[str] = None
    description: Optional[str] = None
    email: Optional[str] = None

class CompanyCreate(CompanyBase):
    offices: List[OfficeBase] = []
    contacts: List[ContactBase] = []

class CompanySchema(CompanyBase, AuditBase):
    id: int
    class Config:
        from_attributes = True

# Partner
class PartnerBase(BaseModel):
    partner_name: Optional[str] = "Unknown Partner"
    currency: Optional[str] = None
    currency_code: Optional[str] = None
    industry: Optional[str] = None
    industry_name: Optional[str] = None
    company_industry: Optional[str] = None 
    partner_revenue: Optional[str] = None
    annual_revenue: Optional[str] = None
    current_turnover: Optional[str] = None
    turnover_last_3_yrs: Optional[str] = None
    turnover_amount: Optional[str] = None
    employee_count: Optional[str] = None
    number_of_employee: Optional[str] = None
    recruiter_count: Optional[str] = None
    number_of_recruiter: Optional[str] = None
    gst: Optional[str] = None
    gst_number: Optional[str] = None
    pan: Optional[str] = None
    pan_number: Optional[str] = None
    email_broadcast: Optional[str] = None
    email_id_boardcast: Optional[str] = None
    website_url: Optional[str] = None
    partner_website_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    partner_linkedin_page_url: Optional[str] = None
    top_skills: Optional[str] = None
    top_5_technologies: Optional[str] = None
    c2h_percentage: Optional[str] = None
    c2h_applicable: Optional[str] = None
    c2c_percentage: Optional[str] = None
    c2c_applicable: Optional[str] = None
    fte_percentage: Optional[str] = None
    fte_applicable: Optional[str] = None
    description: Optional[str] = None

class PartnerCreate(PartnerBase):
    offices: List[OfficeBase] = []
    contacts: List[ContactBase] = []

class PartnerSchema(PartnerBase, AuditBase):
    id: int
    class Config:
        from_attributes = True
#jd
class JobDescriptionBase(BaseModel):
    idm_company: int
    id_department: Optional[int] = None
    id_currency: Optional[int] = None

    position: Optional[str] = None
    years_of_experience: Optional[str] = None
    work_mode: Optional[str] = None
    employment_type: Optional[str] = None

    min_budget_lpa: Optional[float] = None
    max_budget_lpa: Optional[float] = None

    jd: Optional[str] = None
    jd_file_path: Optional[str] = None

    status: Optional[str] = None
    education: Optional[str] = None
    active_till_date: Optional[datetime] = None
class JobDescriptionCreate(JobDescriptionBase):
    user_id: Optional[int] = None
class JobDescriptionSchema(JobDescriptionBase, AuditBase):
    idjob_description: int

    class Config:
        from_attributes = True
class JobDescriptionResponse(JobDescriptionSchema):
    company_name: Optional[str] = None
    department_name: Optional[str] = None
    currency_code: Optional[str] = None
    total_candidates: Optional[int] = 0


def json_structure():
    return {
        "name": "",
        "skills_set": [],
        "summary": [],
        "professional_summary": {
            "years_of_experience": "",
            "experience": [
                {
                    "company": "",
                    "job_role": "",
                    "department": "",
                    "duration": "",
                    "project_description": [],
                    "roles_and_responsibilities": []
                }
            ]
        },
        "skills": [],
        "certifications": [],
        "education": [
            {
                "degree_name": "",  # Changed from "degree"
                "institute_name": "",  # Changed from "institute"
                "university_name": "",  # Changed from "university"
                "passout_year": "",  # Keep as is (matches)
                "Percentage/cgpa":""
            }
        ]
    }