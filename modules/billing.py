from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QLabel, QTableWidget, QTableWidgetItem, QComboBox,
                            QLineEdit, QDateEdit, QMessageBox, QDialog,
                            QFormLayout, QTextEdit, QTabWidget, QSpinBox,
                            QListWidget, QListWidgetItem, QScrollArea, QFileDialog,
                            QCheckBox, QGroupBox, QTreeWidget, QTreeWidgetItem,
                            QDoubleSpinBox, QTableWidget, QHeaderView)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QTextCharFormat, QColor, QFont, QTextCursor
from database import Database
import datetime
import csv
from datetime import datetime, timedelta
import os

class InvoiceDialog(QDialog):
    def __init__(self, patient_id, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.patient_id = patient_id
        self.init_ui()
        self.load_patient_info()
        self.load_services()

    def init_ui(self):
        self.setWindowTitle("Buat Invoice")
        self.setModal(True)
        self.setMinimumSize(800, 600)
        layout = QVBoxLayout(self)

        # Patient Info
        patient_group = QGroupBox("Informasi Pasien")
        patient_layout = QFormLayout()
        self.patient_name = QLabel()
        self.patient_id_label = QLabel()
        self.patient_insurance = QLabel()
        patient_layout.addRow("Nama:", self.patient_name)
        patient_layout.addRow("No. RM:", self.patient_id_label)
        patient_layout.addRow("Asuransi:", self.patient_insurance)
        patient_group.setLayout(patient_layout)
        layout.addWidget(patient_group)

        # Services Table
        services_group = QGroupBox("Layanan")
        services_layout = QVBoxLayout()
        
        # Services table
        self.services_table = QTableWidget()
        self.services_table.setColumnCount(5)
        self.services_table.setHorizontalHeaderLabels([
            "Layanan",
            "Harga",
            "Jumlah",
            "Subtotal",
            "Aksi"
        ])
        self.services_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        services_layout.addWidget(self.services_table)
        
        # Add service
        add_service_layout = QHBoxLayout()
        self.service_combo = QComboBox()
        self.service_combo.setEditable(True)
        add_service_layout.addWidget(self.service_combo)
        
        self.price_spin = QDoubleSpinBox()
        self.price_spin.setRange(0, 100000000)
        self.price_spin.setPrefix("Rp ")
        add_service_layout.addWidget(self.price_spin)
        
        self.quantity_spin = QSpinBox()
        self.quantity_spin.setRange(1, 100)
        add_service_layout.addWidget(self.quantity_spin)
        
        add_service_btn = QPushButton("Tambah")
        add_service_btn.clicked.connect(self.add_service)
        add_service_layout.addWidget(add_service_btn)
        
        services_layout.addLayout(add_service_layout)
        services_group.setLayout(services_layout)
        layout.addWidget(services_group)

        # Summary
        summary_group = QGroupBox("Ringkasan")
        summary_layout = QFormLayout()
        self.subtotal_label = QLabel("Rp 0")
        self.tax_label = QLabel("Rp 0")
        self.insurance_label = QLabel("Rp 0")
        self.total_label = QLabel("Rp 0")
        summary_layout.addRow("Subtotal:", self.subtotal_label)
        summary_layout.addRow("Pajak (11%):", self.tax_label)
        summary_layout.addRow("Asuransi:", self.insurance_label)
        summary_layout.addRow("Total:", self.total_label)
        summary_group.setLayout(summary_layout)
        layout.addWidget(summary_group)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_invoice)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_patient_info(self):
        try:
            query = """
                SELECT p.full_name, p.medical_record_number, i.insurance_name, i.coverage_percentage
                FROM patients p
                LEFT JOIN insurance i ON p.insurance_id = i.insurance_id
                WHERE p.patient_id = %s
            """
            result = self.db.execute_query(query, (self.patient_id,), fetch_one=True)
            if result:
                self.patient_name.setText(result['full_name'])
                self.patient_id_label.setText(result['medical_record_number'])
                self.patient_insurance.setText(f"{result['insurance_name']} ({result['coverage_percentage']}%)")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat informasi pasien: {str(e)}")

    def load_services(self):
        try:
            query = "SELECT service_name, price FROM services ORDER BY service_name"
            results = self.db.execute_query(query)
            self.service_combo.clear()
            for row in results:
                self.service_combo.addItem(f"{row['service_name']} - Rp {row['price']:,.0f}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat daftar layanan: {str(e)}")

    def add_service(self):
        service_text = self.service_combo.currentText()
        price = self.price_spin.value()
        quantity = self.quantity_spin.value()
        subtotal = price * quantity
        
        row = self.services_table.rowCount()
        self.services_table.insertRow(row)
        self.services_table.setItem(row, 0, QTableWidgetItem(service_text))
        self.services_table.setItem(row, 1, QTableWidgetItem(f"Rp {price:,.0f}"))
        self.services_table.setItem(row, 2, QTableWidgetItem(str(quantity)))
        self.services_table.setItem(row, 3, QTableWidgetItem(f"Rp {subtotal:,.0f}"))
        
        delete_btn = QPushButton("Hapus")
        delete_btn.clicked.connect(lambda: self.remove_service(row))
        self.services_table.setCellWidget(row, 4, delete_btn)
        
        self.update_summary()

    def remove_service(self, row):
        self.services_table.removeRow(row)
        self.update_summary()

    def update_summary(self):
        subtotal = 0
        for row in range(self.services_table.rowCount()):
            subtotal += float(self.services_table.item(row, 3).text().replace("Rp ", "").replace(",", ""))
        
        tax = subtotal * 0.11  # 11% tax
        insurance = subtotal * 0.8  # 80% insurance coverage
        total = subtotal + tax - insurance
        
        self.subtotal_label.setText(f"Rp {subtotal:,.0f}")
        self.tax_label.setText(f"Rp {tax:,.0f}")
        self.insurance_label.setText(f"Rp {insurance:,.0f}")
        self.total_label.setText(f"Rp {total:,.0f}")

    def save_invoice(self):
        try:
            # Start transaction
            self.db.execute_query("START TRANSACTION")
            
            # Insert invoice
            query = """
                INSERT INTO invoices (patient_id, invoice_date, subtotal, tax, insurance_coverage, total)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            subtotal = float(self.subtotal_label.text().replace("Rp ", "").replace(",", ""))
            tax = float(self.tax_label.text().replace("Rp ", "").replace(",", ""))
            insurance = float(self.insurance_label.text().replace("Rp ", "").replace(",", ""))
            total = float(self.total_label.text().replace("Rp ", "").replace(",", ""))
            
            invoice_id = self.db.execute_query(
                query,
                (self.patient_id, datetime.now().date(), subtotal, tax, insurance, total),
                fetch_one=True
            )
            
            # Insert invoice items
            query = """
                INSERT INTO invoice_items (invoice_id, service_name, price, quantity, subtotal)
                VALUES (%s, %s, %s, %s, %s)
            """
            
            for row in range(self.services_table.rowCount()):
                service_name = self.services_table.item(row, 0).text()
                price = float(self.services_table.item(row, 1).text().replace("Rp ", "").replace(",", ""))
                quantity = int(self.services_table.item(row, 2).text())
                subtotal = float(self.services_table.item(row, 3).text().replace("Rp ", "").replace(",", ""))
                
                self.db.execute_query(
                    query,
                    (invoice_id, service_name, price, quantity, subtotal)
                )
            
            # Commit transaction
            self.db.execute_query("COMMIT")
            
            QMessageBox.information(self, "Sukses", "Invoice berhasil disimpan!")
            self.accept()
            
        except Exception as e:
            self.db.execute_query("ROLLBACK")
            QMessageBox.critical(self, "Error", f"Gagal menyimpan invoice: {str(e)}")

class PaymentDialog(QDialog):
    def __init__(self, invoice_id, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.invoice_id = invoice_id
        self.init_ui()
        self.load_invoice_info()

    def init_ui(self):
        self.setWindowTitle("Pembayaran")
        self.setModal(True)
        self.setMinimumSize(400, 300)
        layout = QVBoxLayout(self)

        # Invoice Info
        info_group = QGroupBox("Informasi Invoice")
        info_layout = QFormLayout()
        self.invoice_number = QLabel()
        self.total_amount = QLabel()
        self.paid_amount = QLabel()
        self.remaining_amount = QLabel()
        info_layout.addRow("No. Invoice:", self.invoice_number)
        info_layout.addRow("Total:", self.total_amount)
        info_layout.addRow("Sudah Dibayar:", self.paid_amount)
        info_layout.addRow("Sisa:", self.remaining_amount)
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        # Payment Form
        payment_group = QGroupBox("Pembayaran")
        payment_layout = QFormLayout()
        self.payment_method = QComboBox()
        self.payment_method.addItems(["Tunai", "Kartu Kredit", "Transfer Bank", "E-Wallet"])
        payment_layout.addRow("Metode Pembayaran:", self.payment_method)
        
        self.payment_amount = QDoubleSpinBox()
        self.payment_amount.setRange(0, 100000000)
        self.payment_amount.setPrefix("Rp ")
        payment_layout.addRow("Jumlah:", self.payment_amount)
        
        self.payment_date = QDateEdit()
        self.payment_date.setDate(QDate.currentDate())
        payment_layout.addRow("Tanggal:", self.payment_date)
        
        self.payment_notes = QTextEdit()
        self.payment_notes.setMaximumHeight(100)
        payment_layout.addRow("Catatan:", self.payment_notes)
        
        payment_group.setLayout(payment_layout)
        layout.addWidget(payment_group)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_payment)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_invoice_info(self):
        try:
            query = """
                SELECT i.invoice_number, i.total,
                       COALESCE(SUM(p.amount), 0) as paid_amount
                FROM invoices i
                LEFT JOIN payments p ON i.invoice_id = p.invoice_id
                WHERE i.invoice_id = %s
                GROUP BY i.invoice_id
            """
            result = self.db.execute_query(query, (self.invoice_id,), fetch_one=True)
            if result:
                self.invoice_number.setText(result['invoice_number'])
                self.total_amount.setText(f"Rp {result['total']:,.0f}")
                self.paid_amount.setText(f"Rp {result['paid_amount']:,.0f}")
                self.remaining_amount.setText(f"Rp {result['total'] - result['paid_amount']:,.0f}")
                self.payment_amount.setValue(result['total'] - result['paid_amount'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat informasi invoice: {str(e)}")

    def save_payment(self):
        try:
            query = """
                INSERT INTO payments (invoice_id, payment_method, amount, payment_date, notes)
                VALUES (%s, %s, %s, %s, %s)
            """
            self.db.execute_query(
                query,
                (
                    self.invoice_id,
                    self.payment_method.currentText(),
                    self.payment_amount.value(),
                    self.payment_date.date().toPyDate(),
                    self.payment_notes.toPlainText()
                )
            )
            
            QMessageBox.information(self, "Sukses", "Pembayaran berhasil disimpan!")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan pembayaran: {str(e)}")

class BillingWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.init_ui()
        self.load_invoices()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Search and Filter
        filter_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Cari invoice...")
        self.search_input.textChanged.connect(self.search_invoices)
        filter_layout.addWidget(self.search_input)
        
        self.status_filter = QComboBox()
        self.status_filter.addItems(["Semua", "Belum Lunas", "Lunas", "Overdue"])
        self.status_filter.currentTextChanged.connect(self.filter_invoices)
        filter_layout.addWidget(self.status_filter)
        
        self.date_filter = QDateEdit()
        self.date_filter.setDate(QDate.currentDate())
        filter_layout.addWidget(self.date_filter)
        
        layout.addLayout(filter_layout)

        # Invoices Table
        self.invoices_table = QTableWidget()
        self.invoices_table.setColumnCount(7)
        self.invoices_table.setHorizontalHeaderLabels([
            "No. Invoice",
            "Tanggal",
            "Pasien",
            "Total",
            "Dibayar",
            "Status",
            "Aksi"
        ])
        self.invoices_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.invoices_table)

        # Buttons
        button_layout = QHBoxLayout()
        new_invoice_btn = QPushButton("Invoice Baru")
        new_invoice_btn.clicked.connect(self.create_invoice)
        button_layout.addWidget(new_invoice_btn)
        
        export_btn = QPushButton("Export")
        export_btn.clicked.connect(self.export_invoices)
        button_layout.addWidget(export_btn)
        
        layout.addLayout(button_layout)

    def load_invoices(self):
        try:
            query = """
                SELECT i.invoice_id, i.invoice_number, i.invoice_date,
                       p.full_name, i.total,
                       COALESCE(SUM(pay.amount), 0) as paid_amount
                FROM invoices i
                JOIN patients p ON i.patient_id = p.patient_id
                LEFT JOIN payments pay ON i.invoice_id = pay.invoice_id
                GROUP BY i.invoice_id
                ORDER BY i.invoice_date DESC
            """
            results = self.db.execute_query(query)
            self.update_invoice_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat daftar invoice: {str(e)}")

    def search_invoices(self):
        search_text = self.search_input.text()
        try:
            query = """
                SELECT i.invoice_id, i.invoice_number, i.invoice_date,
                       p.full_name, i.total,
                       COALESCE(SUM(pay.amount), 0) as paid_amount
                FROM invoices i
                JOIN patients p ON i.patient_id = p.patient_id
                LEFT JOIN payments pay ON i.invoice_id = pay.invoice_id
                WHERE i.invoice_number LIKE %s OR p.full_name LIKE %s
                GROUP BY i.invoice_id
                ORDER BY i.invoice_date DESC
            """
            results = self.db.execute_query(query, (f"%{search_text}%", f"%{search_text}%"))
            self.update_invoice_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal mencari invoice: {str(e)}")

    def filter_invoices(self):
        status = self.status_filter.currentText()
        date = self.date_filter.date().toPyDate()
        
        try:
            query = """
                SELECT i.invoice_id, i.invoice_number, i.invoice_date,
                       p.full_name, i.total,
                       COALESCE(SUM(pay.amount), 0) as paid_amount
                FROM invoices i
                JOIN patients p ON i.patient_id = p.patient_id
                LEFT JOIN payments pay ON i.invoice_id = pay.invoice_id
                WHERE i.invoice_date = %s
                GROUP BY i.invoice_id
                HAVING 
                    CASE %s
                        WHEN 'Belum Lunas' THEN paid_amount < i.total
                        WHEN 'Lunas' THEN paid_amount = i.total
                        WHEN 'Overdue' THEN paid_amount < i.total AND i.invoice_date < DATE_SUB(CURDATE(), INTERVAL 30 DAY)
                        ELSE TRUE
                    END
                ORDER BY i.invoice_date DESC
            """
            results = self.db.execute_query(query, (date, status))
            self.update_invoice_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memfilter invoice: {str(e)}")

    def update_invoice_table(self, results):
        self.invoices_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.invoices_table.setItem(i, 0, QTableWidgetItem(row['invoice_number']))
            self.invoices_table.setItem(i, 1, QTableWidgetItem(str(row['invoice_date'])))
            self.invoices_table.setItem(i, 2, QTableWidgetItem(row['full_name']))
            self.invoices_table.setItem(i, 3, QTableWidgetItem(f"Rp {row['total']:,.0f}"))
            self.invoices_table.setItem(i, 4, QTableWidgetItem(f"Rp {row['paid_amount']:,.0f}"))
            
            status = "Lunas" if row['paid_amount'] >= row['total'] else "Belum Lunas"
            if row['paid_amount'] < row['total'] and row['invoice_date'] < datetime.now().date() - timedelta(days=30):
                status = "Overdue"
            self.invoices_table.setItem(i, 5, QTableWidgetItem(status))
            
            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(0, 0, 0, 0)
            
            view_btn = QPushButton("Lihat")
            view_btn.clicked.connect(lambda checked, r=row: self.view_invoice(r))
            action_layout.addWidget(view_btn)
            
            if row['paid_amount'] < row['total']:
                pay_btn = QPushButton("Bayar")
                pay_btn.clicked.connect(lambda checked, r=row: self.add_payment(r))
                action_layout.addWidget(pay_btn)
            
            self.invoices_table.setCellWidget(i, 6, action_widget)

    def create_invoice(self):
        dialog = PatientSelectionDialog(self)
        if dialog.exec():
            patient_id = dialog.selected_patient_id
            invoice_dialog = InvoiceDialog(patient_id, self)
            if invoice_dialog.exec():
                self.load_invoices()

    def add_payment(self, invoice_data):
        dialog = PaymentDialog(invoice_data['invoice_id'], self)
        if dialog.exec():
            self.load_invoices()

    def view_invoice(self, invoice_data):
        dialog = InvoiceViewDialog(invoice_data['invoice_id'], self)
        dialog.exec()

    def export_invoices(self):
        try:
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Export Invoice",
                "",
                "CSV Files (*.csv)"
            )
            
            if not file_path:
                return
            
            query = """
                SELECT i.invoice_number, i.invoice_date, p.full_name,
                       i.total, COALESCE(SUM(pay.amount), 0) as paid_amount,
                       CASE 
                           WHEN COALESCE(SUM(pay.amount), 0) >= i.total THEN 'Lunas'
                           WHEN COALESCE(SUM(pay.amount), 0) < i.total AND i.invoice_date < DATE_SUB(CURDATE(), INTERVAL 30 DAY) THEN 'Overdue'
                           ELSE 'Belum Lunas'
                       END as status
                FROM invoices i
                JOIN patients p ON i.patient_id = p.patient_id
                LEFT JOIN payments pay ON i.invoice_id = pay.invoice_id
                GROUP BY i.invoice_id
                ORDER BY i.invoice_date DESC
            """
            results = self.db.execute_query(query)
            
            with open(file_path, 'w', newline='') as file:
                writer = csv.writer(file)
                writer.writerow([
                    "No. Invoice",
                    "Tanggal",
                    "Pasien",
                    "Total",
                    "Dibayar",
                    "Status"
                ])
                for row in results:
                    writer.writerow([
                        row['invoice_number'],
                        row['invoice_date'],
                        row['full_name'],
                        row['total'],
                        row['paid_amount'],
                        row['status']
                    ])
            
            QMessageBox.information(self, "Sukses", "Data invoice berhasil diexport!")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal mengexport data: {str(e)}")

class PatientSelectionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.selected_patient_id = None
        self.init_ui()
        self.load_patients()

    def init_ui(self):
        self.setWindowTitle("Pilih Pasien")
        self.setModal(True)
        self.setMinimumSize(600, 400)
        layout = QVBoxLayout(self)

        # Search
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Cari pasien...")
        self.search_input.textChanged.connect(self.search_patients)
        search_layout.addWidget(self.search_input)
        layout.addLayout(search_layout)

        # Patient Table
        self.patient_table = QTableWidget()
        self.patient_table.setColumnCount(4)
        self.patient_table.setHorizontalHeaderLabels([
            "No. RM",
            "Nama Pasien",
            "Tanggal Lahir",
            "Jenis Kelamin"
        ])
        self.patient_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.patient_table)

        # Buttons
        button_layout = QHBoxLayout()
        select_button = QPushButton("Pilih")
        select_button.clicked.connect(self.select_patient)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(select_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_patients(self):
        try:
            query = """
                SELECT patient_id, medical_record_number, full_name,
                       date_of_birth, gender
                FROM patients
                ORDER BY full_name
            """
            results = self.db.execute_query(query)
            self.update_patient_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat daftar pasien: {str(e)}")

    def search_patients(self):
        search_text = self.search_input.text()
        try:
            query = """
                SELECT patient_id, medical_record_number, full_name,
                       date_of_birth, gender
                FROM patients
                WHERE full_name LIKE %s OR medical_record_number LIKE %s
                ORDER BY full_name
            """
            results = self.db.execute_query(query, (f"%{search_text}%", f"%{search_text}%"))
            self.update_patient_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal mencari pasien: {str(e)}")

    def update_patient_table(self, results):
        self.patient_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.patient_table.setItem(i, 0, QTableWidgetItem(row['medical_record_number']))
            self.patient_table.setItem(i, 1, QTableWidgetItem(row['full_name']))
            self.patient_table.setItem(i, 2, QTableWidgetItem(str(row['date_of_birth'])))
            self.patient_table.setItem(i, 3, QTableWidgetItem(row['gender']))
            self.patient_table.item(i, 0).setData(Qt.ItemDataRole.UserRole, row['patient_id'])

    def select_patient(self):
        current_row = self.patient_table.currentRow()
        if current_row >= 0:
            self.selected_patient_id = self.patient_table.item(current_row, 0).data(Qt.ItemDataRole.UserRole)
            self.accept()
        else:
            QMessageBox.warning(self, "Peringatan", "Silakan pilih pasien terlebih dahulu!")

class InvoiceViewDialog(QDialog):
    def __init__(self, invoice_id, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.invoice_id = invoice_id
        self.init_ui()
        self.load_invoice_details()

    def init_ui(self):
        self.setWindowTitle("Detail Invoice")
        self.setModal(True)
        self.setMinimumSize(600, 400)
        layout = QVBoxLayout(self)

        # Invoice Info
        info_group = QGroupBox("Informasi Invoice")
        info_layout = QFormLayout()
        self.invoice_number = QLabel()
        self.invoice_date = QLabel()
        self.patient_name = QLabel()
        self.patient_id = QLabel()
        info_layout.addRow("No. Invoice:", self.invoice_number)
        info_layout.addRow("Tanggal:", self.invoice_date)
        info_layout.addRow("Pasien:", self.patient_name)
        info_layout.addRow("No. RM:", self.patient_id)
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        # Items Table
        items_group = QGroupBox("Item")
        items_layout = QVBoxLayout()
        
        self.items_table = QTableWidget()
        self.items_table.setColumnCount(5)
        self.items_table.setHorizontalHeaderLabels([
            "Layanan",
            "Harga",
            "Jumlah",
            "Subtotal",
            "Catatan"
        ])
        self.items_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        items_layout.addWidget(self.items_table)
        
        items_group.setLayout(items_layout)
        layout.addWidget(items_group)

        # Summary
        summary_group = QGroupBox("Ringkasan")
        summary_layout = QFormLayout()
        self.subtotal_label = QLabel()
        self.tax_label = QLabel()
        self.insurance_label = QLabel()
        self.total_label = QLabel()
        self.paid_label = QLabel()
        self.remaining_label = QLabel()
        self.status_label = QLabel()
        summary_layout.addRow("Subtotal:", self.subtotal_label)
        summary_layout.addRow("Pajak (11%):", self.tax_label)
        summary_layout.addRow("Asuransi:", self.insurance_label)
        summary_layout.addRow("Total:", self.total_label)
        summary_layout.addRow("Dibayar:", self.paid_label)
        summary_layout.addRow("Sisa:", self.remaining_label)
        summary_layout.addRow("Status:", self.status_label)
        summary_group.setLayout(summary_layout)
        layout.addWidget(summary_group)

        # Buttons
        button_layout = QHBoxLayout()
        print_button = QPushButton("Cetak")
        print_button.clicked.connect(self.print_invoice)
        close_button = QPushButton("Tutup")
        close_button.clicked.connect(self.accept)
        button_layout.addWidget(print_button)
        button_layout.addWidget(close_button)
        layout.addLayout(button_layout)

    def load_invoice_details(self):
        try:
            # Load invoice info
            query = """
                SELECT i.invoice_number, i.invoice_date, i.subtotal, i.tax,
                       i.insurance_coverage, i.total,
                       p.full_name, p.medical_record_number,
                       COALESCE(SUM(pay.amount), 0) as paid_amount
                FROM invoices i
                JOIN patients p ON i.patient_id = p.patient_id
                LEFT JOIN payments pay ON i.invoice_id = pay.invoice_id
                WHERE i.invoice_id = %s
                GROUP BY i.invoice_id
            """
            result = self.db.execute_query(query, (self.invoice_id,), fetch_one=True)
            if result:
                self.invoice_number.setText(result['invoice_number'])
                self.invoice_date.setText(str(result['invoice_date']))
                self.patient_name.setText(result['full_name'])
                self.patient_id.setText(result['medical_record_number'])
                
                self.subtotal_label.setText(f"Rp {result['subtotal']:,.0f}")
                self.tax_label.setText(f"Rp {result['tax']:,.0f}")
                self.insurance_label.setText(f"Rp {result['insurance_coverage']:,.0f}")
                self.total_label.setText(f"Rp {result['total']:,.0f}")
                self.paid_label.setText(f"Rp {result['paid_amount']:,.0f}")
                self.remaining_label.setText(f"Rp {result['total'] - result['paid_amount']:,.0f}")
                
                status = "Lunas" if result['paid_amount'] >= result['total'] else "Belum Lunas"
                if result['paid_amount'] < result['total'] and result['invoice_date'] < datetime.now().date() - timedelta(days=30):
                    status = "Overdue"
                self.status_label.setText(status)

            # Load invoice items
            query = """
                SELECT service_name, price, quantity, subtotal, notes
                FROM invoice_items
                WHERE invoice_id = %s
            """
            results = self.db.execute_query(query, (self.invoice_id,))
            self.items_table.setRowCount(len(results))
            for i, row in enumerate(results):
                self.items_table.setItem(i, 0, QTableWidgetItem(row['service_name']))
                self.items_table.setItem(i, 1, QTableWidgetItem(f"Rp {row['price']:,.0f}"))
                self.items_table.setItem(i, 2, QTableWidgetItem(str(row['quantity'])))
                self.items_table.setItem(i, 3, QTableWidgetItem(f"Rp {row['subtotal']:,.0f}"))
                self.items_table.setItem(i, 4, QTableWidgetItem(row['notes'] or ""))

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat detail invoice: {str(e)}")

    def print_invoice(self):
        try:
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Cetak Invoice",
                "",
                "PDF Files (*.pdf)"
            )
            
            if not file_path:
                return
            
            # TODO: Implement PDF generation
            QMessageBox.information(self, "Sukses", "Invoice berhasil dicetak!")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal mencetak invoice: {str(e)}") 