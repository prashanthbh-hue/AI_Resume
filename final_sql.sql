use ats;
CREATE TABLE m_company (
    id_mcompany INT AUTO_INCREMENT PRIMARY KEY,
    company_name VARCHAR(255) NOT NULL,

    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
   -- 1 = Active, 0 = Inactive
    status_flag TINYINT DEFAULT 1 
);


CREATE TABLE m_industry (
    id_industry INT AUTO_INCREMENT PRIMARY KEY,
    industry_name VARCHAR(255) NOT NULL,

    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1
);


CREATE TABLE m_currency (
    id_currency INT AUTO_INCREMENT PRIMARY KEY,
    currency_code VARCHAR(10),
    currency_name VARCHAR(50),
    symbol VARCHAR(10),

    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1
);

CREATE TABLE m_timezone (
    id_timezone INT AUTO_INCREMENT PRIMARY KEY,
    timezone_name VARCHAR(100),

    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1
);

CREATE TABLE m_salutation (
    id_salutation INT AUTO_INCREMENT PRIMARY KEY,
    salutation_name VARCHAR(20) NOT NULL,

    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1
);

CREATE TABLE m_department (
    id_department INT AUTO_INCREMENT PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL,

    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1
);

CREATE TABLE m_designation (
    id_designation INT AUTO_INCREMENT PRIMARY KEY,
    designation_name VARCHAR(100) NOT NULL,

    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1
);

CREATE TABLE m_country (
    id_country INT AUTO_INCREMENT PRIMARY KEY,
    country_name VARCHAR(100) NOT NULL,

    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1
);

CREATE TABLE m_state (
    id_state INT AUTO_INCREMENT PRIMARY KEY,
    state_name VARCHAR(100) NOT NULL,
    id_country INT,

    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1,

    CONSTRAINT fk_state_country FOREIGN KEY (id_country)
    REFERENCES m_country(id_country)
);

CREATE TABLE m_city (
    id_city INT AUTO_INCREMENT PRIMARY KEY,
    city_name VARCHAR(100) NOT NULL,
    id_state INT,

    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1,

    CONSTRAINT fk_city_state FOREIGN KEY (id_state)
    REFERENCES m_state(id_state)
);

CREATE TABLE m_role (
    id_role INT AUTO_INCREMENT PRIMARY KEY,
    role_name VARCHAR(50) NOT NULL,
    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1
);
CREATE TABLE m_user (
    id_user INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    id_role INT NOT NULL,
    is_active TINYINT DEFAULT 1,
    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1,
    CONSTRAINT fk_user_role 
        FOREIGN KEY (id_role) REFERENCES m_role(id_role),
    CONSTRAINT fk_user_created_by 
        FOREIGN KEY (created_by) REFERENCES m_user(id_user),
    CONSTRAINT fk_user_updated_by 
        FOREIGN KEY (updated_by) REFERENCES m_user(id_user)
)


