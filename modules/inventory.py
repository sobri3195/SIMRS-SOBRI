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

class InventoryWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.init_ui()
        self.load_stock()
        self.check_stock_alerts()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Tabs
        tabs = QTabWidget()
        
        # Stock Tab
        stock_tab = QWidget()
        stock_layout = QVBoxLayout(stock_tab)
        
        # Search and Filter
        filter_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Cari item...")
        self.search_input.textChanged.connect(self.search_items)
        filter_layout.addWidget(self.search_input)
        
        self.category_filter = QComboBox()
        self.category_filter.addItem("Semua Kategori")
        self.load_categories()
        self.category_filter.currentTextChanged.connect(self.filter_items)
        filter_layout.addWidget(self.category_filter)
        
        stock_layout.addLayout(filter_layout)
        
        # Stock Table
        self.stock_table = QTableWidget()
        self.stock_table.setColumnCount(6)
        self.stock_table.setHorizontalHeaderLabels([
            "Kode",
            "Nama Item",
            "Kategori",
            "Stok",
            "Min. Stok",
            "Status"
        ])
        self.stock_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        stock_layout.addWidget(self.stock_table)
        
        # Buttons
        button_layout = QHBoxLayout()
        new_item_btn = QPushButton("Item Baru")
        new_item_btn.clicked.connect(self.add_item)
        button_layout.addWidget(new_item_btn)
        
        adjust_stock_btn = QPushButton("Sesuaikan Stok")
        adjust_stock_btn.clicked.connect(self.adjust_stock)
        button_layout.addWidget(adjust_stock_btn)
        
        stock_layout.addLayout(button_layout)
        
        # Purchase Orders Tab
        po_tab = QWidget()
        po_layout = QVBoxLayout(po_tab)
        
        # PO Table
        self.po_table = QTableWidget()
        self.po_table.setColumnCount(5)
        self.po_table.setHorizontalHeaderLabels([
            "No. PO",
            "Supplier",
            "Tanggal",
            "Total",
            "Status"
        ])
        self.po_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        po_layout.addWidget(self.po_table)
        
        # PO Buttons
        po_button_layout = QHBoxLayout()
        new_po_btn = QPushButton("PO Baru")
        new_po_btn.clicked.connect(self.create_po)
        po_button_layout.addWidget(new_po_btn)
        
        po_layout.addLayout(po_button_layout)
        
        # Add tabs
        tabs.addTab(stock_tab, "Stok")
        tabs.addTab(po_tab, "Purchase Order")
        
        layout.addWidget(tabs)
        
        # Load data
        self.load_purchase_orders()

    def load_categories(self):
        try:
            query = "SELECT category_name FROM categories ORDER BY category_name"
            results = self.db.execute_query(query)
            for row in results:
                self.category_filter.addItem(row['category_name'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat kategori: {str(e)}")

    def load_stock(self):
        try:
            query = """
                SELECT i.item_code, i.item_name, c.category_name,
                       s.quantity, i.minimum_stock
                FROM items i
                JOIN categories c ON i.category_id = c.category_id
                LEFT JOIN stock s ON i.item_id = s.item_id
                ORDER BY i.item_name
            """
            results = self.db.execute_query(query)
            self.update_stock_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat stok: {str(e)}")

    def update_stock_table(self, results):
        self.stock_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.stock_table.setItem(i, 0, QTableWidgetItem(row['item_code']))
            self.stock_table.setItem(i, 1, QTableWidgetItem(row['item_name']))
            self.stock_table.setItem(i, 2, QTableWidgetItem(row['category_name']))
            self.stock_table.setItem(i, 3, QTableWidgetItem(str(row['quantity'] or 0)))
            self.stock_table.setItem(i, 4, QTableWidgetItem(str(row['minimum_stock'])))
            
            status = "Normal"
            if row['quantity'] is None or row['quantity'] < row['minimum_stock']:
                status = "Stok Rendah"
                self.stock_table.item(i, 5).setForeground(QColor("red"))
            elif row['quantity'] > row['minimum_stock'] * 2:
                status = "Stok Berlebih"
                self.stock_table.item(i, 5).setForeground(QColor("orange"))
            
            self.stock_table.setItem(i, 5, QTableWidgetItem(status))

    def load_purchase_orders(self):
        try:
            query = """
                SELECT po.po_number, s.supplier_name, po.order_date,
                       po.total_amount, po.status
                FROM purchase_orders po
                JOIN suppliers s ON po.supplier_id = s.supplier_id
                ORDER BY po.order_date DESC
            """
            results = self.db.execute_query(query)
            self.update_po_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat PO: {str(e)}")

    def update_po_table(self, results):
        self.po_table.setRowCount(len(results))
        for i, row in enumerate(results):
            self.po_table.setItem(i, 0, QTableWidgetItem(row['po_number']))
            self.po_table.setItem(i, 1, QTableWidgetItem(row['supplier_name']))
            self.po_table.setItem(i, 2, QTableWidgetItem(str(row['order_date'])))
            self.po_table.setItem(i, 3, QTableWidgetItem(f"Rp {row['total_amount']:,.0f}"))
            
            status_item = QTableWidgetItem(row['status'])
            if row['status'] == 'Draft':
                status_item.setForeground(QColor("gray"))
            elif row['status'] == 'Pending':
                status_item.setForeground(QColor("orange"))
            elif row['status'] == 'Approved':
                status_item.setForeground(QColor("blue"))
            elif row['status'] == 'Received':
                status_item.setForeground(QColor("green"))
            elif row['status'] == 'Cancelled':
                status_item.setForeground(QColor("red"))
            
            self.po_table.setItem(i, 4, status_item)

    def search_items(self):
        search_text = self.search_input.text()
        try:
            query = """
                SELECT i.item_code, i.item_name, c.category_name,
                       s.quantity, i.minimum_stock
                FROM items i
                JOIN categories c ON i.category_id = c.category_id
                LEFT JOIN stock s ON i.item_id = s.item_id
                WHERE i.item_code LIKE %s OR i.item_name LIKE %s
                ORDER BY i.item_name
            """
            results = self.db.execute_query(query, (f"%{search_text}%", f"%{search_text}%"))
            self.update_stock_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal mencari item: {str(e)}")

    def filter_items(self):
        category = self.category_filter.currentText()
        if category == "Semua Kategori":
            self.load_stock()
            return
            
        try:
            query = """
                SELECT i.item_code, i.item_name, c.category_name,
                       s.quantity, i.minimum_stock
                FROM items i
                JOIN categories c ON i.category_id = c.category_id
                LEFT JOIN stock s ON i.item_id = s.item_id
                WHERE c.category_name = %s
                ORDER BY i.item_name
            """
            results = self.db.execute_query(query, (category,))
            self.update_stock_table(results)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memfilter item: {str(e)}")

    def check_stock_alerts(self):
        try:
            query = """
                SELECT i.item_name, s.quantity, i.minimum_stock
                FROM items i
                LEFT JOIN stock s ON i.item_id = s.item_id
                WHERE s.quantity IS NULL OR s.quantity < i.minimum_stock
            """
            results = self.db.execute_query(query)
            
            if results:
                alert_dialog = QDialog(self)
                alert_dialog.setWindowTitle("Peringatan Stok")
                alert_dialog.setModal(True)
                layout = QVBoxLayout(alert_dialog)
                
                label = QLabel("Item dengan stok rendah:")
                layout.addWidget(label)
                
                table = QTableWidget()
                table.setColumnCount(3)
                table.setHorizontalHeaderLabels(["Item", "Stok", "Min. Stok"])
                table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
                
                table.setRowCount(len(results))
                for i, row in enumerate(results):
                    table.setItem(i, 0, QTableWidgetItem(row['item_name']))
                    table.setItem(i, 1, QTableWidgetItem(str(row['quantity'] or 0)))
                    table.setItem(i, 2, QTableWidgetItem(str(row['minimum_stock'])))
                
                layout.addWidget(table)
                
                close_btn = QPushButton("Tutup")
                close_btn.clicked.connect(alert_dialog.accept)
                layout.addWidget(close_btn)
                
                alert_dialog.exec()
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memeriksa peringatan stok: {str(e)}")

    def add_item(self):
        dialog = ItemDialog(self)
        if dialog.exec():
            self.load_stock()

    def adjust_stock(self):
        current_row = self.stock_table.currentRow()
        if current_row >= 0:
            item_code = self.stock_table.item(current_row, 0).text()
            dialog = StockAdjustmentDialog(item_code, self)
            if dialog.exec():
                self.load_stock()

    def create_po(self):
        dialog = PurchaseOrderDialog(self)
        if dialog.exec():
            self.load_purchase_orders()

class ItemDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Item Baru")
        self.setModal(True)
        self.setMinimumSize(400, 300)
        layout = QVBoxLayout(self)

        # Form
        form_layout = QFormLayout()
        
        self.item_code = QLineEdit()
        form_layout.addRow("Kode Item:", self.item_code)
        
        self.item_name = QLineEdit()
        form_layout.addRow("Nama Item:", self.item_name)
        
        self.category_combo = QComboBox()
        self.load_categories()
        form_layout.addRow("Kategori:", self.category_combo)
        
        self.unit = QLineEdit()
        form_layout.addRow("Satuan:", self.unit)
        
        self.min_stock = QSpinBox()
        self.min_stock.setRange(0, 1000000)
        form_layout.addRow("Min. Stok:", self.min_stock)
        
        self.max_stock = QSpinBox()
        self.max_stock.setRange(0, 1000000)
        form_layout.addRow("Max. Stok:", self.max_stock)
        
        self.description = QTextEdit()
        self.description.setMaximumHeight(100)
        form_layout.addRow("Deskripsi:", self.description)
        
        layout.addLayout(form_layout)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_item)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_categories(self):
        try:
            query = "SELECT category_name FROM categories ORDER BY category_name"
            results = self.db.execute_query(query)
            for row in results:
                self.category_combo.addItem(row['category_name'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat kategori: {str(e)}")

    def save_item(self):
        try:
            # Get category ID
            query = "SELECT category_id FROM categories WHERE category_name = %s"
            result = self.db.execute_query(query, (self.category_combo.currentText(),), fetch_one=True)
            category_id = result['category_id']
            
            # Insert item
            query = """
                INSERT INTO items (item_code, item_name, category_id, unit,
                                 minimum_stock, maximum_stock, description)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            self.db.execute_query(
                query,
                (
                    self.item_code.text(),
                    self.item_name.text(),
                    category_id,
                    self.unit.text(),
                    self.min_stock.value(),
                    self.max_stock.value(),
                    self.description.toPlainText()
                )
            )
            
            # Initialize stock
            query = """
                INSERT INTO stock (item_id, quantity)
                SELECT item_id, 0
                FROM items
                WHERE item_code = %s
            """
            self.db.execute_query(query, (self.item_code.text(),))
            
            QMessageBox.information(self, "Sukses", "Item berhasil ditambahkan!")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan item: {str(e)}")

class StockAdjustmentDialog(QDialog):
    def __init__(self, item_code, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.item_code = item_code
        self.init_ui()
        self.load_item_info()

    def init_ui(self):
        self.setWindowTitle("Sesuaikan Stok")
        self.setModal(True)
        self.setMinimumSize(400, 200)
        layout = QVBoxLayout(self)

        # Item Info
        info_group = QGroupBox("Informasi Item")
        info_layout = QFormLayout()
        self.item_name = QLabel()
        self.current_stock = QLabel()
        info_layout.addRow("Nama Item:", self.item_name)
        info_layout.addRow("Stok Saat Ini:", self.current_stock)
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        # Adjustment Form
        form_group = QGroupBox("Penyesuaian")
        form_layout = QFormLayout()
        
        self.adjustment_type = QComboBox()
        self.adjustment_type.addItems(["Tambah", "Kurangi"])
        form_layout.addRow("Tipe:", self.adjustment_type)
        
        self.quantity = QSpinBox()
        self.quantity.setRange(1, 1000000)
        form_layout.addRow("Jumlah:", self.quantity)
        
        self.notes = QTextEdit()
        self.notes.setMaximumHeight(100)
        form_layout.addRow("Catatan:", self.notes)
        
        form_group.setLayout(form_layout)
        layout.addWidget(form_group)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_adjustment)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_item_info(self):
        try:
            query = """
                SELECT i.item_name, s.quantity
                FROM items i
                LEFT JOIN stock s ON i.item_id = s.item_id
                WHERE i.item_code = %s
            """
            result = self.db.execute_query(query, (self.item_code,), fetch_one=True)
            if result:
                self.item_name.setText(result['item_name'])
                self.current_stock.setText(str(result['quantity'] or 0))
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat informasi item: {str(e)}")

    def save_adjustment(self):
        try:
            # Get item ID
            query = "SELECT item_id FROM items WHERE item_code = %s"
            result = self.db.execute_query(query, (self.item_code,), fetch_one=True)
            item_id = result['item_id']
            
            # Calculate new quantity
            current_qty = int(self.current_stock.text())
            adjustment_qty = self.quantity.value()
            if self.adjustment_type.currentText() == "Tambah":
                new_qty = current_qty + adjustment_qty
            else:
                new_qty = current_qty - adjustment_qty
            
            if new_qty < 0:
                QMessageBox.warning(self, "Peringatan", "Stok tidak boleh negatif!")
                return
            
            # Update stock
            query = "UPDATE stock SET quantity = %s WHERE item_id = %s"
            self.db.execute_query(query, (new_qty, item_id))
            
            # Record transaction
            query = """
                INSERT INTO stock_transactions (item_id, transaction_type,
                                              quantity, reference_type, notes)
                VALUES (%s, %s, %s, %s, %s)
            """
            self.db.execute_query(
                query,
                (
                    item_id,
                    "Adjustment",
                    adjustment_qty,
                    "Manual",
                    self.notes.toPlainText()
                )
            )
            
            QMessageBox.information(self, "Sukses", "Stok berhasil disesuaikan!")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan penyesuaian: {str(e)}")

class PurchaseOrderDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.init_ui()
        self.load_suppliers()
        self.load_items()

    def init_ui(self):
        self.setWindowTitle("Purchase Order Baru")
        self.setModal(True)
        self.setMinimumSize(800, 600)
        layout = QVBoxLayout(self)

        # PO Info
        info_group = QGroupBox("Informasi PO")
        info_layout = QFormLayout()
        
        self.supplier_combo = QComboBox()
        info_layout.addRow("Supplier:", self.supplier_combo)
        
        self.order_date = QDateEdit()
        self.order_date.setDate(QDate.currentDate())
        info_layout.addRow("Tanggal Order:", self.order_date)
        
        self.expected_date = QDateEdit()
        self.expected_date.setDate(QDate.currentDate().addDays(7))
        info_layout.addRow("Tanggal Diterima:", self.expected_date)
        
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        # Items Table
        items_group = QGroupBox("Item")
        items_layout = QVBoxLayout()
        
        self.items_table = QTableWidget()
        self.items_table.setColumnCount(6)
        self.items_table.setHorizontalHeaderLabels([
            "Item",
            "Harga",
            "Jumlah",
            "Subtotal",
            "Catatan",
            "Aksi"
        ])
        self.items_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        items_layout.addWidget(self.items_table)
        
        # Add Item
        add_item_layout = QHBoxLayout()
        self.item_combo = QComboBox()
        add_item_layout.addWidget(self.item_combo)
        
        self.price_spin = QDoubleSpinBox()
        self.price_spin.setRange(0, 100000000)
        self.price_spin.setPrefix("Rp ")
        add_item_layout.addWidget(self.price_spin)
        
        self.quantity_spin = QSpinBox()
        self.quantity_spin.setRange(1, 1000000)
        add_item_layout.addWidget(self.quantity_spin)
        
        add_item_btn = QPushButton("Tambah")
        add_item_btn.clicked.connect(self.add_item)
        add_item_layout.addWidget(add_item_btn)
        
        items_layout.addLayout(add_item_layout)
        items_group.setLayout(items_layout)
        layout.addWidget(items_group)

        # Summary
        summary_group = QGroupBox("Ringkasan")
        summary_layout = QFormLayout()
        self.total_label = QLabel("Rp 0")
        summary_layout.addRow("Total:", self.total_label)
        summary_group.setLayout(summary_layout)
        layout.addWidget(summary_group)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Simpan")
        save_button.clicked.connect(self.save_po)
        cancel_button = QPushButton("Batal")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_suppliers(self):
        try:
            query = "SELECT supplier_name FROM suppliers ORDER BY supplier_name"
            results = self.db.execute_query(query)
            for row in results:
                self.supplier_combo.addItem(row['supplier_name'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat supplier: {str(e)}")

    def load_items(self):
        try:
            query = "SELECT item_name FROM items ORDER BY item_name"
            results = self.db.execute_query(query)
            for row in results:
                self.item_combo.addItem(row['item_name'])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Gagal memuat item: {str(e)}")

    def add_item(self):
        item_name = self.item_combo.currentText()
        price = self.price_spin.value()
        quantity = self.quantity_spin.value()
        subtotal = price * quantity
        
        row = self.items_table.rowCount()
        self.items_table.insertRow(row)
        self.items_table.setItem(row, 0, QTableWidgetItem(item_name))
        self.items_table.setItem(row, 1, QTableWidgetItem(f"Rp {price:,.0f}"))
        self.items_table.setItem(row, 2, QTableWidgetItem(str(quantity)))
        self.items_table.setItem(row, 3, QTableWidgetItem(f"Rp {subtotal:,.0f}"))
        
        notes = QTextEdit()
        notes.setMaximumHeight(50)
        self.items_table.setCellWidget(row, 4, notes)
        
        delete_btn = QPushButton("Hapus")
        delete_btn.clicked.connect(lambda: self.remove_item(row))
        self.items_table.setCellWidget(row, 5, delete_btn)
        
        self.update_summary()

    def remove_item(self, row):
        self.items_table.removeRow(row)
        self.update_summary()

    def update_summary(self):
        total = 0
        for row in range(self.items_table.rowCount()):
            total += float(self.items_table.item(row, 3).text().replace("Rp ", "").replace(",", ""))
        self.total_label.setText(f"Rp {total:,.0f}")

    def save_po(self):
        try:
            # Start transaction
            self.db.execute_query("START TRANSACTION")
            
            # Get supplier ID
            query = "SELECT supplier_id FROM suppliers WHERE supplier_name = %s"
            result = self.db.execute_query(query, (self.supplier_combo.currentText(),), fetch_one=True)
            supplier_id = result['supplier_id']
            
            # Generate PO number
            po_number = f"PO{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            # Insert PO
            query = """
                INSERT INTO purchase_orders (po_number, supplier_id, order_date,
                                          expected_date, total_amount)
                VALUES (%s, %s, %s, %s, %s)
            """
            total = float(self.total_label.text().replace("Rp ", "").replace(",", ""))
            po_id = self.db.execute_query(
                query,
                (
                    po_number,
                    supplier_id,
                    self.order_date.date().toPyDate(),
                    self.expected_date.date().toPyDate(),
                    total
                ),
                fetch_one=True
            )
            
            # Insert PO items
            query = """
                INSERT INTO po_items (po_id, item_id, quantity, unit_price, subtotal, notes)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            
            for row in range(self.items_table.rowCount()):
                item_name = self.items_table.item(row, 0).text()
                price = float(self.items_table.item(row, 1).text().replace("Rp ", "").replace(",", ""))
                quantity = int(self.items_table.item(row, 2).text())
                subtotal = float(self.items_table.item(row, 3).text().replace("Rp ", "").replace(",", ""))
                notes = self.items_table.cellWidget(row, 4).toPlainText()
                
                # Get item ID
                query_item = "SELECT item_id FROM items WHERE item_name = %s"
                result = self.db.execute_query(query_item, (item_name,), fetch_one=True)
                item_id = result['item_id']
                
                self.db.execute_query(
                    query,
                    (po_id, item_id, quantity, price, subtotal, notes)
                )
            
            # Commit transaction
            self.db.execute_query("COMMIT")
            
            QMessageBox.information(self, "Sukses", "Purchase Order berhasil disimpan!")
            self.accept()
            
        except Exception as e:
            self.db.execute_query("ROLLBACK")
            QMessageBox.critical(self, "Error", f"Gagal menyimpan PO: {str(e)}") 