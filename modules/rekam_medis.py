from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QLabel, QTableWidget, QTableWidgetItem, QComboBox,
                            QLineEdit, QDateEdit, QMessageBox, QDialog,
                            QFormLayout, QTextEdit, QTabWidget, QSpinBox,
                            QListWidget, QListWidgetItem, QScrollArea, QFileDialog,
                            QCheckBox, QGroupBox, QTreeWidget, QTreeWidgetItem)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QTextCharFormat, QColor, QFont, QTextCursor
from database import Database
import datetime
import csv
from datetime import datetime, timedelta
import os

class MedicalHistoryDialog(QDialog):
    def __init__(self, patient_id, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.patient_id = patient_id
        self.init_ui()
        self.load_medical_history()

    def init_ui(self):
        self.setWindowTitle("Riwayat Medis")
        self.setModal(True)
        self.setMinimumSize(1000, 700)
        layout = QVBoxLayout(self)

        # Create tab widget
        tabs = QTabWidget()

        # Medical History Tab
        history_tab = QWidget()
        history_layout = QVBoxLayout(history_tab)

        # Medical conditions
        conditions_group = QGroupBox("Kondisi Medis")
        conditions_layout = QVBoxLayout()
        
        # Conditions list
        self.conditions_list = QListWidget()
        conditions_layout.addWidget(self.conditions_list)
        
        # Add condition
        add_condition_layout = QHBoxLayout()
        self.condition_input = QLineEdit()
        self.condition_input.setPlaceholderText("Kondisi baru...")
        add_condition_layout.addWidget(self.condition_input)
        
        self.condition_date = QDateEdit()
        self.condition_date.setDate(QDate.currentDate())
        add_condition_layout.addWidget(self.condition_date)
        
        add_condition_btn = QPushButton("Tambah")
        add_condition_btn.clicked.connect(self.add_condition)
        add_condition_layout.addWidget(add_condition_btn)
        
        conditions_layout.addLayout(add_condition_layout)
        conditions_group.setLayout(conditions_layout)
        history_layout.addWidget(conditions_group)

        # Medications
        medications_group = QGroupBox("Obat-obatan")
        medications_layout = QVBoxLayout()
        
        # Medications list
        self.medications_list = QListWidget()
        medications_layout.addWidget(self.medications_list)
        
        # Add medication
        add_medication_layout = QHBoxLayout()
        self.medication_input = QLineEdit()
        self.medication_input.setPlaceholderText("Obat baru...")
        add_medication_layout.addWidget(self.medication_input)
        
        self.medication_date = QDateEdit()
        self.medication_date.setDate(QDate.currentDate())
        add_medication_layout.addWidget(self.medication_date)
        
        add_medication_btn = QPushButton("Tambah")
        add_medication_btn.clicked.connect(self.add_medication)
        add_medication_layout.addWidget(add_medication_btn)
        
        medications_layout.addLayout(add_medication_layout)
        medications_group.setLayout(medications_layout)
        history_layout.addWidget(medications_group)

        # Allergies
        allergies_group = QGroupBox("Alergi")
        allergies_layout = QVBoxLayout()
        
        # Allergies list
        self.allergies_list = QListWidget()
        allergies_layout.addWidget(self.allergies_list)
        
        # Add allergy
        add_allergy_layout = QHBoxLayout()
        self.allergy_input = QLineEdit()
        self.allergy_input.setPlaceholderText("Alergi baru...")
        add_allergy_layout.addWidget(self.allergy_input)
        
        self.allergy_severity = QComboBox()
        self.allergy_severity.addItems(["Ringan", "Sedang", "Berat"])
        add_allergy_layout.addWidget(self.allergy_severity)
        
        add_allergy_btn = QPushButton("Tambah")
        add_allergy_btn.clicked.connect(self.add_allergy)
        add_allergy_layout.addWidget(add_allergy_btn)
        
        allergies_layout.addLayout(add_allergy_layout)
        allergies_group.setLayout(allergies_layout)
        history_layout.addWidget(allergies_group)

        tabs.addTab(history_tab, "Riwayat Medis")

        # Family History Tab
        family_tab = QWidget()
        family_layout = QVBoxLayout(family_tab)

        # Family history tree
        self.family_tree = QTreeWidget()
        self.family_tree.setHeaderLabels(["Hubungan", "Kondisi", "Usia Onset"])
        family_layout.addWidget(self.family_tree)

        # Add family member
        add_family_layout = QHBoxLayout()
        self.relation_combo = QComboBox()
        self.relation_combo.addItems([
            "Ayah", "Ibu", "Kakak", "Adik", "Kakek", "Nenek",
            "Paman", "Bibi", "Sepupu"
        ])
        add_family_layout.addWidget(self.relation_combo)
        
        self.condition_combo = QComboBox()
        self.condition_combo.setEditable(True)
        add_family_layout.addWidget(self.condition_combo)
        
        self.onset_age = QSpinBox()
        self.onset_age.setRange(0, 120)
        add_family_layout.addWidget(self.onset_age)
        
        add_family_btn = QPushButton("Tambah")
        add_family_btn.clicked.connect(self.add_family_member)
        add_family_layout.addWidget(add_family_btn)
        
        family_layout.addLayout(add_family_layout)
        tabs.addTab(family_tab, "Riwayat Keluarga")

        # Documents Tab
        documents_tab = QWidget()
        documents_layout = QVBoxLayout(documents_tab)

        # Documents list
        self.documents_list = QListWidget()
        documents_layout.addWidget(self.documents_list)

        # Add document
        add_document_layout = QHBoxLayout()
        self.document_type = QComboBox()
        self.document_type.addItems([
            "Hasil Lab", "Hasil Radiologi", "Surat Rujukan",
            "Resep", "Lainnya"
        ])
        add_document_layout.addWidget(self.document_type)
        
        self.document_date = QDateEdit()
        self.document_date.setDate(QDate.currentDate())
        add_document_layout.addWidget(self.document_date)
        
        add_document_btn = QPushButton("Upload")
        add_document_btn.clicked.connect(self.upload_document)
        add_document_layout.addWidget(add_document_btn)
        
        documents_layout.addLayout(add_document_layout)
        tabs.addTab(documents_tab, "Dokumen")

        layout.addWidget(tabs)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_changes)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_medical_history(self):
        try:
            # Load conditions
            query = """
                SELECT condition_name, diagnosis_date
                FROM medical_conditions
                WHERE patient_id = %s
                ORDER BY diagnosis_date DESC
            """
            results = self.db.execute_query(query, (self.patient_id,))
            for row in results:
                item = QListWidgetItem(f"{row['condition_name']} ({row['diagnosis_date'].strftime('%Y-%m-%d')})")
                self.conditions_list.addItem(item)

            # Load medications
            query = """
                SELECT medication_name, start_date
                FROM medications
                WHERE patient_id = %s
                ORDER BY start_date DESC
            """
            results = self.db.execute_query(query, (self.patient_id,))
            for row in results:
                item = QListWidgetItem(f"{row['medication_name']} ({row['start_date'].strftime('%Y-%m-%d')})")
                self.medications_list.addItem(item)

            # Load allergies
            query = """
                SELECT allergen, severity
                FROM allergies
                WHERE patient_id = %s
            """
            results = self.db.execute_query(query, (self.patient_id,))
            for row in results:
                item = QListWidgetItem(f"{row['allergen']} ({row['severity']})")
                self.allergies_list.addItem(item)

            # Load family history
            query = """
                SELECT relation, condition_name, onset_age
                FROM family_history
                WHERE patient_id = %s
            """
            results = self.db.execute_query(query, (self.patient_id,))
            for row in results:
                item = QTreeWidgetItem([
                    row['relation'],
                    row['condition_name'],
                    str(row['onset_age'])
                ])
                self.family_tree.addTopLevelItem(item)

            # Load documents
            query = """
                SELECT document_type, upload_date, file_path
                FROM medical_documents
                WHERE patient_id = %s
                ORDER BY upload_date DESC
            """
            results = self.db.execute_query(query, (self.patient_id,))
            for row in results:
                item = QListWidgetItem(f"{row['document_type']} ({row['upload_date'].strftime('%Y-%m-%d')})")
                item.setData(Qt.ItemDataRole.UserRole, row['file_path'])
                self.documents_list.addItem(item)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat riwayat medis: {str(e)}")

    def add_condition(self):
        condition = self.condition_input.text().strip()
        date = self.condition_date.date().toPyDate()
        
        if not condition:
            return
            
        try:
            query = """
                INSERT INTO medical_conditions (patient_id, condition_name, diagnosis_date)
                VALUES (%s, %s, %s)
            """
            self.db.execute_query(query, (self.patient_id, condition, date))
            
            item = QListWidgetItem(f"{condition} ({date.strftime('%Y-%m-%d')})")
            self.conditions_list.addItem(item)
            self.condition_input.clear()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menambahkan kondisi: {str(e)}")

    def add_medication(self):
        medication = self.medication_input.text().strip()
        date = self.medication_date.date().toPyDate()
        
        if not medication:
            return
            
        try:
            query = """
                INSERT INTO medications (patient_id, medication_name, start_date)
                VALUES (%s, %s, %s)
            """
            self.db.execute_query(query, (self.patient_id, medication, date))
            
            item = QListWidgetItem(f"{medication} ({date.strftime('%Y-%m-%d')})")
            self.medications_list.addItem(item)
            self.medication_input.clear()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menambahkan obat: {str(e)}")

    def add_allergy(self):
        allergen = self.allergy_input.text().strip()
        severity = self.allergy_severity.currentText()
        
        if not allergen:
            return
            
        try:
            query = """
                INSERT INTO allergies (patient_id, allergen, severity)
                VALUES (%s, %s, %s)
            """
            self.db.execute_query(query, (self.patient_id, allergen, severity))
            
            item = QListWidgetItem(f"{allergen} ({severity})")
            self.allergies_list.addItem(item)
            self.allergy_input.clear()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menambahkan alergi: {str(e)}")

    def add_family_member(self):
        relation = self.relation_combo.currentText()
        condition = self.condition_combo.currentText()
        onset_age = self.onset_age.value()
        
        if not condition:
            return
            
        try:
            query = """
                INSERT INTO family_history (patient_id, relation, condition_name, onset_age)
                VALUES (%s, %s, %s, %s)
            """
            self.db.execute_query(query, (self.patient_id, relation, condition, onset_age))
            
            item = QTreeWidgetItem([relation, condition, str(onset_age)])
            self.family_tree.addTopLevelItem(item)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menambahkan riwayat keluarga: {str(e)}")

    def upload_document(self):
        try:
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Upload Dokumen",
                "",
                "All Files (*.*)"
            )
            
            if not file_path:
                return
                
            # Copy file to documents directory
            filename = os.path.basename(file_path)
            new_path = os.path.join("documents", str(self.patient_id), filename)
            os.makedirs(os.path.dirname(new_path), exist_ok=True)
            
            with open(file_path, 'rb') as src, open(new_path, 'wb') as dst:
                dst.write(src.read())
            
            # Save document info to database
            query = """
                INSERT INTO medical_documents (patient_id, document_type, upload_date, file_path)
                VALUES (%s, %s, %s, %s)
            """
            self.db.execute_query(query, (
                self.patient_id,
                self.document_type.currentText(),
                self.document_date.date().toPyDate(),
                new_path
            ))
            
            item = QListWidgetItem(
                f"{self.document_type.currentText()} ({self.document_date.date().toString('yyyy-MM-dd')})"
            )
            item.setData(Qt.ItemDataRole.UserRole, new_path)
            self.documents_list.addItem(item)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal mengupload dokumen: {str(e)}")

    def save_changes(self):
        try:
            # Save all changes to database
            self.db.commit()
            QMessageBox.information(self, "Sukses", "Perubahan berhasil disimpan!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan perubahan: {str(e)}")

class MedicalRecordsWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.current_patient_id = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Patient search
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Cari pasien...")
        self.search_input.textChanged.connect(self.search_patients)
        search_layout.addWidget(self.search_input)
        layout.addLayout(search_layout)

        # Patient table
        self.patient_table = QTableWidget()
        self.patient_table.setColumnCount(5)
        self.patient_table.setHorizontalHeaderLabels([
            "No. RM",
            "Nama Pasien",
            "Tanggal Lahir",
            "Jenis Kelamin",
            "Aksi"
        ])
        layout.addWidget(self.patient_table)

        # Initial load
        self.load_patients()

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

    def update_patient_table(self, results):
        self.patient_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.patient_table.setItem(i, 0, QTableWidgetItem(row['medical_record_number']))
            self.patient_table.setItem(i, 1, QTableWidgetItem(row['full_name']))
            self.patient_table.setItem(i, 2, QTableWidgetItem(str(row['date_of_birth'])))
            self.patient_table.setItem(i, 3, QTableWidgetItem(row['gender']))
            
            action_button = QPushButton("Riwayat Medis")
            action_button.clicked.connect(lambda checked, r=row: self.show_medical_history(r))
            self.patient_table.setCellWidget(i, 4, action_button)

    def show_medical_history(self, patient_data):
        self.current_patient_id = patient_data['patient_id']
        dialog = MedicalHistoryDialog(self.current_patient_id, self)
        dialog.exec() 