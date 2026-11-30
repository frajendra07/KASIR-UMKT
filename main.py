import os
import sys
from PyQt5.QtWidgets import QApplication

# Daftarkan folder ui/resource agar uic.loadUi() menemukan resource_rc.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(BASE_DIR, "ui", "resource"))

import resource_rc  # Memuat aset ikon Qt Designer
from DB.database_manager import DatabaseManager
from views.login_window import LoginWindow

def main():
    app = QApplication(sys.argv)
    db = DatabaseManager("kasir.db")  # Sesuaikan dengan nama file .db di folder DB/

    login_win = LoginWindow(db)
    login_win.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()