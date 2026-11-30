import os
import sqlite3
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QLineEdit, QMessageBox
from models.user import User
from views.styles import APP_STYLESHEET


class UserDialog(QDialog):
    def __init__(self, db, user: User = None, parent=None):
        super().__init__(parent)
        self.db = db
        self.user = user  # None = Tambah Baru, Objek User = Edit

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ui_path = os.path.join(base_dir, "ui", "modal-user.ui")
        uic.loadUi(ui_path, self)
        self.setStyleSheet(APP_STYLESHEET)

        self.setup_ui()
        self.setup_signals()

    def setup_ui(self):
        # Isi opsi persis sesuai constraint CHECK di SQLite
        self.role_comboBox.clear()
        self.role_comboBox.addItems(["Admin", "Kasir"])

        self.status_comboBox.clear()
        self.status_comboBox.addItems(["Aktif", "Nonaktif"])

        self.id_user_input.setReadOnly(True)
        self.password_input.setEchoMode(QLineEdit.Password)

        if self.user:
            self.setWindowTitle("Edit Akun Pengguna")
            self.id_user_input.setText(self.user.id_user)
            self.nama_lengkap_input.setText(self.user.nama)
            self.username_input.setText(self.user.username)
            self.password_input.setPlaceholderText("Kosongkan jika tidak mengubah password")

            idx_role = self.role_comboBox.findText(self.user.role)
            if idx_role >= 0:
                self.role_comboBox.setCurrentIndex(idx_role)

            idx_status = self.status_comboBox.findText(self.user.status)
            if idx_status >= 0:
                self.status_comboBox.setCurrentIndex(idx_status)
        else:
            self.setWindowTitle("Tambah Pengguna Baru")
            self.id_user_input.setText(self.db.generate_id_user())
            self.password_input.setPlaceholderText("Masukkan password")

    def setup_signals(self):
        self.batal_button.clicked.connect(self.reject)
        self.simpan_button.clicked.connect(self.simpan_data)

    def simpan_data(self):
        id_user = self.id_user_input.text().strip()
        nama = self.nama_lengkap_input.text().strip()
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()
        role = self.role_comboBox.currentText()
        status = self.status_comboBox.currentText()

        if not nama or not username:
            QMessageBox.warning(self, "Validasi Gagal", "Nama lengkap dan username wajib diisi!")
            return

        if not self.user and not password:
            QMessageBox.warning(self, "Validasi Gagal", "Password wajib diisi untuk pengguna baru!")
            return

        data_user = User(
            id_user=id_user,
            username=username,
            password=password,
            role=role,
            nama=nama,
            status=status,
        )

        try:
            if self.user:
                ubah_pw = bool(password)
                self.db.update_user(data_user, ubah_password=ubah_pw)
                QMessageBox.information(self, "Berhasil", "Data pengguna berhasil diperbarui!")
            else:
                self.db.tambah_user(data_user)
                QMessageBox.information(self, "Berhasil", "Pengguna baru berhasil ditambahkan!")
            self.accept()
        except sqlite3.IntegrityError:
            QMessageBox.warning(
                self,
                "Username Sudah Dipakai",
                f"Username '{username}' sudah terdaftar. Gunakan username lain!",
            )
        except Exception as e:
            QMessageBox.critical(self, "Kesalahan Database", f"Gagal menyimpan data pengguna:\n{e}")