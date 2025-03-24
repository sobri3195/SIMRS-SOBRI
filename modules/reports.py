from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QLabel, QTableWidget, QTableWidgetItem, QComboBox,
                            QLineEdit, QDateEdit, QMessageBox, QDialog,
                            QFormLayout, QTextEdit, QTabWidget, QSpinBox,
                            QListWidget, QListWidgetItem, QScrollArea, QFileDialog,
                            QCheckBox, QGroupBox, QTreeWidget, QTreeWidgetItem,
                            QDoubleSpinBox, QTableWidget, QHeaderView, QTimeEdit,
                            QCalendarWidget, QSplitter, QFrame)
from PyQt6.QtCore import Qt, QDate, QTime, QTimer
from PyQt6.QtGui import QTextCharFormat, QColor, QFont, QTextCursor, QPainter
from database import Database
import datetime
import csv
from datetime import datetime, timedelta
import os
import json
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import pandas as pd
import seaborn as sns

class ReportsWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.init_ui()
        self.load_templates()
        self.load_saved_reports()
        self.load_scheduled_reports()
        self.load_report_history()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Tabs
        tabs = QTabWidget()
        
        # Report Builder Tab
        builder_tab = QWidget()
        builder_layout = QVBoxLayout(builder_tab)
        
        # Template Selection
        template_layout = QHBoxLayout()
        self.template_combo = QComboBox()
        self.template_combo.currentIndexChanged.connect(self.load_template_parameters)
        template_layout.addWidget(QLabel("Template:"))
        template_layout.addWidget(self.template_combo)
        builder_layout.addLayout(template_layout)
        
        # Parameters Frame
        self.parameters_frame = QFrame()
        self.parameters_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        parameters_layout = QVBoxLayout(self.parameters_frame)
        builder_layout.addWidget(self.parameters_frame)
        
        # Preview Frame
        preview_layout = QHBoxLayout()
        
        # Data Preview
        self.preview_table = QTableWidget()
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        preview_layout.addWidget(self.preview_table)
        
        # Chart Preview
        self.chart_frame = QFrame()
        self.chart_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        chart_layout = QVBoxLayout(self.chart_frame)
        self.chart_canvas = None
        chart_layout.addWidget(self.chart_frame)
        preview_layout.addWidget(self.chart_frame)
        
        builder_layout.addLayout(preview_layout)
        
        # Buttons
        button_layout = QHBoxLayout()
        generate_btn = QPushButton("Generate Report")
        generate_btn.clicked.connect(self.generate_report)
        button_layout.addWidget(generate_btn)
        
        save_btn = QPushButton("Save Report")
        save_btn.clicked.connect(self.save_report)
        button_layout.addWidget(save_btn)
        
        schedule_btn = QPushButton("Schedule Report")
        schedule_btn.clicked.connect(self.schedule_report)
        button_layout.addWidget(schedule_btn)
        
        builder_layout.addLayout(button_layout)
        
        # Saved Reports Tab
        saved_tab = QWidget()
        saved_layout = QVBoxLayout(saved_tab)
        
        # Saved Reports Table
        self.saved_table = QTableWidget()
        self.saved_table.setColumnCount(4)
        self.saved_table.setHorizontalHeaderLabels([
            "Report Name",
            "Template",
            "Created By",
            "Created At"
        ])
        self.saved_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        saved_layout.addWidget(self.saved_table)
        
        # Scheduled Reports Tab
        scheduled_tab = QWidget()
        scheduled_layout = QVBoxLayout(scheduled_tab)
        
        # Scheduled Reports Table
        self.scheduled_table = QTableWidget()
        self.scheduled_table.setColumnCount(6)
        self.scheduled_table.setHorizontalHeaderLabels([
            "Schedule Name",
            "Template",
            "Frequency",
            "Last Run",
            "Next Run",
            "Status"
        ])
        self.scheduled_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        scheduled_layout.addWidget(self.scheduled_table)
        
        # History Tab
        history_tab = QWidget()
        history_layout = QVBoxLayout(history_tab)
        
        # History Table
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(5)
        self.history_table.setHorizontalHeaderLabels([
            "Report Name",
            "Template",
            "Generated By",
            "Generated At",
            "Status"
        ])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        history_layout.addWidget(self.history_table)
        
        # Add tabs
        tabs.addTab(builder_tab, "Report Builder")
        tabs.addTab(saved_tab, "Saved Reports")
        tabs.addTab(scheduled_tab, "Scheduled Reports")
        tabs.addTab(history_tab, "History")
        
        layout.addWidget(tabs)

    def load_templates(self):
        try:
            query = "SELECT template_name, category FROM report_templates ORDER BY category, template_name"
            results = self.db.execute_query(query)
            for row in results:
                self.template_combo.addItem(f"{row['template_name']} ({row['category']})")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat template: {str(e)}")

    def load_template_parameters(self):
        try:
            # Clear existing parameters
            while self.parameters_frame.layout().count():
                item = self.parameters_frame.layout().takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            template_name = self.template_combo.currentText().split(" (")[0]
            query = "SELECT parameters FROM report_templates WHERE template_name = %s"
            result = self.db.execute_query(query, (template_name,), fetch_one=True)
            
            if result and result['parameters']:
                parameters = json.loads(result['parameters'])
                for param in parameters:
                    if param['type'] == 'date':
                        widget = QDateEdit()
                        widget.setDate(QDate.currentDate())
                    elif param['type'] == 'number':
                        widget = QSpinBox()
                        widget.setRange(param.get('min', 0), param.get('max', 999999))
                    else:
                        widget = QLineEdit()
                    
                    label = QLabel(param['label'])
                    self.parameters_frame.layout().addRow(label, widget)
            
            # Add preview button
            preview_btn = QPushButton("Preview")
            preview_btn.clicked.connect(self.preview_report)
            self.parameters_frame.layout().addRow(preview_btn)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat parameter: {str(e)}")

    def preview_report(self):
        try:
            template_name = self.template_combo.currentText().split(" (")[0]
            query = "SELECT query FROM report_templates WHERE template_name = %s"
            result = self.db.execute_query(query, (template_name,), fetch_one=True)
            
            if result:
                # Get parameter values
                parameters = {}
                for i in range(self.parameters_frame.layout().rowCount() - 1):  # -1 for preview button
                    label = self.parameters_frame.layout().itemAt(i, QFormLayout.ItemRole.LabelRole).widget()
                    widget = self.parameters_frame.layout().itemAt(i, QFormLayout.ItemRole.FieldRole).widget()
                    
                    if isinstance(widget, QDateEdit):
                        value = widget.date().toPyDate()
                    elif isinstance(widget, QSpinBox):
                        value = widget.value()
                    else:
                        value = widget.text()
                    
                    parameters[label.text().replace(":", "").lower()] = value
                
                # Execute query with parameters
                results = self.db.execute_query(result['query'], tuple(parameters.values()))
                
                # Update preview table
                if results:
                    self.preview_table.setRowCount(len(results))
                    self.preview_table.setColumnCount(len(results[0]))
                    self.preview_table.setHorizontalHeaderLabels(results[0].keys())
                    
                    for i, row in enumerate(results):
                        for j, value in enumerate(row.values()):
                            self.preview_table.setItem(i, j, QTableWidgetItem(str(value)))
                    
                    # Create chart if applicable
                    self.create_chart(results)
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat preview: {str(e)}")

    def create_chart(self, data):
        try:
            # Clear existing chart
            if self.chart_canvas:
                self.chart_canvas.deleteLater()
            
            # Create new chart
            df = pd.DataFrame(data)
            
            # Create figure and canvas
            fig, ax = plt.subplots(figsize=(6, 4))
            
            # Determine chart type based on data
            if len(df.columns) >= 2:
                if df.dtypes[df.columns[1]] in ['int64', 'float64']:
                    # Bar chart for numeric values
                    sns.barplot(data=df, x=df.columns[0], y=df.columns[1], ax=ax)
                else:
                    # Line chart for time series
                    sns.lineplot(data=df, x=df.columns[0], y=df.columns[1], ax=ax)
            
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            self.chart_canvas = FigureCanvas(fig)
            self.chart_frame.layout().addWidget(self.chart_canvas)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal membuat chart: {str(e)}")

    def generate_report(self):
        try:
            template_name = self.template_combo.currentText().split(" (")[0]
            
            # Get parameter values
            parameters = {}
            for i in range(self.parameters_frame.layout().rowCount() - 1):
                label = self.parameters_frame.layout().itemAt(i, QFormLayout.ItemRole.LabelRole).widget()
                widget = self.parameters_frame.layout().itemAt(i, QFormLayout.ItemRole.FieldRole).widget()
                
                if isinstance(widget, QDateEdit):
                    value = widget.date().toPyDate()
                elif isinstance(widget, QSpinBox):
                    value = widget.value()
                else:
                    value = widget.text()
                
                parameters[label.text().replace(":", "").lower()] = value
            
            # Get query
            query = "SELECT query FROM report_templates WHERE template_name = %s"
            result = self.db.execute_query(query, (template_name,), fetch_one=True)
            
            if result:
                # Execute query
                results = self.db.execute_query(result['query'], tuple(parameters.values()))
                
                if results:
                    # Save to file
                    file_path, _ = QFileDialog.getSaveFileName(
                        self,
                        "Save Report",
                        "",
                        "CSV Files (*.csv);;Excel Files (*.xlsx)"
                    )
                    
                    if file_path:
                        if file_path.endswith('.csv'):
                            df = pd.DataFrame(results)
                            df.to_csv(file_path, index=False)
                        else:
                            df = pd.DataFrame(results)
                            df.to_excel(file_path, index=False)
                        
                        # Record in history
                        query = """
                            INSERT INTO report_history (template_id, report_name,
                                                      parameters, generated_by,
                                                      file_path, status)
                            VALUES (%s, %s, %s, %s, %s, 'Success')
                        """
                        self.db.execute_query(
                            query,
                            (
                                self.get_template_id(template_name),
                                template_name,
                                json.dumps(parameters),
                                1,  # TODO: Get current user ID
                                file_path
                            )
                        )
                        
                        QMessageBox.information(self, "Sukses", "Laporan berhasil dibuat!")
                        self.load_report_history()
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal membuat laporan: {str(e)}")

    def save_report(self):
        try:
            template_name = self.template_combo.currentText().split(" (")[0]
            
            # Get parameter values
            parameters = {}
            for i in range(self.parameters_frame.layout().rowCount() - 1):
                label = self.parameters_frame.layout().itemAt(i, QFormLayout.ItemRole.LabelRole).widget()
                widget = self.parameters_frame.layout().itemAt(i, QFormLayout.ItemRole.FieldRole).widget()
                
                if isinstance(widget, QDateEdit):
                    value = widget.date().toPyDate()
                elif isinstance(widget, QSpinBox):
                    value = widget.value()
                else:
                    value = widget.text()
                
                parameters[label.text().replace(":", "").lower()] = value
            
            # Get report name
            report_name, ok = QInputDialog.getText(self, "Save Report", "Enter report name:")
            if ok and report_name:
                query = """
                    INSERT INTO saved_reports (template_id, report_name,
                                             parameters, created_by)
                    VALUES (%s, %s, %s, %s)
                """
                self.db.execute_query(
                    query,
                    (
                        self.get_template_id(template_name),
                        report_name,
                        json.dumps(parameters),
                        1  # TODO: Get current user ID
                    )
                )
                
                QMessageBox.information(self, "Sukses", "Laporan berhasil disimpan!")
                self.load_saved_reports()
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan laporan: {str(e)}")

    def schedule_report(self):
        try:
            template_name = self.template_combo.currentText().split(" (")[0]
            
            # Get parameter values
            parameters = {}
            for i in range(self.parameters_frame.layout().rowCount() - 1):
                label = self.parameters_frame.layout().itemAt(i, QFormLayout.ItemRole.LabelRole).widget()
                widget = self.parameters_frame.layout().itemAt(i, QFormLayout.ItemRole.FieldRole).widget()
                
                if isinstance(widget, QDateEdit):
                    value = widget.date().toPyDate()
                elif isinstance(widget, QSpinBox):
                    value = widget.value()
                else:
                    value = widget.text()
                
                parameters[label.text().replace(":", "").lower()] = value
            
            dialog = ScheduleDialog(self, template_name, parameters)
            if dialog.exec():
                self.load_scheduled_reports()
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menjadwalkan laporan: {str(e)}")

    def load_saved_reports(self):
        try:
            query = """
                SELECT sr.report_name, rt.template_name,
                       e.first_name, e.last_name, sr.created_at
                FROM saved_reports sr
                JOIN report_templates rt ON sr.template_id = rt.template_id
                JOIN employees e ON sr.created_by = e.employee_id
                ORDER BY sr.created_at DESC
            """
            results = self.db.execute_query(query)
            self.update_saved_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat laporan tersimpan: {str(e)}")

    def update_saved_table(self, results):
        self.saved_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.saved_table.setItem(i, 0, QTableWidgetItem(row['report_name']))
            self.saved_table.setItem(i, 1, QTableWidgetItem(row['template_name']))
            self.saved_table.setItem(i, 2, QTableWidgetItem(f"{row['first_name']} {row['last_name']}"))
            self.saved_table.setItem(i, 3, QTableWidgetItem(str(row['created_at'])))

    def load_scheduled_reports(self):
        try:
            query = """
                SELECT sr.schedule_name, rt.template_name,
                       sr.frequency, sr.last_run, sr.next_run,
                       sr.is_active
                FROM scheduled_reports sr
                JOIN report_templates rt ON sr.template_id = rt.template_id
                ORDER BY sr.next_run
            """
            results = self.db.execute_query(query)
            self.update_scheduled_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat laporan terjadwal: {str(e)}")

    def update_scheduled_table(self, results):
        self.scheduled_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.scheduled_table.setItem(i, 0, QTableWidgetItem(row['schedule_name']))
            self.scheduled_table.setItem(i, 1, QTableWidgetItem(row['template_name']))
            self.scheduled_table.setItem(i, 2, QTableWidgetItem(row['frequency']))
            self.scheduled_table.setItem(i, 3, QTableWidgetItem(str(row['last_run'] or '-')))
            self.scheduled_table.setItem(i, 4, QTableWidgetItem(str(row['next_run'] or '-')))
            
            status_item = QTableWidgetItem("Active" if row['is_active'] else "Inactive")
            status_item.setForeground(QColor("green" if row['is_active'] else "red"))
            self.scheduled_table.setItem(i, 5, status_item)

    def load_report_history(self):
        try:
            query = """
                SELECT rh.report_name, rt.template_name,
                       e.first_name, e.last_name, rh.generated_at,
                       rh.status
                FROM report_history rh
                JOIN report_templates rt ON rh.template_id = rt.template_id
                JOIN employees e ON rh.generated_by = e.employee_id
                ORDER BY rh.generated_at DESC
            """
            results = self.db.execute_query(query)
            self.update_history_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat riwayat laporan: {str(e)}")

    def update_history_table(self, results):
        self.history_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.history_table.setItem(i, 0, QTableWidgetItem(row['report_name']))
            self.history_table.setItem(i, 1, QTableWidgetItem(row['template_name']))
            self.history_table.setItem(i, 2, QTableWidgetItem(f"{row['first_name']} {row['last_name']}"))
            self.history_table.setItem(i, 3, QTableWidgetItem(str(row['generated_at'])))
            
            status_item = QTableWidgetItem(row['status'])
            status_item.setForeground(QColor("green" if row['status'] == 'Success' else "red"))
            self.history_table.setItem(i, 4, status_item)

    def get_template_id(self, template_name):
        query = "SELECT template_id FROM report_templates WHERE template_name = %s"
        result = self.db.execute_query(query, (template_name,), fetch_one=True)
        return result['template_id'] if result else None

