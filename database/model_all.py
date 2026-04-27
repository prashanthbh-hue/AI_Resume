from datetime import datetime
from decimal import Decimal

from pydantic import AliasChoices, BaseModel, Field, field_validator
from sqlalchemy import Column, Date, Enum, Integer, String, TIMESTAMP, ForeignKey, DECIMAL, Text, Boolean, DateTime, text
from sqlalchemy.orm import relationship, synonym
from sqlalchemy.sql import func
from sqlalchemy import Column,Float, Integer, String, Text, DECIMAL, DateTime, TIMESTAMP, ForeignKey, SmallInteger
from typing import Optional
from .models.db import Base
from sqlalchemy.dialects.mysql import TINYINT
from sqlalchemy.types import JSON 
# --- Master Tables ---

class MRole(Base):
    __tablename__ = 'm_role'
    id_mrole = Column(Integer, primary_key=True, autoincrement=True)
    role_name = Column(String(50), nullable=False)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

class MUser(Base):
    __tablename__ = "m_user"
    __table_args__ = {"schema": "ats"}

    # ---------------- Primary Key ----------------
    id_muser = Column(Integer, primary_key=True, autoincrement=True)
    id = synonym("id_muser")  # backward compatibility

    # ---------------- Auth ----------------
    username = Column(String(100), nullable=False)
    password = Column(String(255), nullable=False)
    password_hash = synonym("password")

    # ---------------- Role ----------------
    id_mrole = Column(Integer, ForeignKey("ats.m_role.id_mrole"), nullable=False)

    # ---------------- User Details ----------------
    user_type = Column(SmallInteger, nullable=True, comment="1=External, 2=Internal")
    is_panelist = Column(Enum("Yes", "No"), default="No")

    first_name = Column(String(100))
    last_name = Column(String(100))
    phone_number = Column(String(20))

    # ---------------- Relations ----------------
    idpartner = Column(Integer, ForeignKey("ats.partner.idpartner"))
    idcontact = Column(Integer, ForeignKey("ats.contact.idcontact"))
    idcompany = Column(Integer, ForeignKey("ats.company.idcompany"))

    last_login = Column(TIMESTAMP)

    # ---------------- Audit ----------------
    created_by = Column(Integer, ForeignKey("ats.m_user.id_muser"))
    updated_by = Column(Integer, ForeignKey("ats.m_user.id_muser"))

    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp()
    )

    status_flag = Column(SmallInteger, default=1)

    # ---------------- Relationships ----------------
    role = relationship("MRole", foreign_keys=[id_mrole])

    partner = relationship("Partner", foreign_keys=[idpartner])
    contact = relationship("Contact", foreign_keys=[idcontact])
    company = relationship("Company", foreign_keys=[idcompany])

    creator = relationship(
        "MUser",
        remote_side=[id_muser],
        foreign_keys=[created_by]
    )

    updater = relationship(
        "MUser",
        remote_side=[id_muser],
        foreign_keys=[updated_by]
    )

User = MUser
class MCandidateSource(Base):
    __tablename__ = "m_candidate_source"

    id_mcandidate_source = Column(Integer, primary_key=True, autoincrement=True)
    source_name = Column(String(100), nullable=False)

    created_by = Column(Integer, nullable=True)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())

    updated_by = Column(Integer, nullable=True)
    updated_on = Column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp()
    )

    status_flag = Column(SmallInteger, default=1)
class MEducation(Base):
    __tablename__ = "m_education"

    id_meducation = Column(Integer, primary_key=True, autoincrement=True)
    degree_name = Column(String(255), nullable=False)

    created_by = Column(Integer, nullable=True)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())

    updated_by = Column(Integer, nullable=True)
    updated_on = Column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp()
    )

    status_flag = Column(SmallInteger, default=1)
class MEngagementType(Base):
    __tablename__ = "m_engagement_type"

    id_mengagement_type = Column(Integer, primary_key=True, autoincrement=True)
    engagement_type = Column(String(100), nullable=False)

    created_by = Column(Integer, nullable=True)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())

    updated_by = Column(Integer, nullable=True)
    updated_on = Column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp()
    )
