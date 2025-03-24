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

class OutpatientWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.init_ui()
        self.load_visits()
        self.load_departments()
        self.load_doctors()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Tabs
        tabs = QTabWidget()
        
        # Patient Queue Tab
        queue_tab = QWidget()
        queue_layout = QVBoxLayout(queue_tab)
        
        # Queue Status
        status_layout = QHBoxLayout()
        self.status_combo = QComboBox()
        self.status_combo.addItems(["All", "Waiting", "In Progress", "Completed", "Cancelled"])
        self.status_combo.currentIndexChanged.connect(self.filter_visits)
        status_layout.addWidget(QLabel("Status:"))
        status_layout.addWidget(self.status_combo)
        
        self.department_combo = QComboBox()
        self.department_combo.currentIndexChanged.connect(self.filter_visits)
        status_layout.addWidget(QLabel("Department:"))
        status_layout.addWidget(self.department_combo)
        
        self.doctor_combo = QComboBox()
        self.doctor_combo.currentIndexChanged.connect(self.filter_visits)
        status_layout.addWidget(QLabel("Doctor:"))
        status_layout.addWidget(self.doctor_combo)
        
        queue_layout.addLayout(status_layout)
        
        # Queue Table
        self.queue_table = QTableWidget()
        self.queue_table.setColumnCount(8)
        self.queue_table.setHorizontalHeaderLabels([
            "Visit ID",
            "Patient",
            "Department",
            "Doctor",
            "Type",
            "Status",
            "Waiting Time",
            "Actions"
        ])
        self.queue_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        queue_layout.addWidget(self.queue_table)
        
        # Queue Actions
        action_layout = QHBoxLayout()
        start_btn = QPushButton("Start Visit")
        start_btn.clicked.connect(self.start_visit)
        action_layout.addWidget(start_btn)
        
        complete_btn = QPushButton("Complete Visit")
        complete_btn.clicked.connect(self.complete_visit)
        action_layout.addWidget(complete_btn)
        
        cancel_btn = QPushButton("Cancel Visit")
        cancel_btn.clicked.connect(self.cancel_visit)
        action_layout.addWidget(cancel_btn)
        
        queue_layout.addLayout(action_layout)
        
        # Medical Examination Tab
        examination_tab = QWidget()
        examination_layout = QVBoxLayout(examination_tab)
        
        # Examination Form
        form_layout = QFormLayout()
        
        self.examination_type = QComboBox()
        self.examination_type.addItems([
            "General Examination",
            "Cardiovascular",
            "Respiratory",
            "Gastrointestinal",
            "Neurological",
            "Musculoskeletal",
            "Dermatological",
            "Other"
        ])
        form_layout.addRow("Examination Type:", self.examination_type)
        
        self.findings_text = QTextEdit()
        form_layout.addRow("Findings:", self.findings_text)
        
        self.notes_text = QTextEdit()
        form_layout.addRow("Notes:", self.notes_text)
        
        examination_layout.addLayout(form_layout)
        
        # Save Button
        save_btn = QPushButton("Save Examination")
        save_btn.clicked.connect(self.save_examination)
        examination_layout.addWidget(save_btn)
        
        # Prescription Tab
        prescription_tab = QWidget()
        prescription_layout = QVBoxLayout(prescription_tab)
        
        # Prescription Form
        prescription_form = QFormLayout()
        
        self.medication_combo = QComboBox()
        self.load_medications()
        prescription_form.addRow("Medication:", self.medication_combo)
        
        self.dosage_input = QLineEdit()
        prescription_form.addRow("Dosage:", self.dosage_input)
        
        self.frequency_combo = QComboBox()
        self.frequency_combo.addItems([
            "Once daily",
            "Twice daily",
            "Three times daily",
            "Four times daily",
            "As needed"
        ])
        prescription_form.addRow("Frequency:", self.frequency_combo)
        
        self.duration_input = QLineEdit()
        prescription_form.addRow("Duration:", self.duration_input)
        
        self.quantity_spin = QSpinBox()
        self.quantity_spin.setRange(1, 1000)
        prescription_form.addRow("Quantity:", self.quantity_spin)
        
        prescription_layout.addLayout(prescription_form)
        
        # Add Item Button
        add_item_btn = QPushButton("Add Item")
        add_item_btn.clicked.connect(self.add_prescription_item)
        prescription_layout.addWidget(add_item_btn)
        
        # Items Table
        self.items_table = QTableWidget()
        self.items_table.setColumnCount(7)
        self.items_table.setHorizontalHeaderLabels([
            "Medication",
            "Dosage",
            "Frequency",
            "Duration",
            "Quantity",
            "Notes",
            "Actions"
        ])
        self.items_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        prescription_layout.addWidget(self.items_table)
        
        # Save Button
        save_prescription_btn = QPushButton("Save Prescription")
        save_prescription_btn.clicked.connect(self.save_prescription)
        prescription_layout.addWidget(save_prescription_btn)
        
        # Treatment Plan Tab
        treatment_tab = QWidget()
        treatment_layout = QVBoxLayout(treatment_tab)
        
        # Treatment Form
        treatment_form = QFormLayout()
        
        self.plan_type_combo = QComboBox()
        self.plan_type_combo.addItems([
            "Medical Treatment",
            "Physical Therapy",
            "Diet Plan",
            "Exercise Plan",
            "Lifestyle Changes",
            "Other"
        ])
        treatment_form.addRow("Plan Type:", self.plan_type_combo)
        
        self.description_text = QTextEdit()
        treatment_form.addRow("Description:", self.description_text)
        
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        treatment_form.addRow("Start Date:", self.start_date)
        
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        treatment_form.addRow("End Date:", self.end_date)
        
        treatment_layout.addLayout(treatment_form)
        
        # Save Button
        save_treatment_btn = QPushButton("Save Treatment Plan")
        save_treatment_btn.clicked.connect(self.save_treatment_plan)
        treatment_layout.addWidget(save_treatment_btn)
        
        # Follow-up Tab
        followup_tab = QWidget()
        followup_layout = QVBoxLayout(followup_tab)
        
        # Follow-up Form
        followup_form = QFormLayout()
        
        self.appointment_date = QDateEdit()
        self.appointment_date.setCalendarPopup(True)
        followup_form.addRow("Appointment Date:", self.appointment_date)
        
        self.appointment_time = QTimeEdit()
        followup_form.addRow("Appointment Time:", self.appointment_time)
        
        self.followup_notes = QTextEdit()
        followup_form.addRow("Notes:", self.followup_notes)
        
        followup_layout.addLayout(followup_form)
        
        # Save Button
        save_followup_btn = QPushButton("Schedule Follow-up")
        save_followup_btn.clicked.connect(self.schedule_followup)
        followup_layout.addWidget(save_followup_btn)
        
        # Add tabs
        tabs.addTab(queue_tab, "Patient Queue")
        tabs.addTab(examination_tab, "Medical Examination")
        tabs.addTab(prescription_tab, "Prescription")
        tabs.addTab(treatment_tab, "Treatment Plan")
        tabs.addTab(followup_tab, "Follow-up")
        
        layout.addWidget(tabs)

    def load_visits(self):
        try:
            query = """
                SELECT v.visit_id, CONCAT(p.first_name, ' ', p.last_name) as patient_name,
                       d.department_name, CONCAT(e.first_name, ' ', e.last_name) as doctor_name,
                       v.visit_type, v.status, v.created_at
                FROM outpatient_visits v
                JOIN patients p ON v.patient_id = p.patient_id
                JOIN departments d ON v.department_id = d.department_id
                JOIN employees e ON v.doctor_id = e.employee_id
                WHERE v.visit_date = CURDATE()
                ORDER BY v.created_at ASC
            """
            results = self.db.execute_query(query)
            self.update_queue_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load visits: {str(e)}")

    def update_queue_table(self, results):
        self.queue_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.queue_table.setItem(i, 0, QTableWidgetItem(str(row['visit_id'])))
            self.queue_table.setItem(i, 1, QTableWidgetItem(row['patient_name']))
            self.queue_table.setItem(i, 2, QTableWidgetItem(row['department_name']))
            self.queue_table.setItem(i, 3, QTableWidgetItem(row['doctor_name']))
            self.queue_table.setItem(i, 4, QTableWidgetItem(row['visit_type']))
            self.queue_table.setItem(i, 5, QTableWidgetItem(row['status']))
            
            # Calculate waiting time
            created_at = datetime.strptime(str(row['created_at']), '%Y-%m-%d %H:%M:%S')
            waiting_time = datetime.now() - created_at
            hours = waiting_time.total_seconds() / 3600
            self.queue_table.setItem(i, 6, QTableWidgetItem(f"{hours:.1f} hours"))
            
            # Add action buttons
            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(0, 0, 0, 0)
            
            if row['status'] == 'Waiting':
                start_btn = QPushButton("Start")
                start_btn.clicked.connect(lambda checked, v=row['visit_id']: self.start_visit(v))
                action_layout.addWidget(start_btn)
            
            if row['status'] == 'In Progress':
                complete_btn = QPushButton("Complete")
                complete_btn.clicked.connect(lambda checked, v=row['visit_id']: self.complete_visit(v))
                action_layout.addWidget(complete_btn)
            
            cancel_btn = QPushButton("Cancel")
            cancel_btn.clicked.connect(lambda checked, v=row['visit_id']: self.cancel_visit(v))
            action_layout.addWidget(cancel_btn)
            
            self.queue_table.setCellWidget(i, 7, action_widget)

    def load_departments(self):
        try:
            query = "SELECT department_id, department_name FROM departments ORDER BY department_name"
            results = self.db.execute_query(query)
            self.department_combo.addItem("All Departments", None)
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
            self.doctor_combo.addItem("All Doctors", None)
            for row in results:
                self.doctor_combo.addItem(
                    f"{row['first_name']} {row['last_name']}",
                    row['employee_id']
                )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load doctors: {str(e)}")

    def load_medications(self):
        try:
            query = "SELECT item_code, item_name FROM items WHERE category_id = (SELECT category_id FROM categories WHERE category_name = 'Medications') ORDER BY item_name"
            results = self.db.execute_query(query)
            self.medication_combo.clear()
            for row in results:
                self.medication_combo.addItem(row['item_name'], row['item_code'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load medications: {str(e)}")

    def filter_visits(self):
        try:
            status = self.status_combo.currentText()
            department_id = self.department_combo.currentData()
            doctor_id = self.doctor_combo.currentData()
            
            query = """
                SELECT v.visit_id, CONCAT(p.first_name, ' ', p.last_name) as patient_name,
                       d.department_name, CONCAT(e.first_name, ' ', e.last_name) as doctor_name,
                       v.visit_type, v.status, v.created_at
                FROM outpatient_visits v
                JOIN patients p ON v.patient_id = p.patient_id
                JOIN departments d ON v.department_id = d.department_id
                JOIN employees e ON v.doctor_id = e.employee_id
                WHERE v.visit_date = CURDATE()
            """
            
            if status != "All":
                query += " AND v.status = %s"
            
            if department_id:
                query += " AND v.department_id = %s"
            
            if doctor_id:
                query += " AND v.doctor_id = %s"
            
            query += " ORDER BY v.created_at ASC"
            
            params = []
            if status != "All":
                params.append(status)
            if department_id:
                params.append(department_id)
            if doctor_id:
                params.append(doctor_id)
            
            results = self.db.execute_query(query, tuple(params))
            self.update_queue_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to filter visits: {str(e)}")

    def start_visit(self, visit_id=None):
        try:
            if not visit_id:
                current_row = self.queue_table.currentRow()
                if current_row < 0:
                    QMessageBox.warning(self, "Warning", "Please select a visit")
                    return
                visit_id = int(self.queue_table.item(current_row, 0).text())
            
            query = "UPDATE outpatient_visits SET status = 'In Progress' WHERE visit_id = %s"
            self.db.execute_query(query, (visit_id,))
            self.load_visits()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to start visit: {str(e)}")

    def complete_visit(self, visit_id=None):
        try:
            if not visit_id:
                current_row = self.queue_table.currentRow()
                if current_row < 0:
                    QMessageBox.warning(self, "Warning", "Please select a visit")
                    return
                visit_id = int(self.queue_table.item(current_row, 0).text())
            
            query = "UPDATE outpatient_visits SET status = 'Completed' WHERE visit_id = %s"
            self.db.execute_query(query, (visit_id,))
            self.load_visits()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to complete visit: {str(e)}")

    def cancel_visit(self, visit_id=None):
        try:
            if not visit_id:
                current_row = self.queue_table.currentRow()
                if current_row < 0:
                    QMessageBox.warning(self, "Warning", "Please select a visit")
                    return
                visit_id = int(self.queue_table.item(current_row, 0).text())
            
            query = "UPDATE outpatient_visits SET status = 'Cancelled' WHERE visit_id = %s"
            self.db.execute_query(query, (visit_id,))
            self.load_visits()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to cancel visit: {str(e)}")

    def save_examination(self):
        try:
            current_row = self.queue_table.currentRow()
            if current_row < 0:
                QMessageBox.warning(self, "Warning", "Please select a visit")
                return
            
            visit_id = int(self.queue_table.item(current_row, 0).text())
            examination_type = self.examination_type.currentText()
            findings = self.findings_text.toPlainText()
            notes = self.notes_text.toPlainText()
            
            query = """
                INSERT INTO medical_examinations (visit_id, examination_type, findings, notes)
                VALUES (%s, %s, %s, %s)
            """
            self.db.execute_query(query, (visit_id, examination_type, findings, notes))
            
            QMessageBox.information(self, "Success", "Examination saved successfully")
            
            # Clear form
            self.findings_text.clear()
            self.notes_text.clear()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save examination: {str(e)}")

    def add_prescription_item(self):
        try:
            current_row = self.queue_table.currentRow()
            if current_row < 0:
                QMessageBox.warning(self, "Warning", "Please select a visit")
                return
            
            medication = self.medication_combo.currentText()
            dosage = self.dosage_input.text()
            frequency = self.frequency_combo.currentText()
            duration = self.duration_input.text()
            quantity = self.quantity_spin.value()
            
            row = self.items_table.rowCount()
            self.items_table.insertRow(row)
            self.items_table.setItem(row, 0, QTableWidgetItem(medication))
            self.items_table.setItem(row, 1, QTableWidgetItem(dosage))
            self.items_table.setItem(row, 2, QTableWidgetItem(frequency))
            self.items_table.setItem(row, 3, QTableWidgetItem(duration))
            self.items_table.setItem(row, 4, QTableWidgetItem(str(quantity)))
            
            # Add delete button
            delete_btn = QPushButton("Delete")
            delete_btn.clicked.connect(lambda checked, r=row: self.delete_prescription_item(r))
            self.items_table.setCellWidget(row, 6, delete_btn)
            
            # Clear form
            self.dosage_input.clear()
            self.duration_input.clear()
            self.quantity_spin.setValue(1)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to add prescription item: {str(e)}")

    def delete_prescription_item(self, row):
        self.items_table.removeRow(row)

    def save_prescription(self):
        try:
            current_row = self.queue_table.currentRow()
            if current_row < 0:
                QMessageBox.warning(self, "Warning", "Please select a visit")
                return
            
            visit_id = int(self.queue_table.item(current_row, 0).text())
            
            # Insert prescription
            query = """
                INSERT INTO prescriptions (visit_id, prescription_date)
                VALUES (%s, CURDATE())
            """
            prescription_id = self.db.execute_query(query, (visit_id,), fetch_last_id=True)
            
            # Insert prescription items
            for row in range(self.items_table.rowCount()):
                query = """
                    INSERT INTO prescription_items (
                        prescription_id, item_code, item_name,
                        dosage, frequency, duration, quantity
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
                self.db.execute_query(
                    query,
                    (prescription_id,
                     self.medication_combo.currentData(),
                     self.items_table.item(row, 0).text(),
                     self.items_table.item(row, 1).text(),
                     self.items_table.item(row, 2).text(),
                     self.items_table.item(row, 3).text(),
                     int(self.items_table.item(row, 4).text()))
                )
            
            QMessageBox.information(self, "Success", "Prescription saved successfully")
            
            # Clear form
            self.items_table.setRowCount(0)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save prescription: {str(e)}")

    def save_treatment_plan(self):
        try:
            current_row = self.queue_table.currentRow()
            if current_row < 0:
                QMessageBox.warning(self, "Warning", "Please select a visit")
                return
            
            visit_id = int(self.queue_table.item(current_row, 0).text())
            plan_type = self.plan_type_combo.currentText()
            description = self.description_text.toPlainText()
            start_date = self.start_date.date()
            end_date = self.end_date.date()
            
            query = """
                INSERT INTO treatment_plans (
                    visit_id, plan_type, description,
                    start_date, end_date
                )
                VALUES (%s, %s, %s, %s, %s)
            """
            self.db.execute_query(
                query,
                (visit_id, plan_type, description, start_date, end_date)
            )
            
            QMessageBox.information(self, "Success", "Treatment plan saved successfully")
            
            # Clear form
            self.description_text.clear()
            self.start_date.setDate(QDate.currentDate())
            self.end_date.setDate(QDate.currentDate())
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save treatment plan: {str(e)}")

    def schedule_followup(self):
        try:
            current_row = self.queue_table.currentRow()
            if current_row < 0:
                QMessageBox.warning(self, "Warning", "Please select a visit")
                return
            
            visit_id = int(self.queue_table.item(current_row, 0).text())
            patient_id = int(self.queue_table.item(current_row, 1).text().split()[0])
            doctor_id = int(self.queue_table.item(current_row, 3).text().split()[0])
            appointment_date = self.appointment_date.date()
            appointment_time = self.appointment_time.time()
            notes = self.followup_notes.toPlainText()
            
            query = """
                INSERT INTO follow_up_appointments (
                    visit_id, patient_id, doctor_id,
                    appointment_date, appointment_time, notes
                )
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            self.db.execute_query(
                query,
                (visit_id, patient_id, doctor_id,
                 appointment_date, appointment_time, notes)
            )
            
            QMessageBox.information(self, "Success", "Follow-up appointment scheduled successfully")
            
            # Clear form
            self.followup_notes.clear()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to schedule follow-up: {str(e)}") 