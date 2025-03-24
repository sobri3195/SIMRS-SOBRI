from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QLabel, QTableWidget, QTableWidgetItem, QComboBox,
                            QSpinBox, QMessageBox)
from PyQt6.QtCore import Qt, QTimer
from database import Database

class AntreanWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.init_ui()
        
        # Set up timer for auto-refresh
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_queue)
        self.timer.start(30000)  # Refresh every 30 seconds

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Queue type selection
        queue_type_layout = QHBoxLayout()
        queue_type_label = QLabel("Tipe Antrean:")
        self.queue_type_combo = QComboBox()
        self.queue_type_combo.addItems([
            "Antrean Pendaftaran",
            "Antrean Penunjang",
            "Antrean Kasir",
            "Antrean Apotek",
            "Antrean Dokter"
        ])
        self.queue_type_combo.currentTextChanged.connect(self.refresh_queue)
        queue_type_layout.addWidget(queue_type_label)
        queue_type_layout.addWidget(self.queue_type_combo)
        layout.addLayout(queue_type_layout)
        
        # Queue display
        self.queue_table = QTableWidget()
        self.queue_table.setColumnCount(5)
        self.queue_table.setHorizontalHeaderLabels([
            "Nomor Antrean",
            "Nama Pasien",
            "Status",
            "Waktu Masuk",
            "Aksi"
        ])
        layout.addWidget(self.queue_table)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.next_button = QPushButton("Panggil Berikutnya")
        self.next_button.clicked.connect(self.call_next)
        button_layout.addWidget(self.next_button)
        
        self.repeat_button = QPushButton("Ulangi Panggilan")
        self.repeat_button.clicked.connect(self.repeat_call)
        button_layout.addWidget(self.repeat_button)
        
        self.skip_button = QPushButton("Lewati")
        self.skip_button.clicked.connect(self.skip_queue)
        button_layout.addWidget(self.skip_button)
        
        layout.addLayout(button_layout)
        
        # Refresh queue initially
        self.refresh_queue()

    def refresh_queue(self):
        try:
            queue_type = self.queue_type_combo.currentText()
            query = """
                SELECT q.queue_number, p.full_name, q.status, q.created_at
                FROM queue q
                JOIN patients p ON q.patient_id = p.patient_id
                WHERE q.queue_type = %s AND q.status = 'Waiting'
                ORDER BY q.created_at ASC
            """
            results = self.db.execute_query(query, (queue_type,))
            
            self.queue_table.setRowCount(len(results))
            for i, row in enumerate(results):
                self.queue_table.setItem(i, 0, QTableWidgetItem(str(row['queue_number'])))
                self.queue_table.setItem(i, 1, QTableWidgetItem(row['full_name']))
                self.queue_table.setItem(i, 2, QTableWidgetItem(row['status']))
                self.queue_table.setItem(i, 3, QTableWidgetItem(str(row['created_at'])))
                
                action_button = QPushButton("Panggil")
                action_button.clicked.connect(lambda checked, r=row: self.call_patient(r))
                self.queue_table.setCellWidget(i, 4, action_button)
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to refresh queue: {str(e)}")

    def call_next(self):
        try:
            queue_type = self.queue_type_combo.currentText()
            query = """
                UPDATE queue 
                SET status = 'Called'
                WHERE queue_type = %s AND status = 'Waiting'
                ORDER BY created_at ASC
                LIMIT 1
            """
            self.db.execute_query(query, (queue_type,))
            self.refresh_queue()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to call next patient: {str(e)}")

    def repeat_call(self):
        try:
            queue_type = self.queue_type_combo.currentText()
            query = """
                UPDATE queue 
                SET status = 'Called'
                WHERE queue_type = %s AND status = 'Called'
                ORDER BY created_at DESC
                LIMIT 1
            """
            self.db.execute_query(query, (queue_type,))
            self.refresh_queue()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to repeat call: {str(e)}")

    def skip_queue(self):
        try:
            queue_type = self.queue_type_combo.currentText()
            query = """
                UPDATE queue 
                SET status = 'Skipped'
                WHERE queue_type = %s AND status = 'Waiting'
                ORDER BY created_at ASC
                LIMIT 1
            """
            self.db.execute_query(query, (queue_type,))
            self.refresh_queue()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to skip queue: {str(e)}")

    def call_patient(self, patient_data):
        try:
            query = """
                UPDATE queue 
                SET status = 'Called'
                WHERE queue_number = %s
            """
            self.db.execute_query(query, (patient_data['queue_number'],))
            self.refresh_queue()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to call patient: {str(e)}")

    def closeEvent(self, event):
        self.timer.stop()
        super().closeEvent(event) 