class Candidate(Base):
    __tablename__ = "candidate"

    id_candidate = Column(Integer, primary_key=True, autoincrement=True)

    candidate_name = Column(String(255), nullable=False)
    email_id = Column(String(255), nullable=True)
    phone_number = Column(String(50), nullable=True)

    total_experience = Column(DECIMAL(5, 1), nullable=True)

    current_company = Column(String(255), nullable=True)
    current_location = Column(String(255), nullable=True)

    notice_period_status = Column(Enum("yes", "no"), nullable=True)
    notice_period_days = Column(Integer, nullable=True)
    last_working_days = Column(Date, nullable=True)
    joining_date = Column(Date, nullable=True)

    # Foreign Keys
    id_meducation = Column(Integer, ForeignKey("m_education.id_meducation"), nullable=True)
    id_mengagement_type = Column(Integer, ForeignKey("m_engagement_type.id_mengagement_type"), nullable=True)
    id_mcandidate_source = Column(Integer, ForeignKey("m_candidate_source.id_mcandidate_source"), nullable=True)
    id_partner = Column(Integer, ForeignKey("partner.idpartner"), nullable=True)

    # Education details
    completion_date = Column(Integer, nullable=True)  # YEAR in MySQL -> Integer in SQLAlchemy
    education_marks = Column(String(50), nullable=True)

    # Preferences
    willing_to_relocate = Column(Enum("yes", "no"), nullable=True)
    work_type_preference = Column(Enum("wfo", "wfh", "hybrid"), nullable=True)

    # JSON skillset
    skillset = Column(JSON, nullable=True)

    # Salary details
    current_ctc = Column(DECIMAL(18, 2), nullable=True)
    expected_ctc = Column(DECIMAL(18, 2), nullable=True)

    # Other info
    position = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    cv_file_path = Column(String(500), nullable=True)

    # Audit fields
    created_by = Column(Integer, nullable=True)
    updated_by = Column(Integer, nullable=True)

    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp()
    )

    status_flag = Column(SmallInteger, default=1)

    # ---------------- Relationships ----------------
    education = relationship("MEducation")
    engagement_type = relationship("MEngagementType")
    candidate_source = relationship("MCandidateSource")    


class JdCandidateMapping(Base):
    __tablename__ = "jd_candidate_map"

    id_jd_candidate_map = Column(Integer, primary_key=True, autoincrement=True)

    idjob_description = Column(Integer, ForeignKey("job_description.idjob_description"), nullable=False)
    id_candidate = Column(Integer, nullable=False)

    match_score = Column(SmallInteger, nullable=True)
    score_analysis = Column(SmallInteger, nullable=True)

    created_by = Column(Integer, nullable=True)
    updated_by = Column(Integer, nullable=True)

    created_on = Column(
        TIMESTAMP,
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=True
    )

    updated_on = Column(
        TIMESTAMP,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"),
        nullable=True
    )

    status_flag = Column(SmallInteger, default=1)
    
class JobDescription(Base):
    __tablename__ = "job_description"

    id_jobdescription = Column(Integer, primary_key=True, autoincrement=True)

    idm_company = Column(Integer, nullable=False)
    id_department = Column(Integer, nullable=True)
    id_currency = Column(Integer, nullable=True)

    company_name = Column(String(255), nullable=True)
    job_title = Column(String(255), nullable=True)  # FIXED
    years_of_experience = Column(String(255), nullable=True)
    work_arrangement = Column(String(100), nullable=True)  # FIXED
    employment_type = Column(String(100), nullable=True)

    core_skills = Column(JSON, nullable=True)  # FIXED

    min_budget_lpa = Column(DECIMAL(18, 2), nullable=True)  # FIXED
    max_budget_lpa = Column(DECIMAL(18, 2), nullable=True)

    job_description = Column(Text, nullable=True)  # FIXED

    status = Column(String(50), nullable=True)
    expiry_date = Column(DateTime, nullable=True)  # FIXED

    education = Column(String(255), nullable=True)
    user_id = Column(Integer, nullable=True)

    jd_file_path = Column(String(500), nullable=True)

    location = Column(String(255), nullable=True)

    created_by = Column(Integer, nullable=True)
    updated_by = Column(Integer, nullable=True)

    number_of_resources = Column(Integer, nullable=True)  # ADDED
    openings = Column(Integer, nullable=True)  # ADDED
    currency = Column(String(50), nullable=True)  # ADDED

    created_on = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )

    updated_on = Column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp()
    )

    status_flag = Column(SmallInteger, default=1)
    is_active = Column(SmallInteger, default=1)

    cv_records = relationship(
        "CV",
        back_populates="job_description",
        cascade="all, delete-orphan"
    )

    
