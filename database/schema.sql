-- Water Usage Tracking and Management System (SDG 6)
-- Target RDBMS: MySQL 8.0+

CREATE DATABASE IF NOT EXISTS water_usage_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE water_usage_db;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(190) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    household_name VARCHAR(120) NOT NULL DEFAULT 'Main Household',
    monthly_limit_liters DECIMAL(12, 2) NOT NULL DEFAULT 3000.00,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS meter_readings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    previous_reading DECIMAL(12, 2) NOT NULL,
    current_reading DECIMAL(12, 2) NOT NULL,
    consumption_liters DECIMAL(12, 2) NOT NULL,
    reading_date DATE NOT NULL,
    notes VARCHAR(255) DEFAULT '',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_readings_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE,
    INDEX idx_readings_user_date (user_id, reading_date DESC)
);

CREATE TABLE IF NOT EXISTS alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    reading_id INT NULL,
    alert_type ENUM('warning', 'exceeded') NOT NULL,
    message VARCHAR(500) NOT NULL,
    monthly_consumption DECIMAL(12, 2) NOT NULL,
    monthly_limit DECIMAL(12, 2) NOT NULL,
    is_acknowledged TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_alerts_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_alerts_reading
        FOREIGN KEY (reading_id) REFERENCES meter_readings(id)
        ON DELETE SET NULL,
    INDEX idx_alerts_user_ack (user_id, is_acknowledged, created_at DESC)
);
