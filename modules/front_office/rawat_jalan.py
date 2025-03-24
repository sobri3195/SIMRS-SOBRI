from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QLabel, QTableWidget, QTableWidgetItem, QComboBox,
                            QLineEdit, QDateEdit, QMessageBox, QDialog,
                            QFormLayout, QTextEdit, QTabWidget, QSpinBox,
                            QListWidget, QListWidgetItem, QScrollArea, QFileDialog,
                            QCheckBox, QGroupBox, QToolBar, QFontComboBox, QColorDialog,
                            QTreeWidget)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QTextCharFormat, QColor, QFont, QTextCursor, QPainter, QPen
from database import Database
import datetime
import csv
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import difflib
import re

class SOAPNoteDialog(QDialog):
    def __init__(self, visit_id, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.visit_id = visit_id
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Catatan SOAP")
        self.setModal(True)
        layout = QFormLayout(self)

        # SOAP fields
        self.subjective = QTextEdit()
        layout.addRow("Subjective:", self.subjective)

        self.objective = QTextEdit()
        layout.addRow("Objective:", self.objective)

        self.assessment = QTextEdit()
        layout.addRow("Assessment:", self.assessment)

        self.plan = QTextEdit()
        layout.addRow("Plan:", self.plan)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_soap)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addRow("", button_layout)

    def save_soap(self):
        try:
            query = """
                INSERT INTO soap_notes (visit_id, subjective, objective, assessment, plan, created_by)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            params = (
                self.visit_id,
                self.subjective.toPlainText(),
                self.objective.toPlainText(),
                self.assessment.toPlainText(),
                self.plan.toPlainText(),
                1  # TODO: Get actual user ID
            )
            self.db.execute_query(query, params)
            QMessageBox.information(self, "Sukses", "Catatan SOAP berhasil disimpan!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan catatan SOAP: {str(e)}")

class ProcedureDialog(QDialog):
    def __init__(self, visit_id, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.visit_id = visit_id
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Tindakan")
        self.setModal(True)
        layout = QVBoxLayout(self)

        # Procedure selection
        self.procedure_combo = QComboBox()
        self.load_procedures()
        layout.addWidget(QLabel("Pilih Tindakan:"))
        layout.addWidget(self.procedure_combo)

        # Quantity
        self.quantity_spin = QSpinBox()
        self.quantity_spin.setMinimum(1)
        self.quantity_spin.setValue(1)
        layout.addWidget(QLabel("Jumlah:"))
        layout.addWidget(self.quantity_spin)

        # Notes
        self.notes = QTextEdit()
        self.notes.setMaximumHeight(100)
        layout.addWidget(QLabel("Catatan:"))
        layout.addWidget(self.notes)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_procedure)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_procedures(self):
        try:
            query = "SELECT procedure_id, name FROM procedures ORDER BY name"
            results = self.db.execute_query(query)
            for row in results:
                self.procedure_combo.addItem(row['name'], row['procedure_id'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat daftar tindakan: {str(e)}")

    def save_procedure(self):
        try:
            query = """
                INSERT INTO visit_procedures (visit_id, procedure_id, quantity, notes)
                VALUES (%s, %s, %s, %s)
            """
            params = (
                self.visit_id,
                self.procedure_combo.currentData(),
                self.quantity_spin.value(),
                self.notes.toPlainText()
            )
            self.db.execute_query(query, params)
            QMessageBox.information(self, "Sukses", "Tindakan berhasil disimpan!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan tindakan: {str(e)}")

class CPPTNoteDialog(QDialog):
    def __init__(self, visit_id, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.visit_id = visit_id
        self.current_cppt_id = None
        self.current_version = None
        self.selected_version = None
        self.custom_tags = self.load_custom_tags()
        self.tag_categories = self.load_tag_categories()
        self.init_ui()
        self.load_cppt_history()

    def init_ui(self):
        self.setWindowTitle("CPPT - Catatan Perkembangan Pasien Terintegrasi")
        self.setModal(True)
        self.setMinimumSize(1000, 700)
        layout = QVBoxLayout(self)

        # Create split view
        split_layout = QHBoxLayout()

        # Left side - CPPT history and filters
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # Search box
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Cari dalam catatan...")
        self.search_input.textChanged.connect(self.filter_cppt_history)
        search_layout.addWidget(self.search_input)
        left_layout.addLayout(search_layout)
        
        # Filter group
        filter_group = QGroupBox("Filter")
        filter_layout = QVBoxLayout()
        
        # Date range
        date_layout = QHBoxLayout()
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate().addDays(-30))
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate())
        date_layout.addWidget(QLabel("Dari:"))
        date_layout.addWidget(self.start_date)
        date_layout.addWidget(QLabel("Sampai:"))
        date_layout.addWidget(self.end_date)
        filter_layout.addLayout(date_layout)
        
        # User filter
        self.user_filter = QComboBox()
        self.user_filter.addItem("Semua User")
        self.load_users()
        self.user_filter.currentIndexChanged.connect(self.filter_cppt_history)
        filter_layout.addWidget(QLabel("User:"))
        filter_layout.addWidget(self.user_filter)
        
        # Sort options
        sort_layout = QHBoxLayout()
        self.sort_combo = QComboBox()
        self.sort_combo.addItems([
            "Tanggal (Terbaru)",
            "Tanggal (Terlama)",
            "User",
            "Panjang Catatan (Terpanjang)",
            "Panjang Catatan (Terpendek)",
            "Versi Terbaru"
        ])
        self.sort_combo.currentIndexChanged.connect(self.filter_cppt_history)
        sort_layout.addWidget(QLabel("Urutkan:"))
        sort_layout.addWidget(self.sort_combo)
        filter_layout.addLayout(sort_layout)
        
        filter_group.setLayout(filter_layout)
        left_layout.addWidget(filter_group)
        
        # CPPT history list
        history_label = QLabel("Riwayat CPPT")
        history_label.setStyleSheet("font-weight: bold;")
        left_layout.addWidget(history_label)
        
        self.cppt_list = QListWidget()
        self.cppt_list.itemClicked.connect(self.load_cppt_content)
        left_layout.addWidget(self.cppt_list)
        
        # Version history list with comparison
        version_label = QLabel("Riwayat Versi")
        version_label.setStyleSheet("font-weight: bold;")
        left_layout.addWidget(version_label)
        
        version_actions_layout = QHBoxLayout()
        self.compare_btn = QPushButton("Bandingkan")
        self.compare_btn.clicked.connect(self.compare_versions)
        self.compare_btn.setEnabled(False)
        version_actions_layout.addWidget(self.compare_btn)
        
        self.merge_btn = QPushButton("Gabungkan")
        self.merge_btn.clicked.connect(self.merge_versions)
        self.merge_btn.setEnabled(False)
        version_actions_layout.addWidget(self.merge_btn)
        
        self.restore_btn = QPushButton("Kembalikan")
        self.restore_btn.clicked.connect(self.restore_version)
        self.restore_btn.setEnabled(False)
        version_actions_layout.addWidget(self.restore_btn)
        
        self.stats_btn = QPushButton("Statistik")
        self.stats_btn.clicked.connect(self.show_version_stats)
        self.stats_btn.setEnabled(False)
        version_actions_layout.addWidget(self.stats_btn)
        
        left_layout.addLayout(version_actions_layout)
        
        # Version list with tags
        self.version_list = QListWidget()
        self.version_list.itemClicked.connect(self.load_version)
        self.version_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        left_layout.addWidget(self.version_list)
        
        # Version tagging with categories and colors
        tag_layout = QHBoxLayout()
        
        # Category selection
        self.category_combo = QComboBox()
        self.category_combo.setEditable(True)
        self.category_combo.setInsertPolicy(QComboBox.InsertPolicy.InsertAlphabetically)
        self.update_category_combo()
        tag_layout.addWidget(QLabel("Kategori:"))
        tag_layout.addWidget(self.category_combo)
        
        # Tag selection
        self.tag_combo = QComboBox()
        self.tag_combo.setEditable(True)
        self.tag_combo.setInsertPolicy(QComboBox.InsertPolicy.InsertAlphabetically)
        self.update_tag_combo()
        tag_layout.addWidget(QLabel("Tag:"))
        tag_layout.addWidget(self.tag_combo)
        
        self.tag_color_btn = QPushButton("Warna Tag")
        self.tag_color_btn.clicked.connect(self.set_tag_color)
        tag_layout.addWidget(self.tag_color_btn)
        
        self.add_tag_btn = QPushButton("Tambah Tag")
        self.add_tag_btn.clicked.connect(self.add_version_tag)
        self.add_tag_btn.setEnabled(False)
        tag_layout.addWidget(self.add_tag_btn)
        
        self.manage_tags_btn = QPushButton("Kelola Tag")
        self.manage_tags_btn.clicked.connect(self.manage_custom_tags)
        tag_layout.addWidget(self.manage_tags_btn)
        
        left_layout.addLayout(tag_layout)
        
        # Version notes
        notes_label = QLabel("Catatan Versi")
        notes_label.setStyleSheet("font-weight: bold;")
        left_layout.addWidget(notes_label)
        
        self.version_notes = QTextEdit()
        self.version_notes.setMaximumHeight(100)
        self.version_notes.setPlaceholderText("Tambahkan catatan untuk versi ini...")
        left_layout.addWidget(self.version_notes)
        
        # Action buttons for selected note
        note_actions_layout = QHBoxLayout()
        self.edit_btn = QPushButton("Edit")
        self.edit_btn.clicked.connect(self.edit_cppt)
        self.edit_btn.setEnabled(False)
        note_actions_layout.addWidget(self.edit_btn)
        
        self.delete_btn = QPushButton("Hapus")
        self.delete_btn.clicked.connect(self.delete_cppt)
        self.delete_btn.setEnabled(False)
        note_actions_layout.addWidget(self.delete_btn)
        
        left_layout.addLayout(note_actions_layout)
        
        # Export button
        export_btn = QPushButton("Export ke CSV")
        export_btn.clicked.connect(self.export_to_csv)
        left_layout.addWidget(export_btn)
        
        split_layout.addWidget(left_widget)

        # Right side - CPPT editor
        editor_widget = QWidget()
        editor_layout = QVBoxLayout(editor_widget)
        
        editor_label = QLabel("Catatan Baru")
        editor_label.setStyleSheet("font-weight: bold;")
        editor_layout.addWidget(editor_label)
        
        # Rich text formatting toolbar
        toolbar = QToolBar()
        toolbar.setMovable(False)
        
        # Font family
        self.font_combo = QFontComboBox()
        self.font_combo.currentFontChanged.connect(self.font_changed)
        toolbar.addWidget(self.font_combo)
        
        # Font size
        self.size_combo = QComboBox()
        self.size_combo.addItems(['8', '9', '10', '11', '12', '14', '16', '18', '20', '22', '24', '26', '28', '36', '48', '72'])
        self.size_combo.setCurrentText('12')
        self.size_combo.currentTextChanged.connect(self.font_size_changed)
        toolbar.addWidget(self.size_combo)
        
        # Bold, italic, underline
        bold_action = toolbar.addAction("B")
        bold_action.setCheckable(True)
        bold_action.triggered.connect(lambda: self.format_text('bold'))
        
        italic_action = toolbar.addAction("I")
        italic_action.setCheckable(True)
        italic_action.triggered.connect(lambda: self.format_text('italic'))
        
        underline_action = toolbar.addAction("U")
        underline_action.setCheckable(True)
        underline_action.triggered.connect(lambda: self.format_text('underline'))
        
        # Text color
        color_action = toolbar.addAction("Warna")
        color_action.triggered.connect(self.text_color)
        
        editor_layout.addWidget(toolbar)
        
        self.cppt_content = QTextEdit()
        self.cppt_content.setPlaceholderText("Masukkan catatan perkembangan pasien...")
        editor_layout.addWidget(self.cppt_content)
        
        split_layout.addWidget(editor_widget)

        layout.addLayout(split_layout)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_cppt)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_users(self):
        try:
            query = "SELECT user_id, username FROM users ORDER BY username"
            results = self.db.execute_query(query)
            for row in results:
                self.user_filter.addItem(row['username'], row['user_id'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat daftar user: {str(e)}")

    def filter_cppt_history(self):
        try:
            search_text = self.search_input.text()
            start_date = self.start_date.date().toPyDate()
            end_date = self.end_date.date().toPyDate()
            user_id = self.user_filter.currentData()
            sort_option = self.sort_combo.currentText()
            
            query = """
                SELECT c.cppt_id, c.created_at, c.created_by, c.content, c.version,
                       u.username, LENGTH(c.content) as content_length
                FROM cppt c
                JOIN users u ON c.created_by = u.user_id
                WHERE c.visit_id = %s
                AND c.created_at BETWEEN %s AND %s
            """
            params = [self.visit_id, start_date, end_date]
            
            if user_id:
                query += " AND c.created_by = %s"
                params.append(user_id)
            
            if search_text:
                query += " AND c.content LIKE %s"
                params.append(f"%{search_text}%")
            
            # Add sorting
            if sort_option == "Tanggal (Terbaru)":
                query += " ORDER BY c.created_at DESC"
            elif sort_option == "Tanggal (Terlama)":
                query += " ORDER BY c.created_at ASC"
            elif sort_option == "User":
                query += " ORDER BY u.username, c.created_at DESC"
            elif sort_option == "Panjang Catatan (Terpanjang)":
                query += " ORDER BY content_length DESC"
            elif sort_option == "Panjang Catatan (Terpendek)":
                query += " ORDER BY content_length ASC"
            else:  # Versi Terbaru
                query += " ORDER BY c.version DESC"
            
            results = self.db.execute_query(query, tuple(params))
            
            self.cppt_list.clear()
            for row in results:
                item_text = f"{row['created_at'].strftime('%Y-%m-%d %H:%M')} - {row['username']} (v{row['version']})"
                item = QListWidgetItem(item_text)
                item.setData(Qt.ItemDataRole.UserRole, row['cppt_id'])
                self.cppt_list.addItem(item)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memfilter riwayat CPPT: {str(e)}")

    def format_text(self, format_type):
        cursor = self.cppt_content.textCursor()
        format = QTextCharFormat()
        
        if format_type == 'bold':
            format.setFontWeight(QFont.Weight.Bold if cursor.charFormat().fontWeight() == QFont.Weight.Normal else QFont.Weight.Normal)
        elif format_type == 'italic':
            format.setFontItalic(not cursor.charFormat().fontItalic())
        elif format_type == 'underline':
            format.setFontUnderline(not cursor.charFormat().fontUnderline())
            
        cursor.mergeCharFormat(format)

    def font_changed(self, font):
        cursor = self.cppt_content.textCursor()
        format = QTextCharFormat()
        format.setFontFamily(font.family())
        cursor.mergeCharFormat(format)

    def font_size_changed(self, size):
        cursor = self.cppt_content.textCursor()
        format = QTextCharFormat()
        format.setFontPointSize(float(size))
        cursor.mergeCharFormat(format)

    def text_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            cursor = self.cppt_content.textCursor()
            format = QTextCharFormat()
            format.setForeground(color)
            cursor.mergeCharFormat(format)

    def load_cppt_content(self, item):
        try:
            self.current_cppt_id = item.data(Qt.ItemDataRole.UserRole)
            query = "SELECT content, version FROM cppt WHERE cppt_id = %s"
            result = self.db.execute_query(query, (self.current_cppt_id,))[0]
            
            # Load rich text content
            self.cppt_content.setHtml(result['content'])
            self.current_version = result['version']
            
            # Load version history
            self.load_version_history(self.current_cppt_id)
            
            # Enable edit and delete buttons
            self.edit_btn.setEnabled(True)
            self.delete_btn.setEnabled(True)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat konten CPPT: {str(e)}")

    def load_version_history(self, cppt_id):
        try:
            query = """
                SELECT cv.version, cv.created_at, cv.created_by, cv.content, cv.notes,
                       u.username, cv.tag, cv.word_count, cv.changes_count
                FROM cppt_versions cv
                JOIN users u ON cv.created_by = u.user_id
                WHERE cv.cppt_id = %s
                ORDER BY cv.version DESC
            """
            results = self.db.execute_query(query, (cppt_id,))
            
            self.version_list.clear()
            for row in results:
                tag_text = f" [{row['tag']}]" if row['tag'] else ""
                item_text = f"Versi {row['version']} - {row['created_at'].strftime('%Y-%m-%d %H:%M')} - {row['username']}{tag_text}"
                item = QListWidgetItem(item_text)
                item.setData(Qt.ItemDataRole.UserRole, row['version'])
                item.setData(Qt.ItemDataRole.UserRole + 1, row['notes'])
                item.setData(Qt.ItemDataRole.UserRole + 2, row['tag'])
                self.version_list.addItem(item)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat riwayat versi: {str(e)}")

    def load_version(self, item):
        try:
            version = item.data(Qt.ItemDataRole.UserRole)
            notes = item.data(Qt.ItemDataRole.UserRole + 1)
            tag = item.data(Qt.ItemDataRole.UserRole + 2)
            
            query = "SELECT content FROM cppt_versions WHERE cppt_id = %s AND version = %s"
            result = self.db.execute_query(query, (self.current_cppt_id, version))[0]
            
            self.cppt_content.setHtml(result['content'])
            self.version_notes.setText(notes or '')
            self.tag_combo.setCurrentText(tag or 'Draft')
            self.selected_version = version
            
            # Enable/disable buttons based on selection
            self.compare_btn.setEnabled(len(self.version_list.selectedItems()) == 2)
            self.merge_btn.setEnabled(len(self.version_list.selectedItems()) >= 2)
            self.restore_btn.setEnabled(True)
            self.stats_btn.setEnabled(True)
            self.add_tag_btn.setEnabled(True)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat versi: {str(e)}")

    def compare_versions(self):
        selected_items = self.version_list.selectedItems()
        if len(selected_items) != 2:
            QMessageBox.warning(self, "Peringatan", "Pilih dua versi untuk dibandingkan!")
            return
            
        try:
            version1 = selected_items[0].data(Qt.ItemDataRole.UserRole)
            version2 = selected_items[1].data(Qt.ItemDataRole.UserRole)
            
            query = "SELECT content FROM cppt_versions WHERE cppt_id = %s AND version = %s"
            content1 = self.db.execute_query(query, (self.current_cppt_id, version1))[0]['content']
            content2 = self.db.execute_query(query, (self.current_cppt_id, version2))[0]['content']
            
            # Create comparison dialog
            dialog = QDialog(self)
            dialog.setWindowTitle("Perbandingan Versi")
            dialog.setMinimumSize(800, 600)
            layout = QVBoxLayout(dialog)
            
            # Split view for comparison
            split_layout = QHBoxLayout()
            
            # Version 1
            v1_layout = QVBoxLayout()
            v1_layout.addWidget(QLabel(f"Versi {version1}"))
            v1_text = QTextEdit()
            v1_text.setHtml(content1)
            v1_text.setReadOnly(True)
            v1_layout.addWidget(v1_text)
            
            # Version 2
            v2_layout = QVBoxLayout()
            v2_layout.addWidget(QLabel(f"Versi {version2}"))
            v2_text = QTextEdit()
            v2_text.setHtml(content2)
            v2_text.setReadOnly(True)
            v2_layout.addWidget(v2_text)
            
            split_layout.addLayout(v1_layout)
            split_layout.addLayout(v2_layout)
            layout.addLayout(split_layout)
            
            # Close button
            close_btn = QPushButton("Tutup")
            close_btn.clicked.connect(dialog.accept)
            layout.addWidget(close_btn)
            
            dialog.exec()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal membandingkan versi: {str(e)}")

    def restore_version(self):
        if not self.selected_version:
            return
            
        reply = QMessageBox.question(
            self,
            "Konfirmasi Kembalikan",
            "Apakah Anda yakin ingin mengembalikan ke versi ini?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                # Get content of selected version
                query = "SELECT content FROM cppt_versions WHERE cppt_id = %s AND version = %s"
                result = self.db.execute_query(query, (self.current_cppt_id, self.selected_version))[0]
                
                # Save current version to history
                current_query = "SELECT content, version FROM cppt WHERE cppt_id = %s"
                current = self.db.execute_query(current_query, (self.current_cppt_id,))[0]
                
                history_query = """
                    INSERT INTO cppt_versions (cppt_id, version, content, created_by, notes)
                    VALUES (%s, %s, %s, %s, %s)
                """
                self.db.execute_query(history_query, (
                    self.current_cppt_id,
                    current['version'],
                    current['content'],
                    1,  # TODO: Get actual user ID
                    "Otomatis disimpan saat mengembalikan ke versi sebelumnya"
                ))
                
                # Restore selected version
                restore_query = """
                    UPDATE cppt 
                    SET content = %s, version = %s, updated_at = NOW()
                    WHERE cppt_id = %s
                """
                self.db.execute_query(restore_query, (
                    result['content'],
                    self.selected_version,
                    self.current_cppt_id
                ))
                
                QMessageBox.information(self, "Sukses", "Versi berhasil dikembalikan!")
                self.cppt_content.setHtml(result['content'])
                self.load_version_history(self.current_cppt_id)
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Gagal mengembalikan versi: {str(e)}")

    def edit_cppt(self):
        if not self.current_cppt_id:
            return
            
        try:
            content = self.cppt_content.toHtml()
            if not content.strip():
                QMessageBox.warning(self, "Peringatan", "Catatan tidak boleh kosong!")
                return

            query = """
                UPDATE cppt 
                SET content = %s, updated_at = NOW()
                WHERE cppt_id = %s
            """
            self.db.execute_query(query, (content, self.current_cppt_id))
            QMessageBox.information(self, "Sukses", "Catatan CPPT berhasil diperbarui!")
            self.cppt_content.clear()
            self.current_cppt_id = None
            self.current_version = None
            self.selected_version = None
            self.edit_btn.setEnabled(False)
            self.delete_btn.setEnabled(False)
            self.compare_btn.setEnabled(False)
            self.merge_btn.setEnabled(False)
            self.restore_btn.setEnabled(False)
            self.stats_btn.setEnabled(False)
            self.add_tag_btn.setEnabled(False)
            self.version_list.clear()
            self.version_notes.clear()
            self.load_cppt_history()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memperbarui catatan CPPT: {str(e)}")

    def delete_cppt(self):
        if not self.current_cppt_id:
            return
            
        reply = QMessageBox.question(
            self,
            "Konfirmasi Hapus",
            "Apakah Anda yakin ingin menghapus catatan ini?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                query = "DELETE FROM cppt WHERE cppt_id = %s"
                self.db.execute_query(query, (self.current_cppt_id,))
                QMessageBox.information(self, "Sukses", "Catatan CPPT berhasil dihapus!")
                self.cppt_content.clear()
                self.current_cppt_id = None
                self.current_version = None
                self.selected_version = None
                self.edit_btn.setEnabled(False)
                self.delete_btn.setEnabled(False)
                self.compare_btn.setEnabled(False)
                self.merge_btn.setEnabled(False)
                self.restore_btn.setEnabled(False)
                self.stats_btn.setEnabled(False)
                self.add_tag_btn.setEnabled(False)
                self.version_list.clear()
                self.version_notes.clear()
                self.load_cppt_history()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Gagal menghapus catatan CPPT: {str(e)}")

    def add_version_tag(self):
        if not self.selected_version:
            return
            
        try:
            tag = self.tag_combo.currentText()
            query = """
                UPDATE cppt_versions 
                SET tag = %s
                WHERE cppt_id = %s AND version = %s
            """
            self.db.execute_query(query, (tag, self.current_cppt_id, self.selected_version))
            self.load_version_history(self.current_cppt_id)
            QMessageBox.information(self, "Sukses", "Tag berhasil ditambahkan!")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menambahkan tag: {str(e)}")

    def manage_custom_tags(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Kelola Tag dan Kategori")
        dialog.setMinimumWidth(600)
        layout = QVBoxLayout(dialog)
        
        # Create tabs for tags and categories
        tabs = QTabWidget()
        
        # Tags tab
        tags_tab = QWidget()
        tags_layout = QVBoxLayout(tags_tab)
        
        # Tag list with categories
        tag_list = QListWidget()
        for tag_name, color, category_id in self.custom_tags:
            category = next((cat[1] for cat in self.tag_categories if cat[0] == category_id), "Tanpa Kategori")
            item = QListWidgetItem(f"{tag_name} [{category}]")
            if color:
                item.setBackground(QColor(color))
            tag_list.addItem(item)
        tags_layout.addWidget(tag_list)
        
        # Add new tag
        add_tag_layout = QHBoxLayout()
        new_tag_input = QLineEdit()
        new_tag_input.setPlaceholderText("Tag baru...")
        add_tag_layout.addWidget(new_tag_input)
        
        category_combo = QComboBox()
        category_combo.addItem("Tanpa Kategori")
        for cat_id, name, _ in self.tag_categories:
            category_combo.addItem(name, cat_id)
        add_tag_layout.addWidget(category_combo)
        
        add_btn = QPushButton("Tambah")
        add_btn.clicked.connect(lambda: self.add_custom_tag(new_tag_input, category_combo, tag_list))
        add_tag_layout.addWidget(add_btn)
        tags_layout.addLayout(add_tag_layout)
        
        # Categories tab
        categories_tab = QWidget()
        categories_layout = QVBoxLayout(categories_tab)
        
        # Category tree
        category_tree = QTreeWidget()
        category_tree.setHeaderLabels(["Kategori"])
        self.populate_category_tree(category_tree)
        categories_layout.addWidget(category_tree)
        
        # Add new category
        add_category_layout = QHBoxLayout()
        new_category_input = QLineEdit()
        new_category_input.setPlaceholderText("Kategori baru...")
        add_category_layout.addWidget(new_category_input)
        
        parent_combo = QComboBox()
        parent_combo.addItem("Kategori Utama")
        for cat_id, name, _ in self.tag_categories:
            parent_combo.addItem(name, cat_id)
        add_category_layout.addWidget(parent_combo)
        
        add_cat_btn = QPushButton("Tambah")
        add_cat_btn.clicked.connect(lambda: self.add_category(new_category_input, parent_combo, category_tree))
        add_category_layout.addWidget(add_cat_btn)
        categories_layout.addLayout(add_category_layout)
        
        # Add tabs
        tabs.addTab(tags_tab, "Tag")
        tabs.addTab(categories_tab, "Kategori")
        
        layout.addWidget(tabs)
        
        # Close button
        close_btn = QPushButton("Tutup")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)
        
        dialog.exec()

    def populate_category_tree(self, tree):
        # Add root categories
        root_categories = [cat for cat in self.tag_categories if cat[2] is None]
        for cat_id, name, _ in root_categories:
            root_item = QTreeWidgetItem([name])
            root_item.setData(0, Qt.ItemDataRole.UserRole, cat_id)
            tree.addTopLevelItem(root_item)
            
            # Add child categories
            child_categories = [cat for cat in self.tag_categories if cat[2] == cat_id]
            for child_id, child_name, _ in child_categories:
                child_item = QTreeWidgetItem([child_name])
                child_item.setData(0, Qt.ItemDataRole.UserRole, child_id)
                root_item.addChild(child_item)

    def add_category(self, input_widget, parent_combo, tree):
        name = input_widget.text().strip()
        if not name:
            return
            
        try:
            parent_id = parent_combo.currentData()
            if parent_id == "Kategori Utama":
                parent_id = None
                
            query = "INSERT INTO tag_categories (name, parent_id) VALUES (%s, %s)"
            self.db.execute_query(query, (name, parent_id))
            
            # Refresh categories
            self.tag_categories = self.load_tag_categories()
            self.update_category_combo()
            
            # Update tree
            tree.clear()
            self.populate_category_tree(tree)
            
            input_widget.clear()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menambahkan kategori: {str(e)}")

    def update_category_combo(self):
        self.category_combo.clear()
        self.category_combo.addItem("Semua Kategori")
        
        # Add root categories
        root_categories = [cat for cat in self.tag_categories if cat[2] is None]
        for cat_id, name, _ in root_categories:
            self.category_combo.addItem(name, cat_id)
            
            # Add child categories with indentation
            child_categories = [cat for cat in self.tag_categories if cat[2] == cat_id]
            for child_id, child_name, _ in child_categories:
                self.category_combo.addItem(f"  {child_name}", child_id)

    def update_tag_combo(self):
        self.tag_combo.clear()
        selected_category = self.category_combo.currentData()
        
        if selected_category:
            # Filter tags by category
            tags = [tag for tag in self.custom_tags if tag[2] == selected_category]
        else:
            tags = self.custom_tags
            
        for tag_name, color, _ in tags:
            item = QListWidgetItem(tag_name)
            if color:
                item.setBackground(QColor(color))
            self.tag_combo.addItem(tag_name)

    def set_tag_color(self):
        tag = self.tag_combo.currentText()
        if not tag:
            return
            
        color = QColorDialog.getColor()
        if color.isValid():
            try:
                query = "UPDATE custom_tags SET color = %s WHERE tag_name = %s"
                self.db.execute_query(query, (color.name(), tag))
                self.load_custom_tags()
                self.update_tag_combo()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Gagal mengatur warna tag: {str(e)}")

    def load_custom_tags(self):
        try:
            query = "SELECT tag_name, color FROM custom_tags ORDER BY tag_name"
            results = self.db.execute_query(query)
            self.custom_tags = [(row['tag_name'], row['color']) for row in results]
            return [row['tag_name'] for row in results]
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat tag kustom: {str(e)}")
            return []

    def load_tag_categories(self):
        try:
            query = "SELECT category_id, name, parent_id FROM tag_categories ORDER BY name"
            results = self.db.execute_query(query)
            return [(row['category_id'], row['name'], row['parent_id']) for row in results]
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat kategori tag: {str(e)}")
            return []

    def show_version_stats(self):
        if not self.current_cppt_id:
            return
            
        try:
            # Get basic stats
            query = """
                SELECT 
                    COUNT(*) as total_versions,
                    MIN(created_at) as first_version,
                    MAX(created_at) as last_version,
                    AVG(word_count) as avg_words,
                    SUM(changes_count) as total_changes,
                    COUNT(DISTINCT created_by) as unique_authors,
                    COUNT(DISTINCT tag) as unique_tags,
                    AVG(TIMESTAMPDIFF(HOUR, LAG(created_at) OVER (ORDER BY version), created_at)) as avg_time_between_versions,
                    MAX(word_count) as max_words,
                    MIN(word_count) as min_words,
                    STDDEV(word_count) as word_count_stddev
                FROM cppt_versions
                WHERE cppt_id = %s
            """
            stats = self.db.execute_query(query, (self.current_cppt_id,))[0]
            
            # Get tag distribution
            tag_query = """
                SELECT tc.name as category, cv.tag, COUNT(*) as count
                FROM cppt_versions cv
                LEFT JOIN custom_tags ct ON cv.tag = ct.tag_name
                LEFT JOIN tag_categories tc ON ct.category_id = tc.category_id
                WHERE cv.cppt_id = %s AND cv.tag IS NOT NULL
                GROUP BY tc.name, cv.tag
                ORDER BY tc.name, count DESC
            """
            tag_stats = self.db.execute_query(tag_query, (self.current_cppt_id,))
            
            # Get author contribution
            author_query = """
                SELECT u.username, COUNT(*) as versions, SUM(changes_count) as total_changes,
                       AVG(word_count) as avg_words, MAX(word_count) as max_words
                FROM cppt_versions cv
                JOIN users u ON cv.created_by = u.user_id
                WHERE cv.cppt_id = %s
                GROUP BY u.user_id, u.username
                ORDER BY versions DESC
            """
            author_stats = self.db.execute_query(author_query, (self.current_cppt_id,))
            
            # Get version history for timeline
            timeline_query = """
                SELECT version, created_at, word_count, changes_count,
                       TIMESTAMPDIFF(HOUR, LAG(created_at) OVER (ORDER BY version), created_at) as time_diff
                FROM cppt_versions
                WHERE cppt_id = %s
                ORDER BY version
            """
            timeline_stats = self.db.execute_query(timeline_query, (self.current_cppt_id,))
            
            # Create stats dialog with tabs
            dialog = QDialog(self)
            dialog.setWindowTitle("Statistik Versi")
            dialog.setMinimumSize(1000, 800)
            layout = QVBoxLayout(dialog)
            
            tabs = QTabWidget()
            
            # Overview tab with charts
            overview_tab = QWidget()
            overview_layout = QVBoxLayout(overview_tab)
            
            # Create figure for charts
            fig = plt.figure(figsize=(10, 12))
            gs = fig.add_gridspec(3, 2)
            
            # Word count trend
            ax1 = fig.add_subplot(gs[0, :])
            versions = [row['version'] for row in timeline_stats]
            word_counts = [row['word_count'] for row in timeline_stats]
            ax1.plot(versions, word_counts, marker='o')
            ax1.set_title('Trend Jumlah Kata')
            ax1.set_xlabel('Versi')
            ax1.set_ylabel('Jumlah Kata')
            ax1.grid(True)
            
            # Changes per version
            ax2 = fig.add_subplot(gs[1, 0])
            changes = [row['changes_count'] for row in timeline_stats]
            ax2.bar(versions, changes)
            ax2.set_title('Perubahan per Versi')
            ax2.set_xlabel('Versi')
            ax2.set_ylabel('Jumlah Perubahan')
            ax2.grid(True)
            
            # Time between versions
            ax3 = fig.add_subplot(gs[1, 1])
            time_diffs = [row['time_diff'] for row in timeline_stats if row['time_diff'] is not None]
            if time_diffs:
                ax3.hist(time_diffs, bins=20)
                ax3.set_title('Distribusi Waktu Antar Versi')
                ax3.set_xlabel('Waktu (jam)')
                ax3.set_ylabel('Frekuensi')
                ax3.grid(True)
            
            # Word count distribution
            ax4 = fig.add_subplot(gs[2, 0])
            ax4.hist(word_counts, bins=20)
            ax4.set_title('Distribusi Jumlah Kata')
            ax4.set_xlabel('Jumlah Kata')
            ax4.set_ylabel('Frekuensi')
            ax4.grid(True)
            
            # Changes distribution
            ax5 = fig.add_subplot(gs[2, 1])
            ax5.hist(changes, bins=20)
            ax5.set_title('Distribusi Perubahan')
            ax5.set_xlabel('Jumlah Perubahan')
            ax5.set_ylabel('Frekuensi')
            ax5.grid(True)
            
            # Add canvas to layout
            canvas = FigureCanvas(fig)
            overview_layout.addWidget(canvas)
            
            # Basic stats text
            overview_text = f"""
            Total Versi: {stats['total_versions']}
            Jumlah Penulis: {stats['unique_authors']}
            Total Perubahan: {stats['total_changes']}
            Rata-rata Kata: {stats['avg_words']:.1f}
            Rata-rata Waktu Antar Versi: {stats['avg_time_between_versions']:.1f} jam
            Jumlah Tag Unik: {stats['unique_tags']}
            Maksimum Kata: {stats['max_words']}
            Minimum Kata: {stats['min_words']}
            Standar Deviasi Kata: {stats['word_count_stddev']:.1f}
            """
            
            overview_label = QLabel(overview_text)
            overview_label.setStyleSheet("font-family: monospace;")
            overview_layout.addWidget(overview_label)
            
            # Tag distribution tab with pie chart
            tag_tab = QWidget()
            tag_layout = QVBoxLayout(tag_tab)
            
            # Create pie chart
            fig, ax = plt.subplots(figsize=(8, 8))
            tags = [f"{row['category']} - {row['tag']}" for row in tag_stats]
            counts = [row['count'] for row in tag_stats]
            ax.pie(counts, labels=tags, autopct='%1.1f%%')
            ax.set_title('Distribusi Tag per Kategori')
            
            # Add canvas to layout
            canvas = FigureCanvas(fig)
            tag_layout.addWidget(canvas)
            
            # Tag table
            tag_table = QTableWidget()
            tag_table.setColumnCount(3)
            tag_table.setHorizontalHeaderLabels(["Kategori", "Tag", "Jumlah"])
            tag_table.setRowCount(len(tag_stats))
            
            for i, row in enumerate(tag_stats):
                tag_table.setItem(i, 0, QTableWidgetItem(row['category'] or 'Tanpa Kategori'))
                tag_table.setItem(i, 1, QTableWidgetItem(row['tag']))
                tag_table.setItem(i, 2, QTableWidgetItem(str(row['count'])))
            
            tag_layout.addWidget(tag_table)
            
            # Author contribution tab with charts
            author_tab = QWidget()
            author_layout = QVBoxLayout(author_tab)
            
            # Create figure for author charts
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 12))
            
            # Versions per author
            authors = [row['username'] for row in author_stats]
            versions = [row['versions'] for row in author_stats]
            ax1.bar(authors, versions)
            ax1.set_title('Jumlah Versi per Penulis')
            ax1.set_xlabel('Penulis')
            ax1.set_ylabel('Jumlah Versi')
            plt.xticks(rotation=45)
            
            # Average word count per author
            avg_words = [row['avg_words'] for row in author_stats]
            ax2.bar(authors, avg_words)
            ax2.set_title('Rata-rata Jumlah Kata per Penulis')
            ax2.set_xlabel('Penulis')
            ax2.set_ylabel('Rata-rata Kata')
            plt.xticks(rotation=45)
            
            # Add canvas to layout
            canvas = FigureCanvas(fig)
            author_layout.addWidget(canvas)
            
            # Author table
            author_table = QTableWidget()
            author_table.setColumnCount(5)
            author_table.setHorizontalHeaderLabels([
                "Penulis", "Jumlah Versi", "Total Perubahan",
                "Rata-rata Kata", "Maksimum Kata"
            ])
            author_table.setRowCount(len(author_stats))
            
            for i, row in enumerate(author_stats):
                author_table.setItem(i, 0, QTableWidgetItem(row['username']))
                author_table.setItem(i, 1, QTableWidgetItem(str(row['versions'])))
                author_table.setItem(i, 2, QTableWidgetItem(str(row['total_changes'])))
                author_table.setItem(i, 3, QTableWidgetItem(f"{row['avg_words']:.1f}"))
                author_table.setItem(i, 4, QTableWidgetItem(str(row['max_words'])))
            
            author_layout.addWidget(author_table)
            
            # Add tabs
            tabs.addTab(overview_tab, "Ringkasan")
            tabs.addTab(tag_tab, "Distribusi Tag")
            tabs.addTab(author_tab, "Kontribusi Penulis")
            
            layout.addWidget(tabs)
            
            # Close button
            close_btn = QPushButton("Tutup")
            close_btn.clicked.connect(dialog.accept)
            layout.addWidget(close_btn)
            
            dialog.exec()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menampilkan statistik: {str(e)}")

    def merge_versions(self):
        selected_items = self.version_list.selectedItems()
        if len(selected_items) < 2:
            QMessageBox.warning(self, "Peringatan", "Pilih minimal dua versi untuk digabungkan!")
            return
            
        try:
            # Get content of selected versions
            versions = [item.data(Qt.ItemDataRole.UserRole) for item in selected_items]
            query = "SELECT content FROM cppt_versions WHERE cppt_id = %s AND version = %s"
            
            # Create merge dialog with conflict resolution
            dialog = QDialog(self)
            dialog.setWindowTitle("Gabungkan Versi")
            dialog.setMinimumSize(1200, 800)
            layout = QVBoxLayout(dialog)
            
            # Split view for versions
            split_layout = QHBoxLayout()
            
            # Version 1
            v1_layout = QVBoxLayout()
            v1_layout.addWidget(QLabel(f"Versi {versions[0]}"))
            v1_text = QTextEdit()
            v1_text.setReadOnly(True)
            v1_layout.addWidget(v1_text)
            
            # Version 2
            v2_layout = QVBoxLayout()
            v2_layout.addWidget(QLabel(f"Versi {versions[1]}"))
            v2_text = QTextEdit()
            v2_text.setReadOnly(True)
            v2_layout.addWidget(v2_text)
            
            # Get content
            content1 = self.db.execute_query(query, (self.current_cppt_id, versions[0]))[0]['content']
            content2 = self.db.execute_query(query, (self.current_cppt_id, versions[1]))[0]['content']
            
            v1_text.setHtml(content1)
            v2_text.setHtml(content2)
            
            split_layout.addLayout(v1_layout)
            split_layout.addLayout(v2_layout)
            layout.addLayout(split_layout)
            
            # Conflict resolution section
            conflict_group = QGroupBox("Resolusi Konflik")
            conflict_layout = QVBoxLayout()
            
            # Conflict list
            conflict_list = QListWidget()
            conflict_layout.addWidget(conflict_list)
            
            # Conflict details
            conflict_details = QTextEdit()
            conflict_details.setReadOnly(True)
            conflict_layout.addWidget(conflict_details)
            
            # Resolution options
            resolution_layout = QHBoxLayout()
            
            self.resolve_combo = QComboBox()
            self.resolve_combo.addItems([f"Versi {v}" for v in versions])
            resolution_layout.addWidget(QLabel("Pilih versi untuk konflik:"))
            resolution_layout.addWidget(self.resolve_combo)
            
            resolve_btn = QPushButton("Resolusi Otomatis")
            resolve_btn.clicked.connect(lambda: self.resolve_conflicts(conflict_list, conflict_details))
            resolution_layout.addWidget(resolve_btn)
            
            conflict_layout.addLayout(resolution_layout)
            conflict_group.setLayout(conflict_layout)
            layout.addWidget(conflict_group)
            
            # Find conflicts
            differ = difflib.Differ()
            diff = list(differ.compare(content1.splitlines(), content2.splitlines()))
            
            # Process conflicts
            conflicts = []
            current_conflict = []
            
            for line in diff:
                if line.startswith('+ ') or line.startswith('- '):
                    current_conflict.append(line)
                elif line.startswith('? '):
                    continue
                elif current_conflict:
                    conflicts.append(current_conflict)
                    current_conflict = []
            
            if current_conflict:
                conflicts.append(current_conflict)
            
            # Add conflicts to list
            for i, conflict in enumerate(conflicts):
                item = QListWidgetItem(f"Konflik {i+1}")
                item.setData(Qt.ItemDataRole.UserRole, conflict)
                conflict_list.addItem(item)
            
            # Show first conflict
            if conflicts:
                self.show_conflict(conflicts[0], conflict_details)
            
            # Conflict selection
            conflict_list.itemClicked.connect(
                lambda item: self.show_conflict(item.data(Qt.ItemDataRole.UserRole), conflict_details)
            )
            
            # Merge button
            merge_btn = QPushButton("Gabungkan")
            merge_btn.clicked.connect(dialog.accept)
            layout.addWidget(merge_btn)
            
            if dialog.exec() == QDialog.DialogCode.Accepted:
                # Get selected content and resolve conflicts
                selected_content = []
                for i, version in enumerate(versions):
                    if layout.itemAt(i).widget().findChild(QCheckBox).isChecked():
                        result = self.db.execute_query(query, (self.current_cppt_id, version))[0]
                        selected_content.append(result['content'])
                
                # Combine content with conflict resolution
                merged_content = self.merge_with_conflicts(selected_content)
                
                # Save merged version
                self.cppt_content.setHtml(merged_content)
                self.save_cppt()
                
                QMessageBox.information(self, "Sukses", "Versi berhasil digabungkan!")
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menggabungkan versi: {str(e)}")

    def show_conflict(self, conflict, details):
        details.clear()
        for line in conflict:
            if line.startswith('+ '):
                details.append(f"<span style='color: green'>+ {line[2:]}</span>")
            elif line.startswith('- '):
                details.append(f"<span style='color: red'>- {line[2:]}</span>")
            else:
                details.append(line[2:])

    def resolve_conflicts(self, conflict_list, conflict_details):
        selected_version = int(self.resolve_combo.currentText().split()[-1])
        resolved_content = []
        
        for i in range(conflict_list.count()):
            item = conflict_list.item(i)
            conflict = item.data(Qt.ItemDataRole.UserRole)
            
            for line in conflict:
                if line.startswith('+ '):
                    if selected_version == versions[1]:
                        resolved_content.append(line[2:])
                elif line.startswith('- '):
                    if selected_version == versions[0]:
                        resolved_content.append(line[2:])
                else:
                    resolved_content.append(line[2:])
        
        # Update conflict details
        conflict_details.clear()
        conflict_details.setPlainText('\n'.join(resolved_content))

    def merge_with_conflicts(self, contents):
        try:
            # Use difflib for smarter merging
            differ = difflib.Differ()
            merged_lines = []
            
            # Compare each version with the next
            for i in range(len(contents) - 1):
                diff = list(differ.compare(contents[i].splitlines(), contents[i + 1].splitlines()))
                
                for line in diff:
                    if line.startswith('+ '):
                        merged_lines.append(line[2:])
                    elif line.startswith('- '):
                        if i == 0:  # Keep deletions from first version
                            merged_lines.append(line[2:])
                    elif line.startswith('? '):
                        continue
                    else:
                        merged_lines.append(line[2:])
            
            return '\n'.join(merged_lines)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menggabungkan konten: {str(e)}")
            return "\n\n---\n\n".join(contents)

    def save_cppt(self):
        try:
            content = self.cppt_content.toHtml()
            if not content.strip():
                QMessageBox.warning(self, "Peringatan", "Catatan tidak boleh kosong!")
                return

            # Calculate word count and changes
            word_count = len(content.split())
            changes_count = 0
            if self.current_cppt_id:
                query = "SELECT content FROM cppt WHERE cppt_id = %s"
                old_content = self.db.execute_query(query, (self.current_cppt_id,))[0]['content']
                changes_count = self.calculate_changes(old_content, content)

            if self.current_cppt_id:
                # Save current version to history
                query = """
                    INSERT INTO cppt_versions (cppt_id, version, content, created_by, notes, tag, word_count, changes_count)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """
                params = (
                    self.current_cppt_id,
                    self.current_version,
                    content,
                    1,  # TODO: Get actual user ID
                    self.version_notes.toPlainText(),
                    self.tag_combo.currentText(),
                    word_count,
                    changes_count
                )
                self.db.execute_query(query, params)
                
                # Update current version
                query = """
                    UPDATE cppt 
                    SET content = %s, version = version + 1, updated_at = NOW()
                    WHERE cppt_id = %s
                """
                self.db.execute_query(query, (content, self.current_cppt_id))
                QMessageBox.information(self, "Sukses", "Catatan CPPT berhasil diperbarui!")
            else:
                # Create new note
                query = """
                    INSERT INTO cppt (visit_id, content, version, created_by)
                    VALUES (%s, %s, 1, %s)
                """
                params = (
                    self.visit_id,
                    content,
                    1  # TODO: Get actual user ID
                )
                self.db.execute_query(query, params)
                
                # Save first version
                cppt_id = self.db.execute_query("SELECT LAST_INSERT_ID() as id")[0]['id']
                query = """
                    INSERT INTO cppt_versions (cppt_id, version, content, created_by, notes, tag, word_count, changes_count)
                    VALUES (%s, 1, %s, %s, %s, %s, %s, 0)
                """
                params = (
                    cppt_id,
                    content,
                    1,  # TODO: Get actual user ID
                    self.version_notes.toPlainText(),
                    self.tag_combo.currentText(),
                    word_count
                )
                self.db.execute_query(query, params)
                QMessageBox.information(self, "Sukses", "Catatan CPPT berhasil disimpan!")
            
            self.cppt_content.clear()
            self.version_notes.clear()
            self.current_cppt_id = None
            self.current_version = None
            self.selected_version = None
            self.edit_btn.setEnabled(False)
            self.delete_btn.setEnabled(False)
            self.compare_btn.setEnabled(False)
            self.merge_btn.setEnabled(False)
            self.restore_btn.setEnabled(False)
            self.stats_btn.setEnabled(False)
            self.add_tag_btn.setEnabled(False)
            self.version_list.clear()
            self.load_cppt_history()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan catatan CPPT: {str(e)}")

    def calculate_changes(self, old_content, new_content):
        """Calculate the number of changes between two versions"""
        # Simple word-based comparison
        old_words = set(old_content.split())
        new_words = set(new_content.split())
        added = len(new_words - old_words)
        removed = len(old_words - new_words)
        return added + removed

    def export_to_csv(self):
        try:
            # Get file path from user
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Export CPPT ke CSV",
                "",
                "CSV Files (*.csv)"
            )
            
            if not file_path:
                return
                
            # Get all CPPT entries for the visit
            query = """
                SELECT c.created_at, c.content, u.username
                FROM cppt c
                JOIN users u ON c.created_by = u.user_id
                WHERE c.visit_id = %s
                ORDER BY c.created_at DESC
            """
            results = self.db.execute_query(query, (self.visit_id,))
            
            # Write to CSV
            with open(file_path, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(['Tanggal', 'User', 'Catatan'])
                for row in results:
                    writer.writerow([
                        row['created_at'].strftime('%Y-%m-%d %H:%M'),
                        row['username'],
                        row['content']
                    ])
            
            QMessageBox.information(self, "Sukses", "Data CPPT berhasil diekspor ke CSV!")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal mengekspor data CPPT: {str(e)}")

    def load_cppt_history(self):
        self.filter_cppt_history()

class RawatJalanWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.current_visit_id = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Create tab widget
        tabs = QTabWidget()
        
        # Patient List Tab
        patient_tab = QWidget()
        patient_layout = QVBoxLayout(patient_tab)
        
        # Patient search
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Cari pasien...")
        self.search_input.textChanged.connect(self.search_patients)
        search_layout.addWidget(self.search_input)
        patient_layout.addLayout(search_layout)
        
        # Patient table
        self.patient_table = QTableWidget()
        self.patient_table.setColumnCount(6)
        self.patient_table.setHorizontalHeaderLabels([
            "No. RM",
            "Nama Pasien",
            "Tanggal Kunjungan",
            "Dokter",
            "Status",
            "Aksi"
        ])
        patient_layout.addWidget(self.patient_table)
        
        tabs.addTab(patient_tab, "Daftar Pasien")
        
        # Visit Details Tab
        visit_tab = QWidget()
        visit_layout = QVBoxLayout(visit_tab)
        
        # Visit information
        info_layout = QFormLayout()
        self.patient_info = QLabel()
        info_layout.addRow("Informasi Pasien:", self.patient_info)
        self.diagnosis = QTextEdit()
        info_layout.addRow("Diagnosis:", self.diagnosis)
        self.treatment = QTextEdit()
        info_layout.addRow("Rencana Tindakan:", self.treatment)
        visit_layout.addLayout(info_layout)
        
        # Action buttons
        button_layout = QHBoxLayout()
        self.soap_btn = QPushButton("SOAP")
        self.soap_btn.clicked.connect(self.show_soap)
        button_layout.addWidget(self.soap_btn)
        
        self.procedure_btn = QPushButton("Tindakan")
        self.procedure_btn.clicked.connect(self.show_procedure)
        button_layout.addWidget(self.procedure_btn)
        
        self.cppt_btn = QPushButton("CPPT")
        self.cppt_btn.clicked.connect(self.show_cppt)
        button_layout.addWidget(self.cppt_btn)
        
        visit_layout.addLayout(button_layout)
        
        tabs.addTab(visit_tab, "Detail Kunjungan")
        
        layout.addWidget(tabs)
        
        # Initial load
        self.load_patients()

    def search_patients(self):
        search_text = self.search_input.text()
        try:
            query = """
                SELECT v.visit_id, p.medical_record_number, p.full_name,
                       v.visit_date, d.full_name as doctor_name, v.status
                FROM outpatient_visits v
                JOIN registration r ON v.registration_id = r.registration_id
                JOIN patients p ON r.patient_id = p.patient_id
                LEFT JOIN doctors d ON v.doctor_id = d.doctor_id
                WHERE p.full_name LIKE %s OR p.medical_record_number LIKE %s
                ORDER BY v.visit_date DESC
            """
            results = self.db.execute_query(query, (f"%{search_text}%", f"%{search_text}%"))
            self.update_patient_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal mencari pasien: {str(e)}")

    def load_patients(self):
        try:
            query = """
                SELECT v.visit_id, p.medical_record_number, p.full_name,
                       v.visit_date, d.full_name as doctor_name, v.status
                FROM outpatient_visits v
                JOIN registration r ON v.registration_id = r.registration_id
                JOIN patients p ON r.patient_id = p.patient_id
                LEFT JOIN doctors d ON v.doctor_id = d.doctor_id
                ORDER BY v.visit_date DESC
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
            self.patient_table.setItem(i, 2, QTableWidgetItem(str(row['visit_date'])))
            self.patient_table.setItem(i, 3, QTableWidgetItem(row['doctor_name'] or ''))
            self.patient_table.setItem(i, 4, QTableWidgetItem(row['status']))
            
            action_button = QPushButton("Detail")
            action_button.clicked.connect(lambda checked, r=row: self.show_visit_detail(r))
            self.patient_table.setCellWidget(i, 5, action_button)

    def show_visit_detail(self, visit_data):
        try:
            self.current_visit_id = visit_data['visit_id']
            query = """
                SELECT v.*, p.full_name, p.medical_record_number,
                       d.full_name as doctor_name
                FROM outpatient_visits v
                JOIN registration r ON v.registration_id = r.registration_id
                JOIN patients p ON r.patient_id = p.patient_id
                LEFT JOIN doctors d ON v.doctor_id = d.doctor_id
                WHERE v.visit_id = %s
            """
            result = self.db.execute_query(query, (visit_data['visit_id'],))[0]
            
            self.patient_info.setText(
                f"No. RM: {result['medical_record_number']}\n"
                f"Nama: {result['full_name']}\n"
                f"Dokter: {result['doctor_name'] or 'Belum ditugaskan'}"
            )
            self.diagnosis.setText(result['diagnosis'] or '')
            self.treatment.setText(result['treatment_plan'] or '')
            
            # Switch to visit details tab
            self.parent().setCurrentIndex(1)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat detail kunjungan: {str(e)}")

    def show_soap(self):
        if not self.current_visit_id:
            QMessageBox.warning(self, "Peringatan", "Silakan pilih pasien terlebih dahulu!")
            return
        dialog = SOAPNoteDialog(self.current_visit_id, self)
        dialog.exec()

    def show_procedure(self):
        if not self.current_visit_id:
            QMessageBox.warning(self, "Peringatan", "Silakan pilih pasien terlebih dahulu!")
            return
        dialog = ProcedureDialog(self.current_visit_id, self)
        dialog.exec()

    def show_cppt(self):
        if not self.current_visit_id:
            QMessageBox.warning(self, "Peringatan", "Silakan pilih pasien terlebih dahulu!")
            return
        dialog = CPPTNoteDialog(self.current_visit_id, self)
        dialog.exec() 