CREATE TABLE IF NOT EXISTS `ats`.`company` (
  `idcompany` INT NOT NULL AUTO_INCREMENT,
  `idm_company` INT NOT NULL,
  `industry_id` INT NULL DEFAULT NULL,
  `currency_id` INT NULL DEFAULT NULL,
  `company_name` VARCHAR(255) NOT NULL,
  `industry_name` VARCHAR(255) NULL DEFAULT NULL,
  `currency_code` VARCHAR(10) NULL DEFAULT NULL,
  `company_type` VARCHAR(100) NULL DEFAULT NULL,
  `pan` VARCHAR(50) NULL DEFAULT NULL,
  `gst` VARCHAR(50) NULL DEFAULT NULL,
  `website_url` VARCHAR(255) NULL DEFAULT NULL,
  `linkedin_url` VARCHAR(255) NULL DEFAULT NULL,
  `description` TEXT NULL DEFAULT NULL,
  `created_by` INT NULL DEFAULT NULL,
  `updated_by` INT NULL DEFAULT NULL,
  `created_on` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_on` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `status_flag` TINYINT NULL DEFAULT '1',
  PRIMARY KEY (`idcompany`),
  INDEX `fk_company_mcompany` (`idm_company` ASC) VISIBLE,
  INDEX `fk_company_industry` (`industry_id` ASC) VISIBLE,
  INDEX `fk_company_currency` (`currency_id` ASC) VISIBLE,
  CONSTRAINT `fk_company_currency`
    FOREIGN KEY (`currency_id`)
    REFERENCES `ats`.`m_currency` (`id_currency`),
  CONSTRAINT `fk_company_industry`
    FOREIGN KEY (`industry_id`)
    REFERENCES `ats`.`m_industry` (`id_industry`),
  CONSTRAINT `fk_company_mcompany`
    FOREIGN KEY (`idm_company`)
    REFERENCES `ats`.`m_company` (`id_mcompany`));


CREATE TABLE IF NOT EXISTS `ats`.`partner` (
  `idpartner` INT NOT NULL AUTO_INCREMENT,
  `id_mpartner` INT NULL DEFAULT NULL,
  `industry_id` INT NULL DEFAULT NULL,
  `currency_id` INT NULL DEFAULT NULL,
  `partner_name` VARCHAR(255) NOT NULL,
  `industry_name` VARCHAR(255) NULL DEFAULT NULL,
  `currency_code` VARCHAR(10) NULL DEFAULT NULL,
  `email_broadcast` VARCHAR(255) NULL DEFAULT NULL,
  `website_url` VARCHAR(255) NULL DEFAULT NULL,
  `linkedin_url` VARCHAR(255) NULL DEFAULT NULL,
  `gst` VARCHAR(50) NULL DEFAULT NULL,
  `pan` VARCHAR(50) NULL DEFAULT NULL,
  `partner_revenue` DECIMAL(18,2) NULL DEFAULT NULL,
  `employee_count` INT NULL DEFAULT NULL,
  `recruiter_count` INT NULL DEFAULT NULL,
  `turnover_last_3yrs` DECIMAL(18,2) NULL DEFAULT NULL,
  `current_turnover` DECIMAL(18,2) NULL DEFAULT NULL,
  `turnover_amount` DECIMAL(18,2) NULL DEFAULT NULL,
  `annual_revenue` DECIMAL(18,2) NULL DEFAULT NULL,
  `c2h_percentage` DECIMAL(5,2) NULL DEFAULT NULL,
  `c2c_applicable` TINYINT(1) NULL DEFAULT NULL,
  `top_skills` TEXT NULL DEFAULT NULL,
  `created_by` INT NULL DEFAULT NULL,
  `updated_by` INT NULL DEFAULT NULL,
  `created_on` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_on` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `status_flag` TINYINT NULL DEFAULT '1',
  PRIMARY KEY (`idpartner`),
  INDEX `id_mpartner` (`id_mpartner` ASC) VISIBLE,
  INDEX `industry_id` (`industry_id` ASC) VISIBLE,
  INDEX `currency_id` (`currency_id` ASC) VISIBLE,
  CONSTRAINT `partner_ibfk_1`
    FOREIGN KEY (`id_mpartner`)
    REFERENCES `ats`.`m_partner` (`id_mpartner`),
  CONSTRAINT `partner_ibfk_2`
    FOREIGN KEY (`industry_id`)
    REFERENCES `ats`.`m_industry` (`id_industry`),
  CONSTRAINT `partner_ibfk_3`
    FOREIGN KEY (`currency_id`)
    REFERENCES `ats`.`m_currency` (`id_currency`));
    
