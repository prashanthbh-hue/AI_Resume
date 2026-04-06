from sqlalchemy import Column, Integer, String, TIMESTAMP, ForeignKey, DECIMAL, Text, Boolean
from sqlalchemy.orm import relationship, synonym
from sqlalchemy.sql import func

from .models.db import Base
from sqlalchemy.dialects.mysql import TINYINT

# --- Master Tables ---

class MRole(Base):
    __tablename__ = 'm_role'
    id_role = Column(Integer, primary_key=True, autoincrement=True)
    role_name = Column(String(50), nullable=False)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

class MUser(Base):
    __tablename__ = 'm_user'
    id_user = Column(Integer, primary_key=True, autoincrement=True)
    id = synonym('id_user')
    username = Column(String(100), nullable=False)
    password = Column(String(255), nullable=False)
    password_hash = synonym('password') # Alias for main.py
    email = Column(String(255))
    id_role = Column(Integer, ForeignKey('m_role.id_role'), nullable=False)
    is_active = Column(TINYINT, default=1)
    is_logged_in = Column(TINYINT, default=0)
    created_by = Column(Integer, ForeignKey('m_user.id_user'))
    updated_by = Column(Integer, ForeignKey('m_user.id_user'))
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

    role = relationship("MRole")
    creator = relationship("MUser", remote_side=[id_user], foreign_keys=[created_by])
    updater = relationship("MUser", remote_side=[id_user], foreign_keys=[updated_by])

# Alias for backward compatibility
User = MUser

class Candidate(Base):
    __tablename__ = 'candidate'
    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_name = Column(String(255))
    position = Column(String(255))
    experience = Column(String(255))
    score = Column(DECIMAL(5, 2))
    extracted_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    user_id = Column(Integer, ForeignKey('m_user.id_user'))

class JobDescription(Base):
    __tablename__ = 'job_description'
    id = Column(Integer, primary_key=True, autoincrement=True)
    company_name = Column(String(255))
    position = Column(String(255))
    years_of_experience = Column(String(255))
    work_mode = Column(String(100))
    employment_type = Column(String(100))
    min_budget_lpa = Column(DECIMAL(18, 2))
    max_budget_lpa = Column(DECIMAL(18, 2))
    jd = Column(Text)
    status = Column(String(50))
    created_time = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_time = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())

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

class Partner(Base):
    __tablename__ = 'partner'
    idpartner = Column(Integer, primary_key=True, autoincrement=True)
    id_mpartner = Column(Integer, ForeignKey('m_partner.id_mpartner'))
    industry_id = Column(Integer, ForeignKey('m_industry.id_industry'))
    currency_id = Column(Integer, ForeignKey('m_currency.id_currency'))
    partner_name = Column(String(255), nullable=False)
    industry_name = Column(String(255))
    currency_code = Column(String(10))
    email_broadcast = Column(String(255))
    website_url = Column(String(255))
    linkedin_url = Column(String(255))
    gst = Column(String(50))
    pan = Column(String(50))
    partner_revenue = Column(DECIMAL(18, 2))
    employee_count = Column(Integer)
    recruiter_count = Column(Integer)
    turnover_last_3yrs = Column(DECIMAL(18, 2))
    current_turnover = Column(DECIMAL(18, 2))
    turnover_amount = Column(DECIMAL(18, 2))
    annual_revenue = Column(DECIMAL(18, 2))
    c2h_percentage = Column(DECIMAL(5, 2))
    c2c_applicable = Column(TINYINT(1))
    top_skills = Column(Text)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
    status_flag = Column(TINYINT, default=1)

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

# class Office(Base):
#     __tablename__ = 'office'
#     idoffice = Column(Integer, primary_key=True, autoincrement=True)
#     idcompany = Column(Integer, ForeignKey('company.idcompany'))
#     idpartner = Column(Integer, ForeignKey('partner.idpartner'))
#     id_city = Column(Integer, ForeignKey('m_city.id_city'))
#     id_state = Column(Integer, ForeignKey('m_state.id_state'))
#     id_country = Column(Integer, ForeignKey('m_country.id_country'))
    
#     # company_name = Column(String(255))
#     # partner_name = Column(String(255))
#     # office_name = Column(String(255), nullable=False)
#     office_type = Column(String(100))
#     id_office_type = Column(Integer, ForeignKey('m_office_type.id_office_type'))
#     address = Column(Text)
#     # city_name = Column(String(100))
#     # state_name = Column(String(100))
#     # country_name = Column(String(100))
#     pincode = Column(String(20))
#     created_by = Column(Integer)
#     updated_by = Column(Integer)
#     created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
#     updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
#     status_flag = Column(TINYINT, default=1)

#     company = relationship("Company", back_populates="offices")
#     partner = relationship("Partner", back_populates="offices")
#     contacts = relationship("Contact", back_populates="office")
#     city = relationship("MCity")
#     state = relationship("MState")
#     country = relationship("MCountry")
#     office_type_rel = relationship("MOfficeType")

# class Contact(Base):
#     __tablename__ = 'contact'
#     idcontact = Column(Integer, primary_key=True, autoincrement=True)
#     idcompany = Column(Integer, ForeignKey('company.idcompany'))
#     idpartner = Column(Integer, ForeignKey('partner.idpartner'))
#     idoffice = Column(Integer, ForeignKey('office.idoffice'), nullable=False)
#     id_salutation = Column(Integer, ForeignKey('m_salutation.id_salutation'))
#     id_designation = Column(Integer, ForeignKey('m_designation.id_designation'))
#     id_department = Column(Integer, ForeignKey('m_department.id_department'))
#     # company_name = Column(String(255))
#     # partner_name = Column(String(255))
#     # office_name = Column(String(255))
#     # salutation_name = Column(String(20))
#     first_name = Column(String(100), nullable=False)
#     last_name = Column(String(100))
#     # designation_name = Column(String(100))
#     # department_name = Column(String(100))
#     office_email = Column(String(255))
#     personal_email = Column(String(255))
#     std_code = Column(String(10))
#     phone_number = Column(String(20))
#     mobile_number_1 = Column(String(20))
#     timezone_id = Column(Integer, ForeignKey('m_timezone.id_timezone'))
#     working_time = Column(String(100))
#     timezone_name = Column(String(100))
#     description = Column(Text)
#     created_by = Column(Integer)
#     updated_by = Column(Integer)
#     created_on = Column(TIMESTAMP, server_default=func.current_timestamp())
#     updated_on = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
#     status_flag = Column(TINYINT, default=1)

#     company = relationship("Company", back_populates="contacts")
#     partner = relationship("Partner", back_populates="contacts")
#     office = relationship("Office", back_populates="contacts")
    
#     salutation = relationship("MSalutation")
#     designation = relationship("MDesignation")
#     # timezone = relationship("MTimezone")
#     department = relationship("MDepartment")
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