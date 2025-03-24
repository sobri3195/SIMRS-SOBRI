import sys
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                            QPushButton, QLabel, QStackedWidget, QMessageBox,
                            QHBoxLayout)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon

# Import modules
from modules.front_office.antrean import AntreanWidget
from modules.front_office.pendaftaran import PendaftaranWidget
from modules.front_office.rawat_jalan import RawatJalanWidget

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SIMRS SOBRI")
        self.setGeometry(100, 100, 1200, 800)
        self.init_ui()

    def init_ui(self):
        # Create central widget and main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # Create menu layout
        menu_layout = QVBoxLayout()
        menu_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Create menu buttons
        front_office_btn = QPushButton("Front Office")
        front_office_btn.clicked.connect(lambda: self.show_menu("front_office"))
        menu_layout.addWidget(front_office_btn)

        back_office_btn = QPushButton("Back Office")
        back_office_btn.clicked.connect(lambda: self.show_menu("back_office"))
        menu_layout.addWidget(back_office_btn)

        pelayanan1_btn = QPushButton("Pelayanan 1")
        pelayanan1_btn.clicked.connect(lambda: self.show_menu("pelayanan1"))
        menu_layout.addWidget(pelayanan1_btn)

        pelayanan2_btn = QPushButton("Pelayanan 2")
        pelayanan2_btn.clicked.connect(lambda: self.show_menu("pelayanan2"))
        menu_layout.addWidget(pelayanan2_btn)

        info_btn = QPushButton("Informasi")
        info_btn.clicked.connect(lambda: self.show_menu("info"))
        menu_layout.addWidget(info_btn)

        # Add menu layout to main layout
        main_layout.addLayout(menu_layout)

        # Create stacked widget for content
        self.content_stack = QStackedWidget()
        main_layout.addWidget(self.content_stack)

        # Initialize module widgets
        self.antrean_widget = AntreanWidget()
        self.pendaftaran_widget = PendaftaranWidget()
        self.rawat_jalan_widget = RawatJalanWidget()

        # Add widgets to stack
        self.content_stack.addWidget(self.antrean_widget)
        self.content_stack.addWidget(self.pendaftaran_widget)
        self.content_stack.addWidget(self.rawat_jalan_widget)

        # Create submenu layouts
        self.front_office_menu = QWidget()
        front_office_layout = QVBoxLayout(self.front_office_menu)
        
        antrean_btn = QPushButton("Antrean")
        antrean_btn.clicked.connect(lambda: self.show_module(self.antrean_widget))
        front_office_layout.addWidget(antrean_btn)
        
        pendaftaran_btn = QPushButton("Pendaftaran")
        pendaftaran_btn.clicked.connect(lambda: self.show_module(self.pendaftaran_widget))
        front_office_layout.addWidget(pendaftaran_btn)
        
        rawat_jalan_btn = QPushButton("Rawat Jalan")
        rawat_jalan_btn.clicked.connect(lambda: self.show_module(self.rawat_jalan_widget))
        front_office_layout.addWidget(rawat_jalan_btn)
        
        back_btn = QPushButton("Kembali")
        back_btn.clicked.connect(self.show_main_menu)
        front_office_layout.addWidget(back_btn)
        
        self.content_stack.addWidget(self.front_office_menu)

    def show_menu(self, menu_type):
        if menu_type == "front_office":
            self.content_stack.setCurrentWidget(self.front_office_menu)
        # TODO: Add other menu types

    def show_main_menu(self):
        self.content_stack.setCurrentIndex(0)

    def show_module(self, module_widget):
        self.content_stack.setCurrentWidget(module_widget)

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    main() 