class ScheduleDialog(QDialog):
    def __init__(self, parent=None, template_name=None, parameters=None):
        super().__init__(parent)
        self.db = Database()
        self.template_name = template_name
        self.parameters = parameters
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Schedule Report")
        self.setModal(True)
        self.setMinimumSize(400, 300)
        layout = QVBoxLayout(self)

        # Form
        form_layout = QFormLayout()
        
        self.schedule_name = QLineEdit()
        form_layout.addRow("Schedule Name:", self.schedule_name)
        
        self.frequency = QComboBox()
        self.frequency.addItems(["Daily", "Weekly", "Monthly", "Quarterly", "Yearly"])
        form_layout.addRow("Frequency:", self.frequency)
        
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate())
        form_layout.addRow("Start Date:", self.start_date)
        
        self.time = QTimeEdit()
        self.time.setTime(QTime(9, 0))  # Default to 9:00 AM
        form_layout.addRow("Time:", self.time)
        
        self.recipients = QTextEdit()
        self.recipients.setMaximumHeight(100)
        self.recipients.setPlaceholderText("Enter email addresses (one per line)")
        form_layout.addRow("Recipients:", self.recipients)
        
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
            # Calculate next run time
            next_run = self.calculate_next_run()
            
            # Get recipients
            recipients = [email.strip() for email in self.recipients.toPlainText().split('\n') if email.strip()]
            
            query = """
                INSERT INTO scheduled_reports (template_id, schedule_name,
                                             frequency, parameters, recipients,
                                             next_run, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            self.db.execute_query(
                query,
                (
                    self.get_template_id(self.template_name),
                    self.schedule_name.text(),
                    self.frequency.currentText(),
                    json.dumps(self.parameters),
                    json.dumps(recipients),
                    next_run,
                    1  # TODO: Get current user ID
                )
            )
            
            QMessageBox.information(self, "Sukses", "Jadwal laporan berhasil disimpan!")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan jadwal: {str(e)}")

    def calculate_next_run(self):
        current_date = QDate.currentDate()
        start_date = self.start_date.date().toPyDate()
        current_time = QTime.currentTime()
        schedule_time = self.time.time()
        
        # If start date is in the past, calculate next occurrence
        if start_date < current_date:
            if self.frequency.currentText() == "Daily":
                next_date = current_date
            elif self.frequency.currentText() == "Weekly":
                next_date = current_date + timedelta(days=(7 - current_date.weekday()))
            elif self.frequency.currentText() == "Monthly":
                next_date = current_date.replace(day=1) + timedelta(days=32)
                next_date = next_date.replace(day=1)
            elif self.frequency.currentText() == "Quarterly":
                next_date = current_date.replace(month=((current_date.month - 1) // 3 + 1) * 3 + 1, day=1)
            else:  # Yearly
                next_date = current_date.replace(month=1, day=1) + timedelta(days=365)
        else:
            next_date = start_date
        
        # If time has passed for today, move to next day
        if current_date == next_date and current_time > schedule_time:
            next_date += timedelta(days=1)
        
        # Combine date and time
        next_run = datetime.combine(next_date, schedule_time.toPyTime())
        return next_run

    def get_template_id(self, template_name):
        query = "SELECT template_id FROM report_templates WHERE template_name = %s"
        result = self.db.execute_query(query, (template_name,), fetch_one=True)
        return result['template_id'] if result else None 