class CV(Base):
    __tablename__ = 'cv'
    id_cv = Column(Integer, primary_key=True, autoincrement=True)
    idjob_description = Column(Integer, ForeignKey('job_description.idjob_description'), nullable=False)
   
    candidate_name = Column(String(255))
    total_experience = Column(String(255))
    current_location = Column(String(255))
    email_id = Column(String(255))
    phone_number = Column(String(50))
    skillset =Column(JSON, nullable=True)
    work_type_preference = Column(String(100))
    engagement_type = Column(String(100))
   
    # Newly Requested Fields
    candidate_deus_id = Column(String(100))
    current_company = Column(String(255))
    notice_period_status = Column(String(100))
    notice_period_days = Column(Integer)
    last_working_days = Column(DateTime)
    joining_date = Column(DateTime)
    certification_type = Column(String(255))
    completion_date = Column(DateTime)
    education_marks = Column(String(50))
    willing_to_relocate = Column(String(50))
    candidate_source = Column(String(255))
    domain = Column(String(255))
    relevant_exp = Column(DECIMAL(5, 2))
    current_ctc = Column(DECIMAL(18, 2))
    expected_ctc = Column(DECIMAL(18, 2))
    notes = Column(Text)
    cv_file_path = Column(String(500))
    score = Column(Float)
 
    # Audit & Tracking
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    created_by = Column(Integer, ForeignKey('m_user.id_user'))
    updated_by = Column(Integer, ForeignKey('m_user.id_user'))
    status_flag = Column(TINYINT, default=1)
 
    # Relationships
    job_description = relationship("JobDescription", back_populates="cv_records")
    creator = relationship("MUser", foreign_keys=[created_by])
    updater = relationship("MUser", foreign_keys=[updated_by])

class JDResumeMatch(Base):

    __tablename__ = 'jd_resume_match'
    id = Column(Integer, primary_key=True, autoincrement=True)
    resume_id = Column(Integer)
    overall_score = Column(DECIMAL(5, 2))
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())

class ResumeUpload(Base):
    __tablename__ = 'resume_upload'
    id = Column(Integer, primary_key=True, autoincrement=True)
    file_path = Column(String(255))
    upload_time = Column(TIMESTAMP, server_default=func.current_timestamp())

class Resume_Storage(Base):
    __tablename__ = 'resume_storage'
    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_id = Column(Integer, ForeignKey('candidate.id'))
    parsed_data = Column(Text)
    uploaded_time = Column(TIMESTAMP, server_default=func.current_timestamp())

class MCompany(Base):
    __tablename__ = 'm_company'
    id_mcompany = Column(Integer, primary_key=True, autoincrement=True)
    company_name = Column(String(255), nullable=False)
    created_by = Column(Integer, ForeignKey('m_user.id_user'))
    updated_by = Column(Integer, ForeignKey('m_user.id_user'))
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

class MPartner(Base):
    __tablename__ = 'm_partner'
    id_mpartner = Column(Integer, primary_key=True, autoincrement=True)
    partner_name = Column(String(255), nullable=False)
    created_by = Column(Integer, ForeignKey('m_user.id_user'))
    updated_by = Column(Integer, ForeignKey('m_user.id_user'))
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

class MIndustry(Base):
    __tablename__ = 'm_industry'
    id_industry = Column(Integer, primary_key=True, autoincrement=True)
    industry_name = Column(String(255), nullable=False)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

class MCurrency(Base):
    __tablename__ = 'm_currency'
    id_currency = Column(Integer, primary_key=True, autoincrement=True)
    currency_code = Column(String(10))
    currency_name = Column(String(50))
    symbol = Column(String(10))
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

