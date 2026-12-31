CREATE DATABASE IF NOT EXISTS eegamora CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE eegamora;

CREATE TABLE IF NOT EXISTS users (
 id INT AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(120) NOT NULL,
 email VARCHAR(160) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL,
 role ENUM('donor','receiver','admin') NOT NULL,
 phone VARCHAR(30), organization VARCHAR(160), location VARCHAR(255),
 created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS donations (
 id INT AUTO_INCREMENT PRIMARY KEY,
 donor_id INT NOT NULL,
 food_name VARCHAR(160) NOT NULL,
 category VARCHAR(80) NOT NULL,
 quantity DECIMAL(10,2) NOT NULL,
 unit VARCHAR(30) DEFAULT 'servings',
 description TEXT,
 pickup_location VARCHAR(255) NOT NULL,
 available_until DATETIME NULL,
 status ENUM('available','requested','completed','expired') DEFAULT 'available',
 created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY (donor_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS food_requests (
 id INT AUTO_INCREMENT PRIMARY KEY,
 donation_id INT NOT NULL,
 receiver_id INT NOT NULL,
 requested_quantity DECIMAL(10,2) NOT NULL,
 message TEXT,
 status ENUM('pending','approved','rejected','completed') DEFAULT 'pending',
 created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY (donation_id) REFERENCES donations(id),
 FOREIGN KEY (receiver_id) REFERENCES users(id)
);

-- Register your own account, then promote it to admin:
-- UPDATE users SET role='admin' WHERE email='your-email@example.com';