CREATE TABLE IF NOT EXISTS `ats`.`office` (
  `idoffice` INT NOT NULL AUTO_INCREMENT,
  `idcompany` INT NULL DEFAULT NULL,
  `id_city` INT NULL DEFAULT NULL,
  `id_state` INT NULL DEFAULT NULL,
  `idpartner` INT NULL DEFAULT NULL,
  `id_country` INT NULL DEFAULT NULL,
  `timezone_id` INT NULL DEFAULT NULL,
  `company_name` VARCHAR(255) NULL DEFAULT NULL,
  `partner_name` VARCHAR(255) NULL DEFAULT NULL,
  `office_name` VARCHAR(255) NOT NULL,
  `office_type` VARCHAR(100) NULL DEFAULT NULL,
  `address` TEXT NULL DEFAULT NULL,
  `city_name` VARCHAR(100) NULL DEFAULT NULL,
  `state_name` VARCHAR(100) NULL DEFAULT NULL,
  `country_name` VARCHAR(100) NULL DEFAULT NULL,
  `pincode` VARCHAR(20) NULL DEFAULT NULL,
  `working_time` VARCHAR(100) NULL DEFAULT NULL,
  `timezone_name` VARCHAR(100) NULL DEFAULT NULL,
  `created_by` INT NULL DEFAULT NULL,
  `updated_by` INT NULL DEFAULT NULL,
  `created_on` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_on` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `status_flag` TINYINT NULL DEFAULT '1',
  PRIMARY KEY (`idoffice`),
  INDEX `fk_office_company` (`idcompany` ASC) VISIBLE,
  INDEX `fk_office_city` (`id_city` ASC) VISIBLE,
  INDEX `fk_office_state` (`id_state` ASC) VISIBLE,
  INDEX `fk_office_country` (`id_country` ASC) VISIBLE,
  INDEX `fk_office_timezone` (`timezone_id` ASC) VISIBLE,
  INDEX `idpartner` (`idpartner` ASC) VISIBLE,
  CONSTRAINT `fk_office_city`
    FOREIGN KEY (`id_city`)
    REFERENCES `ats`.`m_city` (`id_city`),
  CONSTRAINT `fk_office_company`
    FOREIGN KEY (`idcompany`)
    REFERENCES `ats`.`company` (`idcompany`),
  CONSTRAINT `fk_office_country`
    FOREIGN KEY (`id_country`)
    REFERENCES `ats`.`m_country` (`id_country`),
  CONSTRAINT `fk_office_partner`
    FOREIGN KEY (`idpartner`)
    REFERENCES `ats`.`partner` (`idpartner`),
  CONSTRAINT `fk_office_state`
    FOREIGN KEY (`id_state`)
    REFERENCES `ats`.`m_state` (`id_state`),
  CONSTRAINT `fk_office_timezone`
    FOREIGN KEY (`timezone_id`)
    REFERENCES `ats`.`m_timezone` (`id_timezone`),
  CONSTRAINT `office_ibfk_1`
    FOREIGN KEY (`idpartner`)
    REFERENCES `ats`.`partner` (`idpartner`));

CREATE TABLE IF NOT EXISTS `ats`.`contact` (
  `idcontact` INT NOT NULL AUTO_INCREMENT,
  `idcompany` INT NULL DEFAULT NULL,
  `idpartner` INT NULL DEFAULT NULL,
  `idoffice` INT NOT NULL,
  `id_salutation` INT NULL DEFAULT NULL,
  `id_designation` INT NULL DEFAULT NULL,
  `id_department` INT NULL DEFAULT NULL,
  `company_name` VARCHAR(255) NULL DEFAULT NULL,
  `partner_name` VARCHAR(255) NULL DEFAULT NULL,
  `office_name` VARCHAR(255) NULL DEFAULT NULL,
  `salutation_name` VARCHAR(20) NULL DEFAULT NULL,
  `first_name` VARCHAR(100) NOT NULL,
  `last_name` VARCHAR(100) NULL DEFAULT NULL,
  `designation_name` VARCHAR(100) NULL DEFAULT NULL,
  `department_name` VARCHAR(100) NULL DEFAULT NULL,
  `office_email` VARCHAR(255) NULL DEFAULT NULL,
  `personal_email` VARCHAR(255) NULL DEFAULT NULL,
  `std_code` VARCHAR(10) NULL DEFAULT NULL,
  `phone_number` VARCHAR(20) NULL DEFAULT NULL,
  `mobile_number_1` VARCHAR(20) NULL DEFAULT NULL,
  `mobile_number_2` VARCHAR(20) NULL DEFAULT NULL,
  `description` TEXT NULL DEFAULT NULL,
  `created_by` INT NULL DEFAULT NULL,
  `updated_by` INT NULL DEFAULT NULL,
  `created_on` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_on` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `status_flag` TINYINT NULL DEFAULT '1',
  PRIMARY KEY (`idcontact`),
  INDEX `fk_contact_office` (`idoffice` ASC) VISIBLE,
  INDEX `fk_contact_company` (`idcompany` ASC) VISIBLE,
  INDEX `fk_contact_partner` (`idpartner` ASC) VISIBLE,
  INDEX `fk_contact_salutation` (`id_salutation` ASC) VISIBLE,
  INDEX `fk_contact_designation` (`id_designation` ASC) VISIBLE,
  INDEX `fk_contact_department` (`id_department` ASC) VISIBLE,
  CONSTRAINT `fk_contact_company`
    FOREIGN KEY (`idcompany`)
    REFERENCES `ats`.`company` (`idcompany`),
  CONSTRAINT `fk_contact_department`
    FOREIGN KEY (`id_department`)
    REFERENCES `ats`.`m_department` (`id_department`),
  CONSTRAINT `fk_contact_designation`
    FOREIGN KEY (`id_designation`)
    REFERENCES `ats`.`m_designation` (`id_designation`),
  CONSTRAINT `fk_contact_office`
    FOREIGN KEY (`idoffice`)
    REFERENCES `ats`.`office` (`idoffice`),
  CONSTRAINT `fk_contact_partner`
    FOREIGN KEY (`idpartner`)
    REFERENCES `ats`.`partner` (`idpartner`),
  CONSTRAINT `fk_contact_salutation`
    FOREIGN KEY (`id_salutation`)
    REFERENCES `ats`.`m_salutation` (`id_salutation`));