class MTimezone(Base):
    __tablename__ = 'm_timezone'
    id_timezone = Column(Integer, primary_key=True, autoincrement=True)
    timezone_name = Column(String(100))
    timezone_code = Column(String(10))
    utc_offset = Column(String(10))
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)


class MSkill(Base):
    __tablename__ = 'm_skills'
    id_skill = Column(Integer, primary_key=True, autoincrement=True)
    skill_name = Column(String(255), nullable=False, unique=True)
    display_name = Column(String(255))
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)
 
class MSalutation(Base):
    __tablename__ = 'm_salutation'
    id_salutation = Column(Integer, primary_key=True, autoincrement=True)
    salutation_name = Column(String(20), nullable=False)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

class MDepartment(Base):
    __tablename__ = 'm_department'
    id_department = Column(Integer, primary_key=True, autoincrement=True)
    department_name = Column(String(100), nullable=False)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)
class MCompanyType(Base):
    __tablename__ = 'm_company_type'
    id_company_type = Column(Integer, primary_key=True, autoincrement=True)
    company_type_name = Column(String(100), nullable=False)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

class MOfficeType(Base):
    __tablename__ = 'm_office_type'
    id_office_type = Column(Integer, primary_key=True, autoincrement=True)
    office_type_name = Column(String(100), nullable=False)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

class MDesignation(Base):
    __tablename__ = 'm_designation'
    id_designation = Column(Integer, primary_key=True, autoincrement=True)
    designation_name = Column(String(100), nullable=False)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

class MCountry(Base):
    __tablename__ = 'm_country'
    id_country = Column(Integer, primary_key=True, autoincrement=True)
    country_name = Column(String(100), nullable=False)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

class MState(Base):
    __tablename__ = 'm_state'
    id_state = Column(Integer, primary_key=True, autoincrement=True)
    state_name = Column(String(100), nullable=False)
    id_country = Column(Integer, ForeignKey('m_country.id_country'))
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

    country = relationship("MCountry")

class MCity(Base):
    __tablename__ = 'm_city'
    id_city = Column(Integer, primary_key=True, autoincrement=True)
    city_name = Column(String(100), nullable=False)
    id_state = Column(Integer, ForeignKey('m_state.id_state'))
    id_country = Column(Integer, ForeignKey('m_country.id_country')) # Added in ALTER statement
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

    state = relationship("MState")
    country = relationship("MCountry")


# --- Main Tables ---

class Company(Base):
    __tablename__ = 'company'
    idcompany = Column(Integer, primary_key=True, autoincrement=True)
    idm_company = Column(Integer, ForeignKey('m_company.id_mcompany'), nullable=False)
    industry_id = Column(Integer, ForeignKey('m_industry.id_industry'))
    currency_id = Column(Integer, ForeignKey('m_currency.id_currency'))
    company_name = Column(String(255), nullable=False)
    industry_name = Column(String(255))
    currency_code = Column(String(10))
    company_type = Column(String(100))
    id_company_type = Column(Integer, ForeignKey('m_company_type.id_company_type'))
    pan = Column(String(50))
    gst = Column(String(50))
    website_url = Column(String(255))
    linkedin_url = Column(String(255))
    description = Column(Text)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

    m_company = relationship("MCompany")
    industry = relationship("MIndustry")
    currency = relationship("MCurrency")
    company_type_rel = relationship("MCompanyType")
    offices = relationship("Office", back_populates="company")
    contacts = relationship("Contact", back_populates="company")

class PartnerJDPublish(Base):
    __tablename__ = "job_partner_match"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("job_description.idjob_description"))
    partner_id = Column(Integer, ForeignKey("partner.idpartner"))
    match_score = Column(DECIMAL(5, 2))
    job = relationship("JobDescription", backref="matches")
    partner = relationship("Partner", backref="matches")

