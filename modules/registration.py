from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QLabel, QTableWidget, QTableWidgetItem, QComboBox,
                            QLineEdit, QDateEdit, QMessageBox, QDialog,
                            QFormLayout, QTextEdit, QTabWidget, QSpinBox,
                            QListWidget, QListWidgetItem, QScrollArea, QFileDialog,
                            QCheckBox, QGroupBox, QTreeWidget, QTreeWidgetItem,
                            QDoubleSpinBox, QTableWidget, QHeaderView, QTimeEdit,
                            QCalendarWidget, QSplitter, QFrame, QInputDialog)
from PyQt6.QtCore import Qt, QDate, QTime, QTimer
from PyQt6.QtGui import QTextCharFormat, QColor, QFont, QTextCursor, QPainter
from database import Database
import datetime
import csv
from datetime import datetime, timedelta
import os
import json

class RegistrationWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.init_ui()
        self.load_patients()
        self.load_departments()
        self.load_doctors()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Tabs
        tabs = QTabWidget()
        
        # Patient List Tab
        patient_tab = QWidget()
        patient_layout = QVBoxLayout(patient_tab)
        
        # Search and Filter
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by name or registration number...")
        self.search_input.textChanged.connect(self.search_patients)
        search_layout.addWidget(self.search_input)
        
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["All", "Active", "Inactive"])
        self.filter_combo.currentIndexChanged.connect(self.filter_patients)
        search_layout.addWidget(self.filter_combo)
        
        patient_layout.addLayout(search_layout)
        
        # Patient Table
        self.patient_table = QTableWidget()
        self.patient_table.setColumnCount(7)
        self.patient_table.setHorizontalHeaderLabels([
            "Registration Number",
            "Name",
            "Gender",
            "Birth Date",
            "Phone",
            "Insurance",
            "Last Visit"
        ])
        self.patient_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.patient_table.itemDoubleClicked.connect(self.edit_patient)
        patient_layout.addWidget(self.patient_table)
        
        # Patient Actions
        action_layout = QHBoxLayout()
        add_btn = QPushButton("Add Patient")
        add_btn.clicked.connect(self.add_patient)
        action_layout.addWidget(add_btn)
        
        edit_btn = QPushButton("Edit Patient")
        edit_btn.clicked.connect(self.edit_patient)
        action_layout.addWidget(edit_btn)
        
        view_btn = QPushButton("View Details")
        view_btn.clicked.connect(self.view_patient)
        action_layout.addWidget(view_btn)
        
        patient_layout.addLayout(action_layout)
        
        # New Visit Tab
        visit_tab = QWidget()
        visit_layout = QVBoxLayout(visit_tab)
        
        # Patient Selection
        patient_select_layout = QHBoxLayout()
        self.patient_combo = QComboBox()
        self.load_patients()
        patient_select_layout.addWidget(QLabel("Patient:"))
        patient_select_layout.addWidget(self.patient_combo)
        visit_layout.addLayout(patient_select_layout)
        
        # Visit Form
        form_layout = QFormLayout()
        
        self.visit_type_combo = QComboBox()
        self.visit_type_combo.addItems([
            "First Visit",
            "Follow Up",
            "Emergency",
            "Routine Checkup"
        ])
        form_layout.addRow("Visit Type:", self.visit_type_combo)
        
        self.department_combo = QComboBox()
        form_layout.addRow("Department:", self.department_combo)
        
        self.doctor_combo = QComboBox()
        form_layout.addRow("Doctor:", self.doctor_combo)
        
        self.symptoms_text = QTextEdit()
        form_layout.addRow("Symptoms:", self.symptoms_text)
        
        visit_layout.addLayout(form_layout)
        
        # Measurements
        measurements_group = QGroupBox("Measurements")
        measurements_layout = QFormLayout()
        
        self.height_spin = QDoubleSpinBox()
        self.height_spin.setRange(0, 300)
        self.height_spin.setSuffix(" cm")
        measurements_layout.addRow("Height:", self.height_spin)
        
        self.weight_spin = QDoubleSpinBox()
        self.weight_spin.setRange(0, 500)
        self.weight_spin.setSuffix(" kg")
        measurements_layout.addRow("Weight:", self.weight_spin)
        
        self.bp_input = QLineEdit()
        measurements_layout.addRow("Blood Pressure:", self.bp_input)
        
        self.temp_spin = QDoubleSpinBox()
        self.temp_spin.setRange(20, 45)
        self.temp_spin.setSuffix(" °C")
        measurements_layout.addRow("Temperature:", self.temp_spin)
        
        self.pulse_spin = QSpinBox()
        self.pulse_spin.setRange(0, 200)
        self.pulse_spin.setSuffix(" bpm")
        measurements_layout.addRow("Pulse Rate:", self.pulse_spin)
        
        self.resp_spin = QSpinBox()
        self.resp_spin.setRange(0, 100)
        self.resp_spin.setSuffix(" /min")
        measurements_layout.addRow("Respiratory Rate:", self.resp_spin)
        
        self.o2_spin = QSpinBox()
        self.o2_spin.setRange(0, 100)
        self.o2_spin.setSuffix(" %")
        measurements_layout.addRow("O2 Saturation:", self.o2_spin)
        
        measurements_group.setLayout(measurements_layout)
        visit_layout.addWidget(measurements_group)
        
        # Save Button
        save_btn = QPushButton("Save Visit")
        save_btn.clicked.connect(self.save_visit)
        visit_layout.addWidget(save_btn)
        
        # Add tabs
        tabs.addTab(patient_tab, "Patient List")
        tabs.addTab(visit_tab, "New Visit")
        
        layout.addWidget(tabs)

    def load_patients(self):
        try:
            query = """
                SELECT p.patient_id, p.registration_number, p.first_name, p.last_name,
                       p.gender, p.birth_date, p.phone, i.insurance_name,
                       MAX(v.visit_date) as last_visit
                FROM patients p
                LEFT JOIN insurance i ON p.insurance_id = i.insurance_id
                LEFT JOIN patient_visits v ON p.patient_id = v.patient_id
                GROUP BY p.patient_id
                ORDER BY p.registration_number DESC
            """
            results = self.db.execute_query(query)
            self.update_patient_table(results)
            
            # Update patient combo box
            self.patient_combo.clear()
            for row in results:
                self.patient_combo.addItem(
                    f"{row['registration_number']} - {row['first_name']} {row['last_name']}",
                    row['patient_id']
                )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load patients: {str(e)}")

    def update_patient_table(self, results):
        self.patient_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.patient_table.setItem(i, 0, QTableWidgetItem(row['registration_number']))
            self.patient_table.setItem(i, 1, QTableWidgetItem(f"{row['first_name']} {row['last_name']}"))
            self.patient_table.setItem(i, 2, QTableWidgetItem(row['gender']))
            self.patient_table.setItem(i, 3, QTableWidgetItem(str(row['birth_date'])))
            self.patient_table.setItem(i, 4, QTableWidgetItem(row['phone'] or '-'))
            self.patient_table.setItem(i, 5, QTableWidgetItem(row['insurance_name'] or '-'))
            self.patient_table.setItem(i, 6, QTableWidgetItem(str(row['last_visit'] or '-')))

    def load_departments(self):
        try:
            query = "SELECT department_id, department_name FROM departments ORDER BY department_name"
            results = self.db.execute_query(query)
            self.department_combo.clear()
            for row in results:
                self.department_combo.addItem(row['department_name'], row['department_id'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load departments: {str(e)}")

    def load_doctors(self):
        try:
            query = """
                SELECT e.employee_id, e.first_name, e.last_name
                FROM employees e
                JOIN positions p ON e.position_id = p.position_id
                WHERE p.position_name LIKE '%Doctor%'
                ORDER BY e.first_name, e.last_name
            """
            results = self.db.execute_query(query)
            self.doctor_combo.clear()
            for row in results:
                self.doctor_combo.addItem(
                    f"{row['first_name']} {row['last_name']}",
                    row['employee_id']
                )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load doctors: {str(e)}")

    def search_patients(self):
        try:
            search_text = self.search_input.text()
            query = """
                SELECT p.patient_id, p.registration_number, p.first_name, p.last_name,
                       p.gender, p.birth_date, p.phone, i.insurance_name,
                       MAX(v.visit_date) as last_visit
                FROM patients p
                LEFT JOIN insurance i ON p.insurance_id = i.insurance_id
                LEFT JOIN patient_visits v ON p.patient_id = v.patient_id
                WHERE p.registration_number LIKE %s
                   OR p.first_name LIKE %s
                   OR p.last_name LIKE %s
                GROUP BY p.patient_id
                ORDER BY p.registration_number DESC
            """
            results = self.db.execute_query(
                query,
                (f"%{search_text}%", f"%{search_text}%", f"%{search_text}%")
            )
            self.update_patient_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to search patients: {str(e)}")

    def filter_patients(self):
        try:
            filter_text = self.filter_combo.currentText()
            query = """
                SELECT p.patient_id, p.registration_number, p.first_name, p.last_name,
                       p.gender, p.birth_date, p.phone, i.insurance_name,
                       MAX(v.visit_date) as last_visit
                FROM patients p
                LEFT JOIN insurance i ON p.insurance_id = i.insurance_id
                LEFT JOIN patient_visits v ON p.patient_id = v.patient_id
                WHERE 1=1
            """
            if filter_text == "Active":
                query += " AND EXISTS (SELECT 1 FROM patient_visits v2 WHERE v2.patient_id = p.patient_id)"
            elif filter_text == "Inactive":
                query += " AND NOT EXISTS (SELECT 1 FROM patient_visits v2 WHERE v2.patient_id = p.patient_id)"
                
            query += " GROUP BY p.patient_id ORDER BY p.registration_number DESC"
            results = self.db.execute_query(query)
            self.update_patient_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to filter patients: {str(e)}")

    def add_patient(self):
        try:
            dialog = PatientDialog(self)
            if dialog.exec():
                self.load_patients()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to add patient: {str(e)}")

    def edit_patient(self):
        try:
            current_row = self.patient_table.currentRow()
            if current_row < 0:
                QMessageBox.warning(self, "Warning", "Please select a patient")
                return
                
            registration_number = self.patient_table.item(current_row, 0).text()
            query = "SELECT * FROM patients WHERE registration_number = %s"
            result = self.db.execute_query(query, (registration_number,), fetch_one=True)
            
            if result:
                dialog = PatientDialog(self, result)
                if dialog.exec():
                    self.load_patients()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to edit patient: {str(e)}")

    def view_patient(self):
        try:
            current_row = self.patient_table.currentRow()
            if current_row < 0:
                QMessageBox.warning(self, "Warning", "Please select a patient")
                return
                
            registration_number = self.patient_table.item(current_row, 0).text()
            dialog = PatientDetailsDialog(self, registration_number)
            dialog.exec()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to view patient details: {str(e)}")

    def save_visit(self):
        try:
            patient_id = self.patient_combo.currentData()
            if not patient_id:
                QMessageBox.warning(self, "Warning", "Please select a patient")
                return
                
            visit_type = self.visit_type_combo.currentText()
            department_id = self.department_combo.currentData()
            doctor_id = self.doctor_combo.currentData()
            symptoms = self.symptoms_text.toPlainText()
            
            # Insert visit
            query = """
                INSERT INTO patient_visits (patient_id, visit_date, visit_type,
                                          department_id, doctor_id, symptoms)
                VALUES (%s, CURDATE(), %s, %s, %s, %s)
            """
            visit_id = self.db.execute_query(
                query,
                (patient_id, visit_type, department_id, doctor_id, symptoms),
                fetch_last_id=True
            )
            
            # Insert measurements
            query = """
                INSERT INTO patient_measurements (visit_id, height, weight,
                                                blood_pressure, temperature,
                                                pulse_rate, respiratory_rate,
                                                oxygen_saturation)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            self.db.execute_query(
                query,
                (visit_id,
                 self.height_spin.value(),
                 self.weight_spin.value(),
                 self.bp_input.text(),
                 self.temp_spin.value(),
                 self.pulse_spin.value(),
                 self.resp_spin.value(),
                 self.o2_spin.value())
            )
            
            QMessageBox.information(self, "Success", "Visit saved successfully")
            
            # Clear form
            self.symptoms_text.clear()
            self.height_spin.setValue(0)
            self.weight_spin.setValue(0)
            self.bp_input.clear()
            self.temp_spin.setValue(0)
            self.pulse_spin.setValue(0)
            self.resp_spin.setValue(0)
            self.o2_spin.setValue(0)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save visit: {str(e)}")

class PatientDialog(QDialog):
    def __init__(self, parent=None, patient_data=None):
        super().__init__(parent)
        self.db = Database()
        self.patient_data = patient_data
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Add Patient" if not self.patient_data else "Edit Patient")
        self.setModal(True)
        layout = QVBoxLayout(self)

        # Form
        form_layout = QFormLayout()
        
        # Personal Information
        self.first_name = QLineEdit()
        form_layout.addRow("First Name:", self.first_name)
        
        self.last_name = QLineEdit()
        form_layout.addRow("Last Name:", self.last_name)
        
        self.birth_date = QDateEdit()
        self.birth_date.setCalendarPopup(True)
        form_layout.addRow("Birth Date:", self.birth_date)
        
        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["L", "P"])
        form_layout.addRow("Gender:", self.gender_combo)
        
        self.blood_type_combo = QComboBox()
        self.blood_type_combo.addItems([
            "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"
        ])
        form_layout.addRow("Blood Type:", self.blood_type_combo)
        
        self.marital_status_combo = QComboBox()
        self.marital_status_combo.addItems([
            "Belum Menikah",
            "Menikah",
            "Cerai Hidup",
            "Cerai Mati"
        ])
        form_layout.addRow("Marital Status:", self.marital_status_combo)
        
        self.religion = QLineEdit()
        form_layout.addRow("Religion:", self.religion)
        
        self.occupation = QLineEdit()
        form_layout.addRow("Occupation:", self.occupation)
        
        # Contact Information
        self.address = QTextEdit()
        form_layout.addRow("Address:", self.address)
        
        self.phone = QLineEdit()
        form_layout.addRow("Phone:", self.phone)
        
        self.email = QLineEdit()
        form_layout.addRow("Email:", self.email)
        
        self.emergency_contact = QLineEdit()
        form_layout.addRow("Emergency Contact:", self.emergency_contact)
        
        self.emergency_phone = QLineEdit()
        form_layout.addRow("Emergency Phone:", self.emergency_phone)
        
        # Insurance Information
        self.insurance_combo = QComboBox()
        self.load_insurance()
        form_layout.addRow("Insurance:", self.insurance_combo)
        
        self.insurance_number = QLineEdit()
        form_layout.addRow("Insurance Number:", self.insurance_number)
        
        layout.addLayout(form_layout)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Save")
        save_button.clicked.connect(self.save_patient)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

        # Load patient data if editing
        if self.patient_data:
            self.load_patient_data()

    def load_insurance(self):
        try:
            query = "SELECT insurance_id, insurance_name FROM insurance ORDER BY insurance_name"
            results = self.db.execute_query(query)
            self.insurance_combo.addItem("Select Insurance", None)
            for row in results:
                self.insurance_combo.addItem(row['insurance_name'], row['insurance_id'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load insurance: {str(e)}")

    def load_patient_data(self):
        self.first_name.setText(self.patient_data['first_name'])
        self.last_name.setText(self.patient_data['last_name'])
        self.birth_date.setDate(self.patient_data['birth_date'])
        self.gender_combo.setCurrentText(self.patient_data['gender'])
        self.blood_type_combo.setCurrentText(self.patient_data['blood_type'] or '')
        self.marital_status_combo.setCurrentText(self.patient_data['marital_status'] or '')
        self.religion.setText(self.patient_data['religion'] or '')
        self.occupation.setText(self.patient_data['occupation'] or '')
        self.address.setText(self.patient_data['address'] or '')
        self.phone.setText(self.patient_data['phone'] or '')
        self.email.setText(self.patient_data['email'] or '')
        self.emergency_contact.setText(self.patient_data['emergency_contact'] or '')
        self.emergency_phone.setText(self.patient_data['emergency_phone'] or '')
        self.insurance_combo.setCurrentData(self.patient_data['insurance_id'])
        self.insurance_number.setText(self.patient_data['insurance_number'] or '')

    def save_patient(self):
        try:
            # Generate registration number if new patient
            if not self.patient_data:
                query = "SELECT COUNT(*) as count FROM patients"
                result = self.db.execute_query(query, fetch_one=True)
                registration_number = f"REG{datetime.now().strftime('%Y%m%d')}{result['count'] + 1:03d}"
            else:
                registration_number = self.patient_data['registration_number']
            
            # Prepare data
            data = {
                'registration_number': registration_number,
                'first_name': self.first_name.text(),
                'last_name': self.last_name.text(),
                'birth_date': self.birth_date.date(),
                'gender': self.gender_combo.currentText(),
                'blood_type': self.blood_type_combo.currentText(),
                'marital_status': self.marital_status_combo.currentText(),
                'religion': self.religion.text(),
                'occupation': self.occupation.text(),
                'address': self.address.toPlainText(),
                'phone': self.phone.text(),
                'email': self.email.text(),
                'emergency_contact': self.emergency_contact.text(),
                'emergency_phone': self.emergency_phone.text(),
                'insurance_id': self.insurance_combo.currentData(),
                'insurance_number': self.insurance_number.text()
            }
            
            if self.patient_data:
                # Update existing patient
                query = """
                    UPDATE patients
                    SET first_name = %s,
                        last_name = %s,
                        birth_date = %s,
                        gender = %s,
                        blood_type = %s,
                        marital_status = %s,
                        religion = %s,
                        occupation = %s,
                        address = %s,
                        phone = %s,
                        email = %s,
                        emergency_contact = %s,
                        emergency_phone = %s,
                        insurance_id = %s,
                        insurance_number = %s
                    WHERE registration_number = %s
                """
                self.db.execute_query(
                    query,
                    (data['first_name'], data['last_name'], data['birth_date'],
                     data['gender'], data['blood_type'], data['marital_status'],
                     data['religion'], data['occupation'], data['address'],
                     data['phone'], data['email'], data['emergency_contact'],
                     data['emergency_phone'], data['insurance_id'],
                     data['insurance_number'], data['registration_number'])
                )
            else:
                # Insert new patient
                query = """
                    INSERT INTO patients (
                        registration_number, first_name, last_name,
                        birth_date, gender, blood_type, marital_status,
                        religion, occupation, address, phone, email,
                        emergency_contact, emergency_phone, insurance_id,
                        insurance_number
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s, %s,
                        %s
                    )
                """
                self.db.execute_query(
                    query,
                    (data['registration_number'], data['first_name'], data['last_name'],
                     data['birth_date'], data['gender'], data['blood_type'],
                     data['marital_status'], data['religion'], data['occupation'],
                     data['address'], data['phone'], data['email'],
                     data['emergency_contact'], data['emergency_phone'],
                     data['insurance_id'], data['insurance_number'])
                )
            
            QMessageBox.information(self, "Success", "Patient saved successfully")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save patient: {str(e)}")

class PatientDetailsDialog(QDialog):
    def __init__(self, parent=None, registration_number=None):
        super().__init__(parent)
        self.db = Database()
        self.registration_number = registration_number
        self.init_ui()
        self.load_patient_details()

    def init_ui(self):
        self.setWindowTitle("Patient Details")
        self.setModal(True)
        layout = QVBoxLayout(self)

        # Tabs
        tabs = QTabWidget()
        
        # Personal Information Tab
        personal_tab = QWidget()
        personal_layout = QVBoxLayout(personal_tab)
        
        # Patient Info
        info_group = QGroupBox("Personal Information")
        info_layout = QFormLayout()
        
        self.name_label = QLabel()
        info_layout.addRow("Name:", self.name_label)
        
        self.reg_number_label = QLabel()
        info_layout.addRow("Registration Number:", self.reg_number_label)
        
        self.birth_date_label = QLabel()
        info_layout.addRow("Birth Date:", self.birth_date_label)
        
        self.gender_label = QLabel()
        info_layout.addRow("Gender:", self.gender_label)
        
        self.blood_type_label = QLabel()
        info_layout.addRow("Blood Type:", self.blood_type_label)
        
        self.marital_status_label = QLabel()
        info_layout.addRow("Marital Status:", self.marital_status_label)
        
        self.religion_label = QLabel()
        info_layout.addRow("Religion:", self.religion_label)
        
        self.occupation_label = QLabel()
        info_layout.addRow("Occupation:", self.occupation_label)
        
        info_group.setLayout(info_layout)
        personal_layout.addWidget(info_group)
        
        # Contact Info
        contact_group = QGroupBox("Contact Information")
        contact_layout = QFormLayout()
        
        self.address_label = QLabel()
        contact_layout.addRow("Address:", self.address_label)
        
        self.phone_label = QLabel()
        contact_layout.addRow("Phone:", self.phone_label)
        
        self.email_label = QLabel()
        contact_layout.addRow("Email:", self.email_label)
        
        self.emergency_contact_label = QLabel()
        contact_layout.addRow("Emergency Contact:", self.emergency_contact_label)
        
        self.emergency_phone_label = QLabel()
        contact_layout.addRow("Emergency Phone:", self.emergency_phone_label)
        
        contact_group.setLayout(contact_layout)
        personal_layout.addWidget(contact_group)
        
        # Insurance Info
        insurance_group = QGroupBox("Insurance Information")
        insurance_layout = QFormLayout()
        
        self.insurance_label = QLabel()
        insurance_layout.addRow("Insurance:", self.insurance_label)
        
        self.insurance_number_label = QLabel()
        insurance_layout.addRow("Insurance Number:", self.insurance_number_label)
        
        insurance_group.setLayout(insurance_layout)
        personal_layout.addWidget(insurance_group)
        
        # Visit History Tab
        visit_tab = QWidget()
        visit_layout = QVBoxLayout(visit_tab)
        
        self.visit_table = QTableWidget()
        self.visit_table.setColumnCount(6)
        self.visit_table.setHorizontalHeaderLabels([
            "Date",
            "Type",
            "Department",
            "Doctor",
            "Symptoms",
            "Diagnosis"
        ])
        self.visit_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        visit_layout.addWidget(self.visit_table)
        
        # Add tabs
        tabs.addTab(personal_tab, "Personal Information")
        tabs.addTab(visit_tab, "Visit History")
        
        layout.addWidget(tabs)

        # Close button
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)

    def load_patient_details(self):
        try:
            # Load patient information
            query = """
                SELECT p.*, i.insurance_name
                FROM patients p
                LEFT JOIN insurance i ON p.insurance_id = i.insurance_id
                WHERE p.registration_number = %s
            """
            result = self.db.execute_query(query, (self.registration_number,), fetch_one=True)
            
            if result:
                self.name_label.setText(f"{result['first_name']} {result['last_name']}")
                self.reg_number_label.setText(result['registration_number'])
                self.birth_date_label.setText(str(result['birth_date']))
                self.gender_label.setText(result['gender'])
                self.blood_type_label.setText(result['blood_type'] or '-')
                self.marital_status_label.setText(result['marital_status'] or '-')
                self.religion_label.setText(result['religion'] or '-')
                self.occupation_label.setText(result['occupation'] or '-')
                self.address_label.setText(result['address'] or '-')
                self.phone_label.setText(result['phone'] or '-')
                self.email_label.setText(result['email'] or '-')
                self.emergency_contact_label.setText(result['emergency_contact'] or '-')
                self.emergency_phone_label.setText(result['emergency_phone'] or '-')
                self.insurance_label.setText(result['insurance_name'] or '-')
                self.insurance_number_label.setText(result['insurance_number'] or '-')
                
                # Load visit history
                query = """
                    SELECT v.visit_date, v.visit_type, d.department_name,
                           CONCAT(e.first_name, ' ', e.last_name) as doctor_name,
                           v.symptoms, v.diagnosis
                    FROM patient_visits v
                    JOIN departments d ON v.department_id = d.department_id
                    JOIN employees e ON v.doctor_id = e.employee_id
                    WHERE v.patient_id = %s
                    ORDER BY v.visit_date DESC
                """
                results = self.db.execute_query(query, (result['patient_id'],))
                self.update_visit_table(results)
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load patient details: {str(e)}")

    def update_visit_table(self, results):
        self.visit_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.visit_table.setItem(i, 0, QTableWidgetItem(str(row['visit_date'])))
            self.visit_table.setItem(i, 1, QTableWidgetItem(row['visit_type']))
            self.visit_table.setItem(i, 2, QTableWidgetItem(row['department_name']))
            self.visit_table.setItem(i, 3, QTableWidgetItem(row['doctor_name']))
            self.visit_table.setItem(i, 4, QTableWidgetItem(row['symptoms'] or '-'))
            self.visit_table.setItem(i, 5, QTableWidgetItem(row['diagnosis'] or '-')) 