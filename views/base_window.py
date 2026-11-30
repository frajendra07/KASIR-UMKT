from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QAction, QMainWindow, QMenu, QMessageBox, QPushButton
from views.styles import APP_STYLESHEET


class BaseWindow(QMainWindow):
    logout_signal = pyqtSignal()

    def __init__(self, db, user_data):
        super().__init__()
        self.db = db
        self.user_data = user_data

    def init_common_ui(self):
        """Inisialisasi komponen navbar/sidebar bersama setelah uic.loadUi() dipanggil."""
        self.setStyleSheet(APP_STYLESHEET)

        # 1. Tampilkan nama user yang sedang login di pojok kanan atas
        if hasattr(self, "user_Label"):
            self.user_Label.setText(f"Halo, {self.user_data['nama']}!")

        # 2. Hubungkan tombol lonceng notifikasi
        if hasattr(self, "notifButton"):
            self.notifButton.clicked.connect(self.tampilkan_notifikasi)
            self.perbarui_indikator_notif()

        # 3. Hubungkan tombol KELUAR pada jendela yang tidak memakai objectName 'logout_button' (seperti KasirWindow)
        if not hasattr(self, "logout_button"):
            for btn in self.findChildren(QPushButton):
                if "KELUAR" in btn.text().upper():
                    btn.clicked.connect(self.logout)
                    break

    def logout(self):
        """Menutup jendela aktif dan kembali ke halaman Login."""
        if self.receivers(self.logout_signal) > 0:
            self.logout_signal.emit()
            self.close()
            return

        from views.login_window import LoginWindow

        self.login_window = LoginWindow(self.db)
        self.login_window.show()
        self.close()

    def perbarui_indikator_notif(self):
        """Menandai tombol lonceng jika ada barang dengan stok menipis."""
        stok_krisis = self.db.get_stok_krisis(batas_aman=5)
        if hasattr(self, "notifButton"):
            jumlah = len(stok_krisis)
            if jumlah > 0:
                self.notifButton.setToolTip(f"Peringatan: {jumlah} barang stok menipis!")
                self.notifButton.setStyleSheet(
                    "QPushButton { background-color: #DC2626; border-radius: 6px; padding: 4px; }"
                )
            else:
                self.notifButton.setToolTip("Tidak ada notifikasi baru")
                self.notifButton.setStyleSheet("")

    def tampilkan_notifikasi(self):
        """Menampilkan dropdown daftar barang yang stoknya menipis saat lonceng diklik."""
        stok_krisis = self.db.get_stok_krisis(batas_aman=5)
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 6px;
                font-size: 12px;
            }
            QMenu::item {
                padding: 6px 12px;
                color: #1E293B;
            }
            QMenu::item:selected {
                background-color: #EFF6FF;
                color: #1D4ED8;
            }
        """)

        if not stok_krisis:
            action = QAction("Semua stok barang dalam kondisi aman", self)
            action.setEnabled(False)
            menu.addAction(action)
        else:
            header = QAction(f"Stok Menipis ({len(stok_krisis)} item):", self)
            header.setEnabled(False)
            menu.addAction(header)
            menu.addSeparator()

            for item in stok_krisis:
                teks = f"[{item['kode_barang']}] {item['nama_barang']} — Sisa: {item['stok']}"
                menu.addAction(QAction(teks, self))

        # Munculkan menu tepat di bawah tombol lonceng
        posisi = self.notifButton.mapToGlobal(self.notifButton.rect().bottomLeft())
        menu.exec_(posisi)

    def handle_logout(self):
        konfirmasi = QMessageBox.question(
            self,
            "Konfirmasi Keluar",
            "Apakah Anda yakin ingin keluar dari sesi ini?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if konfirmasi == QMessageBox.Yes:
            self.logout_signal.emit()
            self.close()