class Partner(Base):
    __tablename__ = 'partner'

    idpartner = Column(Integer, primary_key=True, autoincrement=True)

    id_mpartner = Column(Integer, ForeignKey('m_partner.id_mpartner'), nullable=True)
    industry_id = Column(Integer, ForeignKey('m_industry.id_industry'), nullable=True)
    currency_id = Column(Integer, ForeignKey('m_currency.id_currency'), nullable=True)

    partner_name = Column(String(255), nullable=False)
    industry_name = Column(String(255), nullable=True)

    email_broadcast = Column(String(255), nullable=True)
    website_url = Column(String(255), nullable=True)
    linkedin_url = Column(String(255), nullable=True)

    gst = Column(String(50), nullable=True)
    pan = Column(String(50), nullable=True)

    employee_count = Column(Integer, nullable=True)
    recruiter_count = Column(Integer, nullable=True)

    c2h_percentage = Column(DECIMAL(5, 2), nullable=True)
    c2c_applicable = Column(TINYINT(1), nullable=True)

    created_by = Column(Integer, nullable=True)
    updated_by = Column(Integer, nullable=True)

    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp()
    )

    status_flag = Column(TINYINT, server_default="1")

    # NEW FIELDS ADDED FROM YOUR TABLE
    functions = Column(JSON, nullable=True)
    gst_doc_path = Column(String(255), nullable=True)
    pan_doc_path = Column(String(255), nullable=True)
    contract_renewal_date = Column(Date, nullable=True)
    contract_doc_path = Column(String(255), nullable=True)
    id_company_type = Column(Integer, nullable=True)

    # RELATIONSHIPS
    m_partner = relationship("MPartner")
    industry = relationship("MIndustry")
    currency = relationship("MCurrency")
    offices = relationship("Office", back_populates="partner")
    contacts = relationship("Contact", back_populates="partner")


class Office(Base):
    __tablename__ = 'office'

    idoffice = Column(Integer, primary_key=True, autoincrement=True)

    idcompany = Column(Integer, ForeignKey('company.idcompany'))
    idpartner = Column(Integer, ForeignKey('partner.idpartner'))

    id_city = Column(Integer, ForeignKey('m_city.id_city'))
    id_state = Column(Integer, ForeignKey('m_state.id_state'))
    id_country = Column(Integer, ForeignKey('m_country.id_country'))

    id_office_type = Column(Integer, ForeignKey('m_office_type.id_office_type'))
    office_type = Column(String(100))
    office_name = Column(String(255), nullable=False)
    address = Column(Text)
    pincode = Column(String(20))

    created_by = Column(Integer)
    updated_by = Column(Integer)

    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    status_flag = Column(TINYINT, default=1)

    # Relationships
    company = relationship("Company", back_populates="offices")
    partner = relationship("Partner", back_populates="offices")
    contacts = relationship("Contact", back_populates="office")

    city = relationship("MCity")
    state = relationship("MState")
    country = relationship("MCountry")
    office_type_rel = relationship("MOfficeType")
class Contact(Base):
    __tablename__ = 'contact'

    idcontact = Column(Integer, primary_key=True, autoincrement=True)

    idcompany = Column(Integer, ForeignKey('company.idcompany'))
    idpartner = Column(Integer, ForeignKey('partner.idpartner'))
    idoffice = Column(Integer, ForeignKey('office.idoffice'), nullable=False)

    id_salutation = Column(Integer, ForeignKey('m_salutation.id_salutation'))
    id_designation = Column(Integer, ForeignKey('m_designation.id_designation'))
    id_department = Column(Integer, ForeignKey('m_department.id_department'))

    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100))

    office_email = Column(String(255))
    personal_email = Column(String(255))

    std_code = Column(String(10))
    phone_number = Column(String(20))
    mobile_number_1 = Column(String(20))

    # ✅ KEEP THESE
    timezone_id = Column(Integer, ForeignKey('m_timezone.id_timezone'))
    working_time = Column(String(100))

    description = Column(Text)

    created_by = Column(Integer)
    updated_by = Column(Integer)

    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    status_flag = Column(TINYINT, default=1)

    # Relationships
    company = relationship("Company", back_populates="contacts")
    partner = relationship("Partner", back_populates="contacts")
    office = relationship("Office", back_populates="contacts")

    salutation = relationship("MSalutation")
    designation = relationship("MDesignation")
    department = relationship("MDepartment")
    timezone = relationship("MTimezone")