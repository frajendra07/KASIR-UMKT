import os
import traceback
from PyQt5 import uic
from PyQt5.QtWidgets import QMainWindow, QMessageBox
from views.admin_window import AdminWindow
from views.kasir_window import KasirWindow


class LoginWindow(QMainWindow):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.active_window = None

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ui_path = os.path.join(base_dir, "ui", "login.ui")
        uic.loadUi(ui_path, self)

        self.setup_signals()

    def setup_signals(self):
        self.LoginButton.clicked.connect(self.handle_login)
        # Memungkinkan login langsung dengan menekan tombol Enter di kolom input
        self.username_input.returnPressed.connect(self.password_input.setFocus)
        self.password_input.returnPressed.connect(self.handle_login)

    def handle_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()

        if not username or not password:
            QMessageBox.warning(self, "Input Kosong", "Username dan password wajib diisi!")
            return

        user = self.db.cek_login(username, password)
        if not user:
            QMessageBox.warning(self, "Login Gagal", "Username atau password salah!")
            self.password_input.clear()
            self.password_input.setFocus()
            return

        if user["status"] != "Aktif":
            QMessageBox.warning(
                self,
                "Akses Ditolak",
                "Akun Anda berstatus Nonaktif. Silakan hubungi Admin!",
            )
            return

        self.buka_jendela_utama(user)

    def buka_jendela_utama(self, user):
        if user["role"] == "Admin":
            self.active_window = AdminWindow(self.db, user)
        else:
            self.active_window = KasirWindow(self.db, user)

        self.active_window.logout_signal.connect(self.kembali_ke_login)
        self.active_window.show()
        self.hide()

    def kembali_ke_login(self):
        self.username_input.clear()
        self.password_input.clear()
        self.show()
        self.username_input.setFocus()

    def buka_jendela_utama(self, user):
        try:
            if user["role"] == "Admin":
                self.active_window = AdminWindow(self.db, user)
            else:
                self.active_window = KasirWindow(self.db, user)

            self.active_window.logout_signal.connect(self.kembali_ke_login)
            self.active_window.show()
            self.hide()
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(
                self,
                "Gagal Membuka Halaman",
                f"Terjadi kesalahan saat memuat antarmuka:\n{e}",
            )