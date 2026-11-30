import os
import sqlite3
from PyQt5 import uic
from PyQt5.QtGui import QIntValidator
from PyQt5.QtWidgets import QDialog, QInputDialog, QMessageBox
from models.barang import Barang
from views.styles import APP_STYLESHEET
from views.barcode_scanner_dialog import BarcodeScannerDialog


class InventoryDialog(QDialog):
    def __init__(self, db, barang: Barang = None, parent=None):
        super().__init__(parent)
        self.db = db
        self.barang = barang  # None = Mode Tambah, Objek Barang = Mode Edit

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ui_path = os.path.join(base_dir, "ui", "modal-inventory.ui")
        uic.loadUi(ui_path, self)
        self.setStyleSheet(APP_STYLESHEET)

        self.setup_ui()
        self.setup_signals()

    def setup_ui(self):
        self.muat_daftar_kategori()

        validator_angka = QIntValidator(0, 999999999, self)
        self.harga_modal_input.setValidator(validator_angka)
        self.harga_jual_input.setValidator(validator_angka)
        self.stok_input.setValidator(validator_angka)
        self.diskon_barang_input.setValidator(validator_angka)

        if self.barang:
            self.setWindowTitle("Edit Barang")
            self.kode_barang_input.setText(self.barang.kode_barang)
            self.kode_barang_input.setReadOnly(True)
            self.generate_kode_button.setEnabled(False)

            self.nama_barang_input.setText(self.barang.nama_barang)
            index_kat = self.kategori_comboBox.findText(self.barang.kategori)
            if index_kat >= 0:
                self.kategori_comboBox.setCurrentIndex(index_kat)

            self.harga_modal_input.setText(str(self.barang.harga_modal))
            self.harga_jual_input.setText(str(self.barang.harga_jual))
            self.stok_input.setText(str(self.barang.stok))
            self.diskon_barang_input.setText(str(self.barang.diskon))
        else:
            self.setWindowTitle("Tambah Barang Baru")
            self.kode_barang_input.clear()
            self.kode_barang_input.setReadOnly(False)
            self.kode_barang_input.setPlaceholderText("Scan barcode atau ketik kode...")
            self.generate_kode_button.setEnabled(True)

    def setup_signals(self):
        # Ubah fungsi tombol ikon di sebelah kode_barang_input menjadi Scan Barcode
        self.generate_kode_button.clicked.connect(self.buka_scanner_barcode)
        self.batal_button.clicked.connect(self.reject)
        self.simpan_button.clicked.connect(self.simpan_data)
        self.kategori_comboBox.currentTextChanged.connect(self.cek_pilihan_kategori)

    def buka_scanner_barcode(self):
        dialog = BarcodeScannerDialog(parent=self, mode_berkelanjutan=False)
        dialog.barcode_terdeteksi.connect(self.isi_kode_dari_scan)
        dialog.exec_()

    def isi_kode_dari_scan(self, kode_barcode: str):
        kode_bersih = kode_barcode.strip()
        self.kode_barang_input.setText(kode_bersih)

        # Cegah duplikasi jika barcode sudah terdaftar di database
        barang_ada = self.db.get_barang_by_kode(kode_bersih)
        if barang_ada:
            QMessageBox.warning(
                self,
                "Barcode Sudah Terdaftar",
                f"Kode '{kode_bersih}' sudah digunakan oleh produk '{barang_ada.nama_barang}'.",
            )
            self.kode_barang_input.selectAll()
            self.kode_barang_input.setFocus()
            return

        # Pindahkan kursor otomatis ke kolom Nama Produk
        self.nama_barang_input.setFocus()

    def muat_daftar_kategori(self, pilih_teks=None):
        self.kategori_comboBox.blockSignals(True)
        self.kategori_comboBox.clear()
        self.kategori_comboBox.addItems(self.db.get_all_kategori())
        self.kategori_comboBox.addItem("+ Tambah Kategori Baru...")
        if pilih_teks:
            idx = self.kategori_comboBox.findText(pilih_teks)
            if idx >= 0:
                self.kategori_comboBox.setCurrentIndex(idx)
        self.kategori_comboBox.blockSignals(False)

    def cek_pilihan_kategori(self, teks):
        if teks == "+ Tambah Kategori Baru...":
            nama_baru, ok = QInputDialog.getText(
                self, "Kategori Baru", "Masukkan nama kategori baru:"
            )
            if ok and nama_baru.strip():
                kategori_tersimpan = self.db.tambah_kategori(nama_baru)
                self.muat_daftar_kategori(pilih_teks=kategori_tersimpan)
            else:
                self.muat_daftar_kategori()

    def simpan_data(self):
        kode = self.kode_barang_input.text().strip()
        nama = self.nama_barang_input.text().strip()
        kategori = self.kategori_comboBox.currentText()

        if not kode or not nama or not kategori:
            QMessageBox.warning(self, "Validasi Gagal", "Kode, Nama Produk, dan Kategori wajib diisi!")
            return

        harga_modal = int(self.harga_modal_input.text() or 0)
        harga_jual = int(self.harga_jual_input.text() or 0)
        stok = int(self.stok_input.text() or 0)
        diskon = int(self.diskon_barang_input.text() or 0)

        data_barang = Barang(
            kode_barang=kode,
            nama_barang=nama,
            kategori=kategori,
            harga_modal=harga_modal,
            harga_jual=harga_jual,
            diskon=diskon,
            stok=stok,
        )

        try:
            if self.barang:
                self.db.update_barang(data_barang)
                QMessageBox.information(self, "Berhasil", "Data barang berhasil diperbarui!")
            else:
                self.db.tambah_barang(data_barang)
                QMessageBox.information(self, "Berhasil", "Barang baru berhasil ditambahkan!")
            self.accept()
        except sqlite3.IntegrityError:
            QMessageBox.warning(
                self,
                "Kode Duplikat",
                f"Kode barang '{kode}' sudah terdaftar. Gunakan kode lain!",
            )
        except Exception as e:
            QMessageBox.critical(self, "Kesalahan Database", f"Gagal menyimpan data:\n{e}")