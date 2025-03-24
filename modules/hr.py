from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QLabel, QTableWidget, QTableWidgetItem, QComboBox,
                            QLineEdit, QDateEdit, QMessageBox, QDialog,
                            QFormLayout, QTextEdit, QTabWidget, QSpinBox,
                            QListWidget, QListWidgetItem, QScrollArea, QFileDialog,
                            QCheckBox, QGroupBox, QTreeWidget, QTreeWidgetItem,
                            QDoubleSpinBox, QTableWidget, QHeaderView, QTimeEdit)
from PyQt6.QtCore import Qt, QDate, QTime
from PyQt6.QtGui import QTextCharFormat, QColor, QFont, QTextCursor
from database import Database
import datetime
import csv
from datetime import datetime, timedelta
import os

class HRWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.init_ui()
        self.load_employees()
        self.load_attendance()
        self.load_leave_requests()
        self.load_payroll()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Tabs
        tabs = QTabWidget()
        
        # Employees Tab
        employees_tab = QWidget()
        employees_layout = QVBoxLayout(employees_tab)
        
        # Search and Filter
        filter_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Cari karyawan...")
        self.search_input.textChanged.connect(self.search_employees)
        filter_layout.addWidget(self.search_input)
        
        self.department_filter = QComboBox()
        self.department_filter.addItem("Semua Departemen")
        self.load_departments()
        self.department_filter.currentTextChanged.connect(self.filter_employees)
        filter_layout.addWidget(self.department_filter)
        
        employees_layout.addLayout(filter_layout)
        
        # Employees Table
        self.employees_table = QTableWidget()
        self.employees_table.setColumnCount(6)
        self.employees_table.setHorizontalHeaderLabels([
            "NIP",
            "Nama",
            "Jabatan",
            "Departemen",
            "Status",
            "Aksi"
        ])
        self.employees_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        employees_layout.addWidget(self.employees_table)
        
        # Buttons
        button_layout = QHBoxLayout()
        new_employee_btn = QPushButton("Karyawan Baru")
        new_employee_btn.clicked.connect(self.add_employee)
        button_layout.addWidget(new_employee_btn)
        
        employees_layout.addLayout(button_layout)
        
        # Attendance Tab
        attendance_tab = QWidget()
        attendance_layout = QVBoxLayout(attendance_tab)
        
        # Date Selection
        date_layout = QHBoxLayout()
        self.attendance_date = QDateEdit()
        self.attendance_date.setDate(QDate.currentDate())
        self.attendance_date.dateChanged.connect(self.load_attendance)
        date_layout.addWidget(QLabel("Tanggal:"))
        date_layout.addWidget(self.attendance_date)
        attendance_layout.addLayout(date_layout)
        
        # Attendance Table
        self.attendance_table = QTableWidget()
        self.attendance_table.setColumnCount(5)
        self.attendance_table.setHorizontalHeaderLabels([
            "NIP",
            "Nama",
            "Check In",
            "Check Out",
            "Status"
        ])
        self.attendance_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        attendance_layout.addWidget(self.attendance_table)
        
        # Leave Requests Tab
        leave_tab = QWidget()
        leave_layout = QVBoxLayout(leave_tab)
        
        # Leave Requests Table
        self.leave_table = QTableWidget()
        self.leave_table.setColumnCount(6)
        self.leave_table.setHorizontalHeaderLabels([
            "NIP",
            "Nama",
            "Jenis Cuti",
            "Tanggal Mulai",
            "Tanggal Selesai",
            "Status"
        ])
        self.leave_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        leave_layout.addWidget(self.leave_table)
        
        # Buttons
        leave_button_layout = QHBoxLayout()
        new_leave_btn = QPushButton("Pengajuan Cuti")
        new_leave_btn.clicked.connect(self.add_leave_request)
        leave_button_layout.addWidget(new_leave_btn)
        
        leave_layout.addLayout(leave_button_layout)
        
        # Payroll Tab
        payroll_tab = QWidget()
        payroll_layout = QVBoxLayout(payroll_tab)
        
        # Month Selection
        month_layout = QHBoxLayout()
        self.payroll_month = QSpinBox()
        self.payroll_month.setRange(1, 12)
        self.payroll_month.setValue(datetime.now().month)
        month_layout.addWidget(QLabel("Bulan:"))
        month_layout.addWidget(self.payroll_month)
        
        self.payroll_year = QSpinBox()
        self.payroll_year.setRange(2000, 2100)
        self.payroll_year.setValue(datetime.now().year)
        month_layout.addWidget(QLabel("Tahun:"))
        month_layout.addWidget(self.payroll_year)
        
        process_btn = QPushButton("Proses Gaji")
        process_btn.clicked.connect(self.process_payroll)
        month_layout.addWidget(process_btn)
        
        payroll_layout.addLayout(month_layout)
        
        # Payroll Table
        self.payroll_table = QTableWidget()
        self.payroll_table.setColumnCount(6)
        self.payroll_table.setHorizontalHeaderLabels([
            "NIP",
            "Nama",
            "Gaji Pokok",
            "Tunjangan",
            "Potongan",
            "Total"
        ])
        self.payroll_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        payroll_layout.addWidget(self.payroll_table)
        
        # Add tabs
        tabs.addTab(employees_tab, "Karyawan")
        tabs.addTab(attendance_tab, "Absensi")
        tabs.addTab(leave_tab, "Cuti")
        tabs.addTab(payroll_tab, "Gaji")
        
        layout.addWidget(tabs)

    def load_departments(self):
        try:
            query = "SELECT department_name FROM departments ORDER BY department_name"
            results = self.db.execute_query(query)
            for row in results:
                self.department_filter.addItem(row['department_name'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat departemen: {str(e)}")

    def load_employees(self):
        try:
            query = """
                SELECT e.employee_number, e.first_name, e.last_name,
                       p.position_name, d.department_name, e.status
                FROM employees e
                JOIN positions p ON e.position_id = p.position_id
                JOIN departments d ON p.department_id = d.department_id
                ORDER BY e.first_name
            """
            results = self.db.execute_query(query)
            self.update_employees_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat karyawan: {str(e)}")

    def update_employees_table(self, results):
        self.employees_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.employees_table.setItem(i, 0, QTableWidgetItem(row['employee_number']))
            self.employees_table.setItem(i, 1, QTableWidgetItem(f"{row['first_name']} {row['last_name']}"))
            self.employees_table.setItem(i, 2, QTableWidgetItem(row['position_name']))
            self.employees_table.setItem(i, 3, QTableWidgetItem(row['department_name']))
            
            status_item = QTableWidgetItem(row['status'])
            if row['status'] == 'Active':
                status_item.setForeground(QColor("green"))
            elif row['status'] == 'Inactive':
                status_item.setForeground(QColor("red"))
            else:
                status_item.setForeground(QColor("orange"))
            
            self.employees_table.setItem(i, 4, status_item)
            
            # Action buttons
            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(0, 0, 0, 0)
            
            edit_btn = QPushButton("Edit")
            edit_btn.clicked.connect(lambda checked, r=i: self.edit_employee(r))
            action_layout.addWidget(edit_btn)
            
            self.employees_table.setCellWidget(i, 5, action_widget)

    def load_attendance(self):
        try:
            query = """
                SELECT e.employee_number, e.first_name, e.last_name,
                       a.check_in, a.check_out, a.status
                FROM employees e
                LEFT JOIN attendance a ON e.employee_id = a.employee_id
                AND a.date = %s
                WHERE e.status = 'Active'
                ORDER BY e.first_name
            """
            results = self.db.execute_query(query, (self.attendance_date.date().toPyDate(),))
            self.update_attendance_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat absensi: {str(e)}")

    def update_attendance_table(self, results):
        self.attendance_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.attendance_table.setItem(i, 0, QTableWidgetItem(row['employee_number']))
            self.attendance_table.setItem(i, 1, QTableWidgetItem(f"{row['first_name']} {row['last_name']}"))
            
            check_in = row['check_in'].strftime('%H:%M') if row['check_in'] else '-'
            check_out = row['check_out'].strftime('%H:%M') if row['check_out'] else '-'
            
            self.attendance_table.setItem(i, 2, QTableWidgetItem(check_in))
            self.attendance_table.setItem(i, 3, QTableWidgetItem(check_out))
            
            status_item = QTableWidgetItem(row['status'] or 'Absent')
            if row['status'] == 'Present':
                status_item.setForeground(QColor("green"))
            elif row['status'] == 'Late':
                status_item.setForeground(QColor("orange"))
            elif row['status'] == 'Early Leave':
                status_item.setForeground(QColor("blue"))
            else:
                status_item.setForeground(QColor("red"))
            
            self.attendance_table.setItem(i, 4, status_item)

    def load_leave_requests(self):
        try:
            query = """
                SELECT e.employee_number, e.first_name, e.last_name,
                       lt.type_name, lr.start_date, lr.end_date, lr.status
                FROM leave_requests lr
                JOIN employees e ON lr.employee_id = e.employee_id
                JOIN leave_types lt ON lr.leave_type_id = lt.type_id
                ORDER BY lr.start_date DESC
            """
            results = self.db.execute_query(query)
            self.update_leave_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat pengajuan cuti: {str(e)}")

    def update_leave_table(self, results):
        self.leave_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.leave_table.setItem(i, 0, QTableWidgetItem(row['employee_number']))
            self.leave_table.setItem(i, 1, QTableWidgetItem(f"{row['first_name']} {row['last_name']}"))
            self.leave_table.setItem(i, 2, QTableWidgetItem(row['type_name']))
            self.leave_table.setItem(i, 3, QTableWidgetItem(str(row['start_date'])))
            self.leave_table.setItem(i, 4, QTableWidgetItem(str(row['end_date'])))
            
            status_item = QTableWidgetItem(row['status'])
            if row['status'] == 'Approved':
                status_item.setForeground(QColor("green"))
            elif row['status'] == 'Pending':
                status_item.setForeground(QColor("orange"))
            else:
                status_item.setForeground(QColor("red"))
            
            self.leave_table.setItem(i, 5, status_item)

    def load_payroll(self):
        try:
            query = """
                SELECT e.employee_number, e.first_name, e.last_name,
                       p.base_salary, p.allowances, p.deductions,
                       p.net_salary
                FROM employees e
                JOIN positions p ON e.position_id = p.position_id
                WHERE e.status = 'Active'
                ORDER BY e.first_name
            """
            results = self.db.execute_query(query)
            self.update_payroll_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat gaji: {str(e)}")

    def update_payroll_table(self, results):
        self.payroll_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.payroll_table.setItem(i, 0, QTableWidgetItem(row['employee_number']))
            self.payroll_table.setItem(i, 1, QTableWidgetItem(f"{row['first_name']} {row['last_name']}"))
            self.payroll_table.setItem(i, 2, QTableWidgetItem(f"Rp {row['base_salary']:,.0f}"))
            self.payroll_table.setItem(i, 3, QTableWidgetItem(f"Rp {row['allowances']:,.0f}"))
            self.payroll_table.setItem(i, 4, QTableWidgetItem(f"Rp {row['deductions']:,.0f}"))
            self.payroll_table.setItem(i, 5, QTableWidgetItem(f"Rp {row['net_salary']:,.0f}"))

    def search_employees(self):
        search_text = self.search_input.text()
        try:
            query = """
                SELECT e.employee_number, e.first_name, e.last_name,
                       p.position_name, d.department_name, e.status
                FROM employees e
                JOIN positions p ON e.position_id = p.position_id
                JOIN departments d ON p.department_id = d.department_id
                WHERE e.employee_number LIKE %s OR e.first_name LIKE %s OR e.last_name LIKE %s
                ORDER BY e.first_name
            """
            results = self.db.execute_query(query, (f"%{search_text}%", f"%{search_text}%", f"%{search_text}%"))
            self.update_employees_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal mencari karyawan: {str(e)}")

    def filter_employees(self):
        department = self.department_filter.currentText()
        if department == "Semua Departemen":
            self.load_employees()
            return
            
        try:
            query = """
                SELECT e.employee_number, e.first_name, e.last_name,
                       p.position_name, d.department_name, e.status
                FROM employees e
                JOIN positions p ON e.position_id = p.position_id
                JOIN departments d ON p.department_id = d.department_id
                WHERE d.department_name = %s
                ORDER BY e.first_name
            """
            results = self.db.execute_query(query, (department,))
            self.update_employees_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memfilter karyawan: {str(e)}")

    def add_employee(self):
        dialog = EmployeeDialog(self)
        if dialog.exec():
            self.load_employees()

    def edit_employee(self, row):
        employee_number = self.employees_table.item(row, 0).text()
        dialog = EmployeeDialog(self, employee_number)
        if dialog.exec():
            self.load_employees()

    def add_leave_request(self):
        dialog = LeaveRequestDialog(self)
        if dialog.exec():
            self.load_leave_requests()

    def process_payroll(self):
        try:
            # Start transaction
            self.db.execute_query("START TRANSACTION")
            
            month = self.payroll_month.value()
            year = self.payroll_year.value()
            
            # Get active employees
            query = """
                SELECT e.employee_id, p.base_salary
                FROM employees e
                JOIN positions p ON e.position_id = p.position_id
                WHERE e.status = 'Active'
            """
            results = self.db.execute_query(query)
            
            for row in results:
                # Calculate allowances and deductions
                allowances = 0
                deductions = 0
                
                # Get attendance for the month
                query = """
                    SELECT COUNT(*) as present_days
                    FROM attendance
                    WHERE employee_id = %s
                    AND MONTH(date) = %s
                    AND YEAR(date) = %s
                    AND status = 'Present'
                """
                result = self.db.execute_query(query, (row['employee_id'], month, year), fetch_one=True)
                present_days = result['present_days']
                
                # Calculate overtime
                query = """
                    SELECT COUNT(*) as late_days
                    FROM attendance
                    WHERE employee_id = %s
                    AND MONTH(date) = %s
                    AND YEAR(date) = %s
                    AND status = 'Late'
                """
                result = self.db.execute_query(query, (row['employee_id'], month, year), fetch_one=True)
                late_days = result['late_days']
                
                # Calculate deductions for late attendance
                deductions += late_days * 50000  # Rp 50,000 per late day
                
                # Calculate net salary
                net_salary = row['base_salary'] + allowances - deductions
                
                # Insert payroll record
                query = """
                    INSERT INTO payroll (employee_id, month, year, base_salary,
                                      allowances, deductions, net_salary)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
                self.db.execute_query(
                    query,
                    (
                        row['employee_id'],
                        month,
                        year,
                        row['base_salary'],
                        allowances,
                        deductions,
                        net_salary
                    )
                )
            
            # Commit transaction
            self.db.execute_query("COMMIT")
            
            QMessageBox.information(self, "Sukses", "Gaji berhasil diproses!")
            self.load_payroll()
            
        except Exception as e:
            self.db.execute_query("ROLLBACK")
            QMessageBox.critical(self, "Error", f"Gagal memproses gaji: {str(e)}")

class EmployeeDialog(QDialog):
    def __init__(self, parent=None, employee_number=None):
        super().__init__(parent)
        self.db = Database()
        self.employee_number = employee_number
        self.init_ui()
        if employee_number:
            self.load_employee_data()

    def init_ui(self):
        self.setWindowTitle("Data Karyawan")
        self.setModal(True)
        self.setMinimumSize(500, 400)
        layout = QVBoxLayout(self)

        # Form
        form_layout = QFormLayout()
        
        self.employee_number = QLineEdit()
        form_layout.addRow("NIP:", self.employee_number)
        
        self.first_name = QLineEdit()
        form_layout.addRow("Nama Depan:", self.first_name)
        
        self.last_name = QLineEdit()
        form_layout.addRow("Nama Belakang:", self.last_name)
        
        self.position_combo = QComboBox()
        self.load_positions()
        form_layout.addRow("Jabatan:", self.position_combo)
        
        self.hire_date = QDateEdit()
        self.hire_date.setDate(QDate.currentDate())
        form_layout.addRow("Tanggal Masuk:", self.hire_date)
        
        self.birth_date = QDateEdit()
        self.birth_date.setDate(QDate.currentDate())
        form_layout.addRow("Tanggal Lahir:", self.birth_date)
        
        self.gender = QComboBox()
        self.gender.addItems(["L", "P"])
        form_layout.addRow("Jenis Kelamin:", self.gender)
        
        self.address = QTextEdit()
        self.address.setMaximumHeight(100)
        form_layout.addRow("Alamat:", self.address)
        
        self.phone = QLineEdit()
        form_layout.addRow("Telepon:", self.phone)
        
        self.email = QLineEdit()
        form_layout.addRow("Email:", self.email)
        
        self.emergency_contact = QLineEdit()
        form_layout.addRow("Kontak Darurat:", self.emergency_contact)
        
        self.emergency_phone = QLineEdit()
        form_layout.addRow("Telepon Darurat:", self.emergency_phone)
        
        self.status = QComboBox()
        self.status.addItems(["Active", "Inactive", "On Leave"])
        form_layout.addRow("Status:", self.status)
        
        layout.addLayout(form_layout)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_employee)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_positions(self):
        try:
            query = "SELECT position_name FROM positions ORDER BY position_name"
            results = self.db.execute_query(query)
            for row in results:
                self.position_combo.addItem(row['position_name'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat jabatan: {str(e)}")

    def load_employee_data(self):
        try:
            query = """
                SELECT *
                FROM employees
                WHERE employee_number = %s
            """
            result = self.db.execute_query(query, (self.employee_number,), fetch_one=True)
            if result:
                self.employee_number.setText(result['employee_number'])
                self.first_name.setText(result['first_name'])
                self.last_name.setText(result['last_name'])
                self.position_combo.setCurrentText(result['position_name'])
                self.hire_date.setDate(result['hire_date'])
                self.birth_date.setDate(result['birth_date'])
                self.gender.setCurrentText(result['gender'])
                self.address.setText(result['address'])
                self.phone.setText(result['phone'])
                self.email.setText(result['email'])
                self.emergency_contact.setText(result['emergency_contact'])
                self.emergency_phone.setText(result['emergency_phone'])
                self.status.setCurrentText(result['status'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat data karyawan: {str(e)}")

    def save_employee(self):
        try:
            # Get position ID
            query = "SELECT position_id FROM positions WHERE position_name = %s"
            result = self.db.execute_query(query, (self.position_combo.currentText(),), fetch_one=True)
            position_id = result['position_id']
            
            if self.employee_number.text():
                # Update existing employee
                query = """
                    UPDATE employees
                    SET first_name = %s, last_name = %s, position_id = %s,
                        hire_date = %s, birth_date = %s, gender = %s,
                        address = %s, phone = %s, email = %s,
                        emergency_contact = %s, emergency_phone = %s,
                        status = %s
                    WHERE employee_number = %s
                """
            else:
                # Generate employee number
                query = "SELECT MAX(CAST(SUBSTRING(employee_number, 3) AS UNSIGNED)) as max_num FROM employees"
                result = self.db.execute_query(query, fetch_one=True)
                next_num = (result['max_num'] or 0) + 1
                employee_number = f"EM{next_num:04d}"
                
                # Insert new employee
                query = """
                    INSERT INTO employees (employee_number, first_name, last_name,
                                         position_id, hire_date, birth_date,
                                         gender, address, phone, email,
                                         emergency_contact, emergency_phone,
                                         status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
            
            self.db.execute_query(
                query,
                (
                    self.first_name.text(),
                    self.last_name.text(),
                    position_id,
                    self.hire_date.date().toPyDate(),
                    self.birth_date.date().toPyDate(),
                    self.gender.currentText(),
                    self.address.toPlainText(),
                    self.phone.text(),
                    self.email.text(),
                    self.emergency_contact.text(),
                    self.emergency_phone.text(),
                    self.status.currentText(),
                    self.employee_number.text() if self.employee_number.text() else employee_number
                )
            )
            
            QMessageBox.information(self, "Sukses", "Data karyawan berhasil disimpan!")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan data karyawan: {str(e)}")

class LeaveRequestDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.init_ui()
        self.load_employees()
        self.load_leave_types()

    def init_ui(self):
        self.setWindowTitle("Pengajuan Cuti")
        self.setModal(True)
        self.setMinimumSize(400, 300)
        layout = QVBoxLayout(self)

        # Form
        form_layout = QFormLayout()
        
        self.employee_combo = QComboBox()
        form_layout.addRow("Karyawan:", self.employee_combo)
        
        self.leave_type_combo = QComboBox()
        form_layout.addRow("Jenis Cuti:", self.leave_type_combo)
        
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate())
        form_layout.addRow("Tanggal Mulai:", self.start_date)
        
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate())
        form_layout.addRow("Tanggal Selesai:", self.end_date)
        
        self.reason = QTextEdit()
        self.reason.setMaximumHeight(100)
        form_layout.addRow("Alasan:", self.reason)
        
        layout.addLayout(form_layout)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_leave_request)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_employees(self):
        try:
            query = """
                SELECT e.employee_number, e.first_name, e.last_name
                FROM employees e
                WHERE e.status = 'Active'
                ORDER BY e.first_name
            """
            results = self.db.execute_query(query)
            for row in results:
                self.employee_combo.addItem(f"{row['first_name']} {row['last_name']}", row['employee_number'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat karyawan: {str(e)}")

    def load_leave_types(self):
        try:
            query = "SELECT type_name FROM leave_types ORDER BY type_name"
            results = self.db.execute_query(query)
            for row in results:
                self.leave_type_combo.addItem(row['type_name'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat jenis cuti: {str(e)}")

    def save_leave_request(self):
        try:
            # Get employee ID
            employee_number = self.employee_combo.currentData()
            query = "SELECT employee_id FROM employees WHERE employee_number = %s"
            result = self.db.execute_query(query, (employee_number,), fetch_one=True)
            employee_id = result['employee_id']
            
            # Get leave type ID
            query = "SELECT type_id FROM leave_types WHERE type_name = %s"
            result = self.db.execute_query(query, (self.leave_type_combo.currentText(),), fetch_one=True)
            leave_type_id = result['type_id']
            
            # Insert leave request
            query = """
                INSERT INTO leave_requests (employee_id, leave_type_id,
                                          start_date, end_date, reason)
                VALUES (%s, %s, %s, %s, %s)
            """
            self.db.execute_query(
                query,
                (
                    employee_id,
                    leave_type_id,
                    self.start_date.date().toPyDate(),
                    self.end_date.date().toPyDate(),
                    self.reason.toPlainText()
                )
            )
            
            QMessageBox.information(self, "Sukses", "Pengajuan cuti berhasil disimpan!")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan pengajuan cuti: {str(e)}") 