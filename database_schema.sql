-- Create database
CREATE DATABASE IF NOT EXISTS simrs_sobri;
USE simrs_sobri;

-- Users and Authentication
CREATE TABLE users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role ENUM('admin', 'dokter', 'perawat', 'apoteker', 'kasir', 'staff') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Patients
CREATE TABLE patients (
    patient_id INT PRIMARY KEY AUTO_INCREMENT,
    medical_record_number VARCHAR(20) UNIQUE NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    birth_date DATE NOT NULL,
    gender ENUM('L', 'P') NOT NULL,
    address TEXT,
    phone VARCHAR(20),
    email VARCHAR(100),
    blood_type ENUM('A', 'B', 'AB', 'O'),
    insurance_type ENUM('BPJS', 'Non-BPJS', 'Umum'),
    insurance_number VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Doctors
CREATE TABLE doctors (
    doctor_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    full_name VARCHAR(100) NOT NULL,
    specialization VARCHAR(100),
    license_number VARCHAR(50),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- Rooms
CREATE TABLE rooms (
    room_id INT PRIMARY KEY AUTO_INCREMENT,
    room_number VARCHAR(20) UNIQUE NOT NULL,
    room_type ENUM('VIP', 'Kelas 1', 'Kelas 2', 'Kelas 3', 'IGD', 'ICU', 'NICU') NOT NULL,
    floor INT,
    status ENUM('Available', 'Occupied', 'Maintenance') DEFAULT 'Available',
    price DECIMAL(10,2) NOT NULL
);

-- Appointments
CREATE TABLE appointments (
    appointment_id INT PRIMARY KEY AUTO_INCREMENT,
    patient_id INT,
    doctor_id INT,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    status ENUM('Scheduled', 'Completed', 'Cancelled') DEFAULT 'Scheduled',
    queue_number INT,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id)
);

-- Medical Records
CREATE TABLE medical_records (
    record_id INT PRIMARY KEY AUTO_INCREMENT,
    patient_id INT,
    doctor_id INT,
    visit_type ENUM('Rawat Jalan', 'Rawat Inap', 'IGD') NOT NULL,
    visit_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    diagnosis TEXT,
    treatment TEXT,
    notes TEXT,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id)
);

-- Medications
CREATE TABLE medications (
    medication_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    generic_name VARCHAR(100),
    category VARCHAR(50),
    unit VARCHAR(20),
    price DECIMAL(10,2),
    stock INT DEFAULT 0,
    minimum_stock INT DEFAULT 10
);

-- Prescriptions
CREATE TABLE prescriptions (
    prescription_id INT PRIMARY KEY AUTO_INCREMENT,
    medical_record_id INT,
    doctor_id INT,
    prescription_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('Active', 'Completed', 'Cancelled') DEFAULT 'Active',
    FOREIGN KEY (medical_record_id) REFERENCES medical_records(record_id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id)
);

-- Prescription Details
CREATE TABLE prescription_details (
    prescription_detail_id INT PRIMARY KEY AUTO_INCREMENT,
    prescription_id INT,
    medication_id INT,
    dosage VARCHAR(50),
    frequency VARCHAR(50),
    duration VARCHAR(50),
    notes TEXT,
    FOREIGN KEY (prescription_id) REFERENCES prescriptions(prescription_id),
    FOREIGN KEY (medication_id) REFERENCES medications(medication_id)
);

