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

class QueueWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.init_ui()
        self.load_queue_types()
        self.load_queue_numbers()
        self.load_doctor_schedules()
        self.load_doctor_quotas()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Tabs
        tabs = QTabWidget()
        
        # Queue Management Tab
        queue_tab = QWidget()
        queue_layout = QVBoxLayout(queue_tab)
        
        # Queue Type Selection
        type_layout = QHBoxLayout()
        self.type_combo = QComboBox()
        self.type_combo.currentIndexChanged.connect(self.load_queue_numbers)
        type_layout.addWidget(QLabel("Queue Type:"))
        type_layout.addWidget(self.type_combo)
        queue_layout.addLayout(type_layout)
        
        # Queue Numbers Table
        self.queue_table = QTableWidget()
        self.queue_table.setColumnCount(6)
        self.queue_table.setHorizontalHeaderLabels([
            "Queue Number",
            "Patient Name",
            "Priority",
            "Status",
            "Counter",
            "Created At"
        ])
        self.queue_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        queue_layout.addWidget(self.queue_table)
        
        # Queue Actions
        action_layout = QHBoxLayout()
        add_btn = QPushButton("Add Queue")
        add_btn.clicked.connect(self.add_queue)
        action_layout.addWidget(add_btn)
        
        call_btn = QPushButton("Call Next")
        call_btn.clicked.connect(self.call_next)
        action_layout.addWidget(call_btn)
        
        complete_btn = QPushButton("Complete")
        complete_btn.clicked.connect(self.complete_queue)
        action_layout.addWidget(complete_btn)
        
        queue_layout.addLayout(action_layout)
        
        # Doctor Schedule Tab
        schedule_tab = QWidget()
        schedule_layout = QVBoxLayout(schedule_tab)
        
        # Doctor Selection
        doctor_layout = QHBoxLayout()
        self.doctor_combo = QComboBox()
        self.doctor_combo.currentIndexChanged.connect(self.load_doctor_schedules)
        doctor_layout.addWidget(QLabel("Doctor:"))
        doctor_layout.addWidget(self.doctor_combo)
        schedule_layout.addWidget(doctor_layout)
        
        # Schedule Table
        self.schedule_table = QTableWidget()
        self.schedule_table.setColumnCount(5)
        self.schedule_table.setHorizontalHeaderLabels([
            "Day",
            "Start Time",
            "End Time",
            "Max Patients",
            "Status"
        ])
        self.schedule_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        schedule_layout.addWidget(self.schedule_table)
        
        # Schedule Actions
        schedule_action_layout = QHBoxLayout()
        add_schedule_btn = QPushButton("Add Schedule")
        add_schedule_btn.clicked.connect(self.add_schedule)
        schedule_action_layout.addWidget(add_schedule_btn)
        
        edit_schedule_btn = QPushButton("Edit Schedule")
        edit_schedule_btn.clicked.connect(self.edit_schedule)
        schedule_action_layout.addWidget(edit_schedule_btn)
        
        schedule_layout.addLayout(schedule_action_layout)
        
        # Add tabs
        tabs.addTab(queue_tab, "Queue Management")
        tabs.addTab(schedule_tab, "Doctor Schedules")
        
        layout.addWidget(tabs)

    def load_queue_types(self):
        try:
            query = "SELECT type_id, type_name FROM queue_types WHERE is_active = TRUE ORDER BY type_name"
            results = self.db.execute_query(query)
            self.type_combo.clear()
            for row in results:
                self.type_combo.addItem(row['type_name'], row['type_id'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load queue types: {str(e)}")

    def load_queue_numbers(self):
        try:
            type_id = self.type_combo.currentData()
            if not type_id:
                return
                
            query = """
                SELECT q.queue_number, p.first_name, p.last_name,
                       q.priority, q.status, c.counter_name, q.created_at
                FROM queue_numbers q
                JOIN patients p ON q.patient_id = p.patient_id
                LEFT JOIN queue_counters c ON q.counter_id = c.counter_id
                WHERE q.type_id = %s AND DATE(q.created_at) = CURDATE()
                ORDER BY q.created_at DESC
            """
            results = self.db.execute_query(query, (type_id,))
            self.update_queue_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load queue numbers: {str(e)}")

    def update_queue_table(self, results):
        self.queue_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.queue_table.setItem(i, 0, QTableWidgetItem(row['queue_number']))
            self.queue_table.setItem(i, 1, QTableWidgetItem(f"{row['first_name']} {row['last_name']}"))
            
            priority_item = QTableWidgetItem(row['priority'])
            priority_item.setForeground(QColor("red" if row['priority'] == 'Emergency' else
                                              "orange" if row['priority'] == 'Priority' else
                                              "black"))
            self.queue_table.setItem(i, 2, priority_item)
            
            status_item = QTableWidgetItem(row['status'])
            status_item.setForeground(QColor("green" if row['status'] == 'Served' else
                                            "blue" if row['status'] == 'Called' else
                                            "red" if row['status'] == 'Cancelled' else
                                            "black"))
            self.queue_table.setItem(i, 3, status_item)
            
            self.queue_table.setItem(i, 4, QTableWidgetItem(row['counter_name'] or '-'))
            self.queue_table.setItem(i, 5, QTableWidgetItem(str(row['created_at'])))

    def add_queue(self):
        try:
            type_id = self.type_combo.currentData()
            if not type_id:
                QMessageBox.warning(self, "Warning", "Please select a queue type")
                return
                
            dialog = AddQueueDialog(self, type_id)
            if dialog.exec():
                self.load_queue_numbers()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to add queue: {str(e)}")

    def call_next(self):
        try:
            type_id = self.type_combo.currentData()
            if not type_id:
                QMessageBox.warning(self, "Warning", "Please select a queue type")
                return
                
            # Get next waiting queue number
            query = """
                SELECT q.queue_id, q.queue_number, p.first_name, p.last_name
                FROM queue_numbers q
                JOIN patients p ON q.patient_id = p.patient_id
                WHERE q.type_id = %s AND q.status = 'Waiting'
                ORDER BY q.priority DESC, q.created_at ASC
                LIMIT 1
            """
            result = self.db.execute_query(query, (type_id,), fetch_one=True)
            
            if result:
                # Update status to Called
                update_query = "UPDATE queue_numbers SET status = 'Called' WHERE queue_id = %s"
                self.db.execute_query(update_query, (result['queue_id'],))
                
                QMessageBox.information(self, "Next Queue",
                                      f"Queue number {result['queue_number']} for "
                                      f"{result['first_name']} {result['last_name']}")
                
                self.load_queue_numbers()
            else:
                QMessageBox.information(self, "No Queue", "No waiting queue numbers")
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to call next queue: {str(e)}")

    def complete_queue(self):
        try:
            current_row = self.queue_table.currentRow()
            if current_row < 0:
                QMessageBox.warning(self, "Warning", "Please select a queue number")
                return
                
            queue_number = self.queue_table.item(current_row, 0).text()
            
            # Update status to Served
            query = "UPDATE queue_numbers SET status = 'Served' WHERE queue_number = %s"
            self.db.execute_query(query, (queue_number,))
            
            QMessageBox.information(self, "Success", f"Queue number {queue_number} completed")
            self.load_queue_numbers()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to complete queue: {str(e)}")

    def load_doctor_schedules(self):
        try:
            doctor_id = self.doctor_combo.currentData()
            if not doctor_id:
                return
                
            query = """
                SELECT schedule_id, day_of_week, start_time, end_time,
                       max_patients, is_active
                FROM doctor_schedules
                WHERE doctor_id = %s
                ORDER BY day_of_week
            """
            results = self.db.execute_query(query, (doctor_id,))
            self.update_schedule_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load doctor schedules: {str(e)}")

    def update_schedule_table(self, results):
        self.schedule_table.setRowCount(len(results))
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        
        for i, row in enumerate(results):
            self.schedule_table.setItem(i, 0, QTableWidgetItem(days[row['day_of_week']]))
            self.schedule_table.setItem(i, 1, QTableWidgetItem(str(row['start_time'])))
            self.schedule_table.setItem(i, 2, QTableWidgetItem(str(row['end_time'])))
            self.schedule_table.setItem(i, 3, QTableWidgetItem(str(row['max_patients'])))
            
            status_item = QTableWidgetItem("Active" if row['is_active'] else "Inactive")
            status_item.setForeground(QColor("green" if row['is_active'] else "red"))
            self.schedule_table.setItem(i, 4, status_item)

    def add_schedule(self):
        try:
            doctor_id = self.doctor_combo.currentData()
            if not doctor_id:
                QMessageBox.warning(self, "Warning", "Please select a doctor")
                return
                
            dialog = AddScheduleDialog(self, doctor_id)
            if dialog.exec():
                self.load_doctor_schedules()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to add schedule: {str(e)}")

    def edit_schedule(self):
        try:
            current_row = self.schedule_table.currentRow()
            if current_row < 0:
                QMessageBox.warning(self, "Warning", "Please select a schedule")
                return
                
            schedule_id = self.schedule_table.item(current_row, 0).data(Qt.ItemDataRole.UserRole)
            dialog = EditScheduleDialog(self, schedule_id)
            if dialog.exec():
                self.load_doctor_schedules()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to edit schedule: {str(e)}")

class AddQueueDialog(QDialog):
    def __init__(self, parent=None, type_id=None):
        super().__init__(parent)
        self.db = Database()
        self.type_id = type_id
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Add Queue")
        self.setModal(True)
        layout = QVBoxLayout(self)

        # Form
        form_layout = QFormLayout()
        
        # Patient Selection
        self.patient_combo = QComboBox()
        self.load_patients()
        form_layout.addRow("Patient:", self.patient_combo)
        
        # Priority Selection
        self.priority_combo = QComboBox()
        self.priority_combo.addItems(["Normal", "Priority", "Emergency"])
        form_layout.addRow("Priority:", self.priority_combo)
        
        # Counter Selection
        self.counter_combo = QComboBox()
        self.load_counters()
        form_layout.addRow("Counter:", self.counter_combo)
        
        layout.addLayout(form_layout)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Save")
        save_button.clicked.connect(self.save_queue)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_patients(self):
        try:
            query = "SELECT patient_id, first_name, last_name FROM patients ORDER BY first_name, last_name"
            results = self.db.execute_query(query)
            for row in results:
                self.patient_combo.addItem(f"{row['first_name']} {row['last_name']}", row['patient_id'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load patients: {str(e)}")

    def load_counters(self):
        try:
            query = "SELECT counter_id, counter_name FROM queue_counters WHERE type_id = %s AND is_active = TRUE"
            results = self.db.execute_query(query, (self.type_id,))
            self.counter_combo.addItem("Select Counter", None)
            for row in results:
                self.counter_combo.addItem(row['counter_name'], row['counter_id'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load counters: {str(e)}")

    def save_queue(self):
        try:
            patient_id = self.patient_combo.currentData()
            counter_id = self.counter_combo.currentData()
            priority = self.priority_combo.currentText()
            
            # Generate queue number
            query = """
                SELECT COUNT(*) as count
                FROM queue_numbers
                WHERE type_id = %s AND DATE(created_at) = CURDATE()
            """
            result = self.db.execute_query(query, (self.type_id,), fetch_one=True)
            queue_number = f"{datetime.now().strftime('%Y%m%d')}{result['count'] + 1:03d}"
            
            # Insert queue number
            query = """
                INSERT INTO queue_numbers (type_id, counter_id, patient_id,
                                         queue_number, priority)
                VALUES (%s, %s, %s, %s, %s)
            """
            self.db.execute_query(
                query,
                (self.type_id, counter_id, patient_id, queue_number, priority)
            )
            
            QMessageBox.information(self, "Success", f"Queue number {queue_number} created")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save queue: {str(e)}")

class AddScheduleDialog(QDialog):
    def __init__(self, parent=None, doctor_id=None):
        super().__init__(parent)
        self.db = Database()
        self.doctor_id = doctor_id
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Add Schedule")
        self.setModal(True)
        layout = QVBoxLayout(self)

        # Form
        form_layout = QFormLayout()
        
        # Day Selection
        self.day_combo = QComboBox()
        self.day_combo.addItems([
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday"
        ])
        form_layout.addRow("Day:", self.day_combo)
        
        # Time Selection
        self.start_time = QTimeEdit()
        self.start_time.setTime(QTime(8, 0))  # Default to 8:00 AM
        form_layout.addRow("Start Time:", self.start_time)
        
        self.end_time = QTimeEdit()
        self.end_time.setTime(QTime(17, 0))  # Default to 5:00 PM
        form_layout.addRow("End Time:", self.end_time)
        
        # Max Patients
        self.max_patients = QSpinBox()
        self.max_patients.setRange(1, 100)
        self.max_patients.setValue(20)
        form_layout.addRow("Max Patients:", self.max_patients)
        
        layout.addLayout(form_layout)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Save")
        save_button.clicked.connect(self.save_schedule)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def save_schedule(self):
        try:
            day_of_week = self.day_combo.currentIndex()
            start_time = self.start_time.time()
            end_time = self.end_time.time()
            max_patients = self.max_patients.value()
            
            query = """
                INSERT INTO doctor_schedules (doctor_id, day_of_week,
                                            start_time, end_time,
                                            max_patients)
                VALUES (%s, %s, %s, %s, %s)
            """
            self.db.execute_query(
                query,
                (self.doctor_id, day_of_week, start_time, end_time, max_patients)
            )
            
            QMessageBox.information(self, "Success", "Schedule added successfully")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save schedule: {str(e)}")

class EditScheduleDialog(QDialog):
    def __init__(self, parent=None, schedule_id=None):
        super().__init__(parent)
        self.db = Database()
        self.schedule_id = schedule_id
        self.init_ui()
        self.load_schedule()

    def init_ui(self):
        self.setWindowTitle("Edit Schedule")
        self.setModal(True)
        layout = QVBoxLayout(self)

        # Form
        form_layout = QFormLayout()
        
        # Day Selection
        self.day_combo = QComboBox()
        self.day_combo.addItems([
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday"
        ])
        form_layout.addRow("Day:", self.day_combo)
        
        # Time Selection
        self.start_time = QTimeEdit()
        form_layout.addRow("Start Time:", self.start_time)
        
        self.end_time = QTimeEdit()
        form_layout.addRow("End Time:", self.end_time)
        
        # Max Patients
        self.max_patients = QSpinBox()
        self.max_patients.setRange(1, 100)
        form_layout.addRow("Max Patients:", self.max_patients)
        
        # Active Status
        self.is_active = QCheckBox("Active")
        form_layout.addRow("Status:", self.is_active)
        
        layout.addLayout(form_layout)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Save")
        save_button.clicked.connect(self.save_schedule)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_schedule(self):
        try:
            query = """
                SELECT day_of_week, start_time, end_time,
                       max_patients, is_active
                FROM doctor_schedules
                WHERE schedule_id = %s
            """
            result = self.db.execute_query(query, (self.schedule_id,), fetch_one=True)
            
            if result:
                self.day_combo.setCurrentIndex(result['day_of_week'])
                self.start_time.setTime(result['start_time'])
                self.end_time.setTime(result['end_time'])
                self.max_patients.setValue(result['max_patients'])
                self.is_active.setChecked(result['is_active'])
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load schedule: {str(e)}")

    def save_schedule(self):
        try:
            day_of_week = self.day_combo.currentIndex()
            start_time = self.start_time.time()
            end_time = self.end_time.time()
            max_patients = self.max_patients.value()
            is_active = self.is_active.isChecked()
            
            query = """
                UPDATE doctor_schedules
                SET day_of_week = %s,
                    start_time = %s,
                    end_time = %s,
                    max_patients = %s,
                    is_active = %s
                WHERE schedule_id = %s
            """
            self.db.execute_query(
                query,
                (day_of_week, start_time, end_time, max_patients, is_active, self.schedule_id)
            )
            
            QMessageBox.information(self, "Success", "Schedule updated successfully")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to update schedule: {str(e)}") 