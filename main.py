import sys
from PyQt6.QtWidgets import QApplication
import database as db
from ui.main_window import MainWindow

def main():
    # Initialize the database
    db.init_db()
    
    app = QApplication(sys.argv)
    app.setApplicationName("May")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
