from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QLabel, QTableWidget, QTableWidgetItem, QComboBox,
                            QLineEdit, QDateEdit, QMessageBox, QDialog,
                            QFormLayout, QTextEdit, QSpinBox, QCheckBox)
from PyQt6.QtCore import Qt, QDate
from database import Database
from services.bpjs_service import BPJSService
from config import APP_CONFIG
import datetime

class BPJSVerificationDialog(QDialog):
    def __init__(self, bpjs_number, parent=None):
        super().__init__(parent)
        self.bpjs_service = BPJSService()
        self.bpjs_number = bpjs_number
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Verifikasi BPJS")
        self.setModal(True)
        layout = QVBoxLayout(self)

        # Status label
        self.status_label = QLabel("Memeriksa status BPJS...")
        layout.addWidget(self.status_label)

        # Verify button
        verify_btn = QPushButton("Verifikasi")
        verify_btn.clicked.connect(self.verify_bpjs)
        layout.addWidget(verify_btn)

        # Close button
        close_btn = QPushButton("Tutup")
        close_btn.clicked.connect(self.reject)
        layout.addWidget(close_btn)

        # Auto verify
        self.verify_bpjs()

    def verify_bpjs(self):
        try:
            result = self.bpjs_service.check_bpjs_status(self.bpjs_number)
            if 'error' in result:
                self.status_label.setText(f"Error: {result['error']}")
            else:
                self.status_label.setText(f"Status: {result.get('peserta', {}).get('statusPeserta', {}).get('keterangan', 'Tidak ditemukan')}")
        except Exception as e:
            self.status_label.setText(f"Error: {str(e)}")

class PatientRegistrationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.bpjs_service = BPJSService()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Pendaftaran Pasien Baru")
        self.setModal(True)
        layout = QFormLayout(self)

        # Patient Information
        self.name_input = QLineEdit()
        layout.addRow("Nama Lengkap:", self.name_input)

        self.birth_date = QDateEdit()
        self.birth_date.setCalendarPopup(True)
        self.birth_date.setDate(QDate.currentDate())
        layout.addRow("Tanggal Lahir:", self.birth_date)

        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["L", "P"])
        layout.addRow("Jenis Kelamin:", self.gender_combo)

        self.address_input = QTextEdit()
        self.address_input.setMaximumHeight(100)
        layout.addRow("Alamat:", self.address_input)

        self.phone_input = QLineEdit()
        layout.addRow("Nomor Telepon:", self.phone_input)

        self.email_input = QLineEdit()
        layout.addRow("Email:", self.email_input)

        self.blood_type_combo = QComboBox()
        self.blood_type_combo.addItems(["A", "B", "AB", "O"])
        layout.addRow("Golongan Darah:", self.blood_type_combo)

        # Insurance Information
        self.insurance_type_combo = QComboBox()
        self.insurance_type_combo.addItems(["BPJS", "Non-BPJS", "Umum"])
        self.insurance_type_combo.currentTextChanged.connect(self.on_insurance_type_changed)
        layout.addRow("Jenis Asuransi:", self.insurance_type_combo)

        self.insurance_number = QLineEdit()
        layout.addRow("Nomor Asuransi:", self.insurance_number)

        self.verify_bpjs_btn = QPushButton("Verifikasi BPJS")
        self.verify_bpjs_btn.clicked.connect(self.verify_bpjs)
        self.verify_bpjs_btn.setEnabled(False)
        layout.addRow("", self.verify_bpjs_btn)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_patient)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addRow("", button_layout)

    def on_insurance_type_changed(self, insurance_type):
        self.verify_bpjs_btn.setEnabled(insurance_type == "BPJS")

    def verify_bpjs(self):
        bpjs_number = self.insurance_number.text()
        if not bpjs_number:
            QMessageBox.warning(self, "Peringatan", "Masukkan nomor BPJS terlebih dahulu!")
            return
        
        dialog = BPJSVerificationDialog(bpjs_number, self)
        dialog.exec()

    def save_patient(self):
        try:
            # Generate medical record number
            current_year = datetime.datetime.now().year
            query = "SELECT MAX(CAST(SUBSTRING(medical_record_number, 5) AS UNSIGNED)) as max_num FROM patients"
            result = self.db.execute_query(query)
            next_number = (result[0]['max_num'] or 0) + 1
            medical_record_number = f"MR{current_year}{next_number:06d}"

            # Insert patient data
            query = """
                INSERT INTO patients (medical_record_number, full_name, birth_date, gender,
                                    address, phone, email, blood_type, insurance_type, insurance_number)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            params = (
                medical_record_number,
                self.name_input.text(),
                self.birth_date.date().toPyDate(),
                self.gender_combo.currentText(),
                self.address_input.toPlainText(),
                self.phone_input.text(),
                self.email_input.text(),
                self.blood_type_combo.currentText(),
                self.insurance_type_combo.currentText(),
                self.insurance_number.text()
            )
            self.db.execute_query(query, params)

            # If BPJS, create SEP
            if self.insurance_type_combo.currentText() == "BPJS" and APP_CONFIG['BPJS_ENABLED']:
                try:
                    sep_data = {
                        "request": {
                            "t_sep": {
                                "noKartu": self.insurance_number.text(),
                                "tglSep": datetime.datetime.now().strftime("%Y-%m-%d"),
                                "jnsPelayanan": "1",  # Rawat Jalan
                                "keterangan": "Pendaftaran Pasien Baru"
                            }
                        }
                    }
                    result = self.bpjs_service.create_sep(sep_data)
                    if 'error' in result:
                        QMessageBox.warning(self, "Peringatan", f"Gagal membuat SEP: {result['error']}")
                except Exception as e:
                    QMessageBox.warning(self, "Peringatan", f"Gagal membuat SEP: {str(e)}")

            QMessageBox.information(self, "Sukses", "Data pasien berhasil disimpan!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan data pasien: {str(e)}")

class PendaftaranWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Registration type selection
        type_layout = QHBoxLayout()
        type_label = QLabel("Tipe Pendaftaran:")
        self.registration_type_combo = QComboBox()
        self.registration_type_combo.addItems([
            "Rawat Jalan",
            "Rawat Inap",
            "Gawat Darurat",
            "Penunjang"
        ])
        self.registration_type_combo.currentTextChanged.connect(self.refresh_registrations)
        type_layout.addWidget(type_label)
        type_layout.addWidget(self.registration_type_combo)
        layout.addLayout(type_layout)

        # Registration table
        self.registration_table = QTableWidget()
        self.registration_table.setColumnCount(8)
        self.registration_table.setHorizontalHeaderLabels([
            "Nomor Registrasi",
            "Nama Pasien",
            "Tipe Pendaftaran",
            "Tanggal",
            "Dokter",
            "Status",
            "BPJS Status",
            "Aksi"
        ])
        layout.addWidget(self.registration_table)

        # Control buttons
        button_layout = QHBoxLayout()
        
        new_registration_btn = QPushButton("Pendaftaran Baru")
        new_registration_btn.clicked.connect(self.show_new_registration)
        button_layout.addWidget(new_registration_btn)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_registrations)
        button_layout.addWidget(refresh_btn)

        layout.addLayout(button_layout)

        # Initial refresh
        self.refresh_registrations()

    def show_new_registration(self):
        dialog = PatientRegistrationDialog(self)
        if dialog.exec():
            self.refresh_registrations()

    def refresh_registrations(self):
        try:
            registration_type = self.registration_type_combo.currentText()
            query = """
                SELECT r.registration_number, p.full_name, r.registration_type,
                       r.registration_date, d.full_name as doctor_name, r.status,
                       r.bpjs_status
                FROM registration r
                JOIN patients p ON r.patient_id = p.patient_id
                LEFT JOIN doctors d ON r.doctor_id = d.doctor_id
                WHERE r.registration_type = %s
                ORDER BY r.registration_date DESC
            """
            results = self.db.execute_query(query, (registration_type,))

            self.registration_table.setRowCount(len(results))
            for i, row in enumerate(results):
                self.registration_table.setItem(i, 0, QTableWidgetItem(row['registration_number']))
                self.registration_table.setItem(i, 1, QTableWidgetItem(row['full_name']))
                self.registration_table.setItem(i, 2, QTableWidgetItem(row['registration_type']))
                self.registration_table.setItem(i, 3, QTableWidgetItem(str(row['registration_date'])))
                self.registration_table.setItem(i, 4, QTableWidgetItem(row['doctor_name'] or ''))
                self.registration_table.setItem(i, 5, QTableWidgetItem(row['status']))
                self.registration_table.setItem(i, 6, QTableWidgetItem(row['bpjs_status'] or ''))

                action_button = QPushButton("Detail")
                action_button.clicked.connect(lambda checked, r=row: self.show_registration_detail(r))
                self.registration_table.setCellWidget(i, 7, action_button)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat data pendaftaran: {str(e)}")

    def show_registration_detail(self, registration_data):
        # This will be implemented to show registration details
        QMessageBox.information(self, "Detail Pendaftaran",
                              f"Nomor Registrasi: {registration_data['registration_number']}\n"
                              f"Nama Pasien: {registration_data['full_name']}\n"
                              f"Tipe Pendaftaran: {registration_data['registration_type']}\n"
                              f"Tanggal: {registration_data['registration_date']}\n"
                              f"Dokter: {registration_data['doctor_name'] or 'Belum ditugaskan'}\n"
                              f"Status: {registration_data['status']}\n"
                              f"Status BPJS: {registration_data['bpjs_status'] or 'Tidak ada'}") 