-- Billing
CREATE TABLE billing (
    bill_id INT PRIMARY KEY AUTO_INCREMENT,
    patient_id INT,
    visit_type ENUM('Rawat Jalan', 'Rawat Inap', 'IGD') NOT NULL,
    bill_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_amount DECIMAL(10,2),
    payment_status ENUM('Pending', 'Partial', 'Paid') DEFAULT 'Pending',
    payment_method ENUM('Cash', 'BPJS', 'Insurance'),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

-- Billing Details
CREATE TABLE billing_details (
    bill_detail_id INT PRIMARY KEY AUTO_INCREMENT,
    bill_id INT,
    item_type ENUM('Consultation', 'Medication', 'Room', 'Procedure', 'Laboratory', 'Radiology'),
    item_name VARCHAR(100),
    quantity INT,
    unit_price DECIMAL(10,2),
    total_price DECIMAL(10,2),
    FOREIGN KEY (bill_id) REFERENCES billing(bill_id)
);

-- Laboratory Tests
CREATE TABLE laboratory_tests (
    test_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(50),
    price DECIMAL(10,2),
    turnaround_time VARCHAR(50)
);

-- Laboratory Results
CREATE TABLE laboratory_results (
    result_id INT PRIMARY KEY AUTO_INCREMENT,
    medical_record_id INT,
    test_id INT,
    result_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    result_value TEXT,
    reference_range TEXT,
    status ENUM('Pending', 'Completed', 'Cancelled') DEFAULT 'Pending',
    FOREIGN KEY (medical_record_id) REFERENCES medical_records(record_id),
    FOREIGN KEY (test_id) REFERENCES laboratory_tests(test_id)
);

-- Radiology Tests
CREATE TABLE radiology_tests (
    test_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(50),
    price DECIMAL(10,2),
    turnaround_time VARCHAR(50)
);

-- Radiology Results
CREATE TABLE radiology_results (
    result_id INT PRIMARY KEY AUTO_INCREMENT,
    medical_record_id INT,
    test_id INT,
    result_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    result_value TEXT,
    radiologist_id INT,
    status ENUM('Pending', 'Completed', 'Cancelled') DEFAULT 'Pending',
    FOREIGN KEY (medical_record_id) REFERENCES medical_records(record_id),
    FOREIGN KEY (test_id) REFERENCES radiology_tests(test_id),
    FOREIGN KEY (radiologist_id) REFERENCES doctors(doctor_id)
);

-- Inventory
CREATE TABLE inventory (
    item_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(50),
    unit VARCHAR(20),
    stock INT DEFAULT 0,
    minimum_stock INT DEFAULT 10,
    price DECIMAL(10,2)
);

-- Inventory Transactions
CREATE TABLE inventory_transactions (
    transaction_id INT PRIMARY KEY AUTO_INCREMENT,
    item_id INT,
    transaction_type ENUM('In', 'Out', 'Adjustment'),
    quantity INT,
    transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT,
    FOREIGN KEY (item_id) REFERENCES inventory(item_id)
);

-- Suppliers
CREATE TABLE suppliers (
    supplier_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    contact_person VARCHAR(100),
    phone VARCHAR(20),
    email VARCHAR(100),
    address TEXT
);

-- Purchase Orders
CREATE TABLE purchase_orders (
    po_id INT PRIMARY KEY AUTO_INCREMENT,
    supplier_id INT,
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('Draft', 'Sent', 'Received', 'Cancelled') DEFAULT 'Draft',
    total_amount DECIMAL(10,2),
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
);

-- Purchase Order Details
CREATE TABLE purchase_order_details (
    po_detail_id INT PRIMARY KEY AUTO_INCREMENT,
    po_id INT,
    item_id INT,
    quantity INT,
    unit_price DECIMAL(10,2),
    total_price DECIMAL(10,2),
    FOREIGN KEY (po_id) REFERENCES purchase_orders(po_id),
    FOREIGN KEY (item_id) REFERENCES inventory(item_id)
);

-- Registration
CREATE TABLE registration (
    registration_id INT PRIMARY KEY AUTO_INCREMENT,
    patient_id INT,
    registration_number VARCHAR(20) UNIQUE NOT NULL,
    registration_type ENUM('Rawat Jalan', 'Rawat Inap', 'Gawat Darurat', 'Penunjang') NOT NULL,
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    doctor_id INT,
    department VARCHAR(50),
    bpjs_number VARCHAR(50),
    bpjs_status ENUM('Active', 'Inactive', 'Pending') DEFAULT 'Pending',
    status ENUM('Active', 'Completed', 'Cancelled') DEFAULT 'Active',
    notes TEXT,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id)
);

-- Outpatient Visits
CREATE TABLE outpatient_visits (
    visit_id INT PRIMARY KEY AUTO_INCREMENT,
    registration_id INT,
    visit_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    doctor_id INT,
    diagnosis TEXT,
    treatment_plan TEXT,
    notes TEXT,
    status ENUM('Active', 'Completed', 'Cancelled') DEFAULT 'Active',
    FOREIGN KEY (registration_id) REFERENCES registration(registration_id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id)
);

-- SOAP Notes
CREATE TABLE soap_notes (
    soap_id INT PRIMARY KEY AUTO_INCREMENT,
    visit_id INT,
    subjective TEXT,
    objective TEXT,
    assessment TEXT,
    plan TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by INT,
    FOREIGN KEY (visit_id) REFERENCES outpatient_visits(visit_id),
    FOREIGN KEY (created_by) REFERENCES users(user_id)
);

-- Procedures
CREATE TABLE procedures (
    procedure_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    price DECIMAL(10,2),
    category VARCHAR(50)
);

-- Visit Procedures
CREATE TABLE visit_procedures (
    visit_procedure_id INT PRIMARY KEY AUTO_INCREMENT,
    visit_id INT,
    procedure_id INT,
    quantity INT DEFAULT 1,
    notes TEXT,
    FOREIGN KEY (visit_id) REFERENCES outpatient_visits(visit_id),
    FOREIGN KEY (procedure_id) REFERENCES procedures(procedure_id)
);

-- BMHP (Barang Medis Habis Pakai)
CREATE TABLE bmhp (
    bmhp_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    unit VARCHAR(20),
    price DECIMAL(10,2),
    stock INT DEFAULT 0
);

-- Visit BMHP
CREATE TABLE visit_bmhp (
    visit_bmhp_id INT PRIMARY KEY AUTO_INCREMENT,
    visit_id INT,
    bmhp_id INT,
    quantity INT DEFAULT 1,
    notes TEXT,
    FOREIGN KEY (visit_id) REFERENCES outpatient_visits(visit_id),
    FOREIGN KEY (bmhp_id) REFERENCES bmhp(bmhp_id)
);

-- CPPT (Catatan Perkembangan Pasien Terintegrasi)
CREATE TABLE cppt (
    cppt_id INT PRIMARY KEY AUTO_INCREMENT,
    visit_id INT,
    content TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by INT,
    FOREIGN KEY (visit_id) REFERENCES outpatient_visits(visit_id),
    FOREIGN KEY (created_by) REFERENCES users(user_id)
);

-- Verbal Orders
CREATE TABLE verbal_orders (
    order_id INT PRIMARY KEY AUTO_INCREMENT,
    visit_id INT,
    order_type ENUM('Medication', 'Procedure', 'Laboratory', 'Radiology', 'Other'),
    content TEXT,
    status ENUM('Pending', 'Executed', 'Cancelled') DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by INT,
    executed_at TIMESTAMP NULL,
    executed_by INT,
    FOREIGN KEY (visit_id) REFERENCES outpatient_visits(visit_id),
    FOREIGN KEY (created_by) REFERENCES users(user_id),
    FOREIGN KEY (executed_by) REFERENCES users(user_id)
); 