ALTER TABLE m_city ADD COLUMN id_country INT;
ALTER TABLE m_city 
ADD CONSTRAINT fk_city_country 
FOREIGN KEY (id_country) REFERENCES m_country(id_country);


ALTER TABLE m_timezone 
ADD COLUMN timezone_code VARCHAR(10),
ADD COLUMN utc_offset VARCHAR(10);

ALTER TABLE m_company 
ADD CONSTRAINT fk_mcompany_updated_by 
FOREIGN KEY (updated_by) REFERENCES m_user(id_user);


ALTER TABLE m_company 
ADD CONSTRAINT fk_mcompany_created_by 
FOREIGN KEY (created_by) REFERENCES m_user(id_user);

CREATE TABLE IF NOT EXISTS `ats`.`m_partner` (
  `id_mpartner` INT NOT NULL AUTO_INCREMENT,
  `partner_name` VARCHAR(255) NOT NULL,
  `created_by` INT NULL DEFAULT NULL,
  `updated_by` INT NULL DEFAULT NULL,
  `created_on` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_on` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `status_flag` TINYINT NULL DEFAULT '1',
  PRIMARY KEY (`id_mpartner`));
  
CREATE TABLE m_company_type (
    id_mcompanytype INT AUTO_INCREMENT PRIMARY KEY,
    company_type_name VARCHAR(100) NOT NULL,

    created_by INT,
    updated_by INT,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status_flag TINYINT DEFAULT 1
);

ALTER TABLE company 
ADD COLUMN id_company_type INT;


ALTER TABLE company
ADD CONSTRAINT fk_company_type
FOREIGN KEY (id_company_type)
REFERENCES m_company_type(id_company_type);

CREATE TABLE m_office_type (
    id_office_type INT PRIMARY KEY AUTO_INCREMENT,
    office_type_name VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

ALTER TABLE company 
ADD COLUMN id_office_type INT;


ALTER TABLE company
ADD CONSTRAINT fk_office_type
FOREIGN KEY (id_office_type)
REFERENCES m_office_type(id_office_type);
