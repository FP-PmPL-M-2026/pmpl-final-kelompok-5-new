CREATE DATABASE IF NOT EXISTS itp CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE itp;

-- 1. ROLES

CREATE TABLE roles (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    description TEXT
) ENGINE = InnoDB;

-- 2. USERS

CREATE TABLE users (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    role_id INT UNSIGNED NOT NULL,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    student_id VARCHAR(30) UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_users_roles FOREIGN KEY (role_id) REFERENCES roles (id) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE = InnoDB;

-- 3. ORGANIZATIONS

CREATE TABLE organizations (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    description TEXT,
    contact_email VARCHAR(150),
    contact_phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE = InnoDB;

-- 4. CATEGORIES

CREATE TABLE categories (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT
) ENGINE = InnoDB;

-- 5. EVENTS

CREATE TABLE events (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    organization_id INT UNSIGNED NOT NULL,
    category_id INT UNSIGNED NOT NULL,
    created_by BIGINT UNSIGNED NOT NULL,
    verified_by BIGINT UNSIGNED NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    location VARCHAR(255) NOT NULL,
    start_date DATETIME NOT NULL,
    end_date DATETIME NOT NULL,
    registration_deadline DATETIME NOT NULL,
    quota INT UNSIGNED NOT NULL,
    status ENUM(
        'Pending',
        'Approved',
        'Rejected',
        'Cancelled',
        'Completed'
    ) NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_events_organizations FOREIGN KEY (organization_id) REFERENCES organizations (id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_events_categories FOREIGN KEY (category_id) REFERENCES categories (id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_events_created_by FOREIGN KEY (created_by) REFERENCES users (id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_events_verified_by FOREIGN KEY (verified_by) REFERENCES users (id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_event_quota CHECK (quota > 0),
    CONSTRAINT chk_event_dates CHECK (end_date >= start_date),
    INDEX idx_events_status (status),
    INDEX idx_events_category (category_id),
    INDEX idx_events_organization (organization_id),
    INDEX idx_events_start_date (start_date)
) ENGINE = InnoDB;

-- 6. EVENT REGISTRATIONS

CREATE TABLE event_registrations (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    event_id BIGINT UNSIGNED NOT NULL,
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM(
        'Registered',
        'Cancelled',
        'Attended'
    ) NOT NULL DEFAULT 'Registered',
    CONSTRAINT fk_registrations_users FOREIGN KEY (user_id) REFERENCES users (id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_registrations_events FOREIGN KEY (event_id) REFERENCES events (id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT uq_user_event UNIQUE (user_id, event_id),
    INDEX idx_registration_event (event_id),
    INDEX idx_registration_user (user_id),
    INDEX idx_registration_status (status)
) ENGINE = InnoDB;

-- INITIAL DATA: ROLES

INSERT INTO
    roles (name, description)
VALUES (
        'Admin',
        'Administrator who manages the system'
    ),
    (
        'Student',
        'Student who can discover and register for events'
    );

-- INITIAL DATA: CATEGORIES

INSERT INTO
    categories (name, description)
VALUES (
        'Akademik',
        'Academic and educational events'
    ),
    (
        'Teknologi',
        'Technology and IT-related events'
    ),
    (
        'Olahraga',
        'Sports and physical activities'
    ),
    (
        'Seni',
        'Arts and creative activities'
    ),
    (
        'Sosial',
        'Social and community activities'
    ),
    (
        'Kompetisi',
        'Competitions and contests'
    );