import os
import sqlite3
import traceback
import csv
from PyQt5 import uic
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QListWidgetItem
)
from views.base_window import BaseWindow
from views.inventory_dialog import InventoryDialog
from views.kasir_mixin import KasirMixin
from views.detail_transaksi_dialog import DetailTransaksiDialog
from views.user_dialog import UserDialog
from views.dashboard_chart import GrafikMetodeBayarWidget, GrafikTrenPenjualanWidget
from views.styles import terapkan_gaya_tombol


class AdminWindow(BaseWindow, KasirMixin):
    def __init__(self, db, user_data):
        super().__init__(db, user_data)
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ui_path = os.path.join(base_dir, "ui", "dashboard.ui")
        uic.loadUi(ui_path, self)

        self.init_common_ui()
        self.setup_inventory()
        self.setup_kasir()
        self.setup_penjualan()
        self.setup_user()
        self.setup_setting()
        self.setup_dashboard()
        
        self.setup_navigasi_sidebar()

    def setup_navigasi_sidebar(self):
        daftar_menu = [
            ("dashboard_button", "page_dashboard", "DASHBOARD"),
            ("kasir_button", "page_kasir", "KASIR"),
            ("inventory_button", "page_inventory", "INVENTORY"),
            ("penjualan_button", "page_penjualan", "PENJUALAN"),
            ("user_button", "page_user", "USER"),
            ("pengaturan_button", "page_setting", "PENGATURAN"),
        ]

        for nama_tombol, nama_halaman, judul in daftar_menu:
            if hasattr(self, nama_tombol) and hasattr(self, nama_halaman):
                tombol = getattr(self, nama_tombol)
                halaman = getattr(self, nama_halaman)
                tombol.clicked.connect(
                    lambda checked=False, h=halaman, j=judul: self.pindah_halaman(h, j)
                )

        if hasattr(self, "page_dashboard"):
            self.pindah_halaman(self.page_dashboard, "DASHBOARD")

    def pindah_halaman(self, halaman_widget, judul):
        if hasattr(self, "Main_Page"):
            self.Main_Page.setCurrentWidget(halaman_widget)
        if hasattr(self, "main_Label"):
            self.main_Label.setText(judul)

        if halaman_widget == getattr(self, "page_inventory", None):
            self.load_data_inventory()
        
        elif halaman_widget == getattr(self, "page_kasir", None):
            self.id_input.setText(self.db.generate_id_transaksi())
        
        elif halaman_widget == getattr(self, "page_penjualan", None):
            self.load_data_penjualan()
            
        elif halaman_widget == getattr(self, "page_user", None):
            self.load_data_user()
            
        elif halaman_widget == getattr(self, "page_setting", None):
            self.load_data_setting()
            
        if halaman_widget == getattr(self, "page_dashboard", None):
            self.load_data_dashboard()
        elif halaman_widget == getattr(self, "page_inventory", None):
            self.load_data_inventory()

    # ==========================================
    # MANAJEMEN HALAMAN INVENTORY
    # ==========================================
    def setup_inventory(self):
        kolom = [
            "No",
            "Kode Barang",
            "Produk",
            "Kategori",
            "Harga Modal",
            "Harga Jual",
            "Stok",
            "Aksi",
        ]
        self.inventory_widget.setColumnCount(len(kolom))
        self.inventory_widget.setHorizontalHeaderLabels(kolom)
        self.inventory_widget.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.inventory_widget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.inventory_widget.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.inventory_widget.verticalHeader().setVisible(False)
        self.inventory_widget.setEditTriggers(self.inventory_widget.NoEditTriggers)

        self.add_goods_button.clicked.connect(self.buka_modal_tambah_barang)
        self.goods_search_button.clicked.connect(self.cari_barang)
        self.goods_search_input.textChanged.connect(self.cari_barang)

        self.load_data_inventory()

    def cari_barang(self):
        keyword = self.goods_search_input.text().strip()
        self.load_data_inventory(keyword)

    def load_data_inventory(self, keyword=""):
        daftar_barang = self.db.get_all_barang(keyword)
        self.inventory_widget.setRowCount(0)

        jumlah_krisis = 0

        for row_idx, brg in enumerate(daftar_barang):
            self.inventory_widget.insertRow(row_idx)
            self.inventory_widget.setRowHeight(row_idx, 38)

            items = [
                QTableWidgetItem(str(row_idx + 1)),
                QTableWidgetItem(brg.kode_barang),
                QTableWidgetItem(brg.nama_barang),
                QTableWidgetItem(brg.kategori),
                QTableWidgetItem(f"Rp {brg.harga_modal:,}".replace(",", ".")),
                QTableWidgetItem(f"Rp {brg.harga_jual:,}".replace(",", ".")),
                QTableWidgetItem(str(brg.stok)),
            ]

            for col_idx, item in enumerate(items):
                if col_idx in (0, 1, 3, 6):
                    item.setTextAlignment(Qt.AlignCenter)
                elif col_idx in (4, 5):
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

                if brg.is_stok_krisis(5):
                    item.setForeground(QColor("#DC2626"))

                self.inventory_widget.setItem(row_idx, col_idx, item)

            if brg.is_stok_krisis(5):
                jumlah_krisis += 1

            aksi_widget = QWidget()
            aksi_layout = QHBoxLayout(aksi_widget)
            aksi_layout.setContentsMargins(4, 2, 4, 2)
            aksi_layout.setSpacing(6)

            btn_edit = QPushButton("Edit")
            terapkan_gaya_tombol(btn_edit, "edit")
            btn_edit.clicked.connect(
                lambda checked=False, kode=brg.kode_barang: self.buka_modal_edit_barang(kode)
            )

            btn_hapus = QPushButton("Hapus")
            terapkan_gaya_tombol(btn_hapus, "delete")
            btn_hapus.clicked.connect(
                lambda checked=False, kode=brg.kode_barang, nama=brg.nama_barang: self.hapus_barang(kode, nama)
            )

            aksi_layout.addWidget(btn_edit)
            aksi_layout.addWidget(btn_hapus)
            self.inventory_widget.setCellWidget(row_idx, 7, aksi_widget)

        self.total_item_value_label.setText(str(len(daftar_barang)))
        self.stock_crisis_value_label.setText(str(jumlah_krisis))
        self.perbarui_indikator_notif()

    def buka_modal_tambah_barang(self):
        try:
            dialog = InventoryDialog(self.db, barang=None, parent=self)
            if dialog.exec_():
                self.load_data_inventory(self.goods_search_input.text().strip())
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(self, "Error Modal", f"Gagal membuka form tambah barang:\n{e}")

    def buka_modal_edit_barang(self, kode_barang):
        try:
            barang = self.db.get_barang_by_kode(kode_barang)
            if barang:
                dialog = InventoryDialog(self.db, barang=barang, parent=self)
                if dialog.exec_():
                    self.load_data_inventory(self.goods_search_input.text().strip())
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(self, "Error Modal", f"Gagal membuka form edit barang:\n{e}")

    def hapus_barang(self, kode_barang, nama_barang):
        konfirmasi = QMessageBox.question(
            self,
            "Hapus Barang",
            f"Yakin ingin menghapus '{nama_barang}' ({kode_barang})?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if konfirmasi == QMessageBox.Yes:
            try:
                self.db.hapus_barang(kode_barang)
                self.load_data_inventory(self.goods_search_input.text().strip())
            except sqlite3.IntegrityError:
                QMessageBox.warning(
                    self,
                    "Tidak Dapat Dihapus",
                    "Barang ini sudah pernah tercatat dalam transaksi penjualan sehingga tidak boleh dihapus.",
                )
        
            # ==========================================
    # MANAJEMEN HALAMAN PENJUALAN & LAPORAN
    # ==========================================
    def setup_penjualan(self):
        kolom = [
            "No",
            "No. Struk",
            "Tanggal & Waktu",
            "Kasir",
            "Metode",
            "Total Akhir",
            "Aksi",
        ]
        self.riwayat_transaksi_table.setColumnCount(len(kolom))
        self.riwayat_transaksi_table.setHorizontalHeaderLabels(kolom)
        self.riwayat_transaksi_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.riwayat_transaksi_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.riwayat_transaksi_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.riwayat_transaksi_table.verticalHeader().setVisible(False)
        self.riwayat_transaksi_table.setEditTriggers(self.riwayat_transaksi_table.NoEditTriggers)

        # Atur rentang tanggal default: awal bulan ini s/d hari ini
        hari_ini = QDate.currentDate()
        awal_bulan = QDate(hari_ini.year(), hari_ini.month(), 1)

        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.start_date_edit.setDate(awal_bulan)

        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.end_date_edit.setDate(hari_ini)

        # Hubungkan sinyal filter & tombol laporan
        self.start_date_edit.dateChanged.connect(self.load_data_penjualan)
        self.end_date_edit.dateChanged.connect(self.load_data_penjualan)
        self.search_struk_button.clicked.connect(self.load_data_penjualan)
        self.search_struk_input.textChanged.connect(self.load_data_penjualan)
        self.export_excel_button.clicked.connect(self.export_laporan_csv)
        self.print_report_button.clicked.connect(self.cetak_laporan_penjualan)

        self.load_data_penjualan()

    def load_data_penjualan(self):
        tgl_mulai = self.start_date_edit.date().toString("yyyy-MM-dd")
        tgl_akhir = self.end_date_edit.date().toString("yyyy-MM-dd")
        keyword = self.search_struk_input.text().strip()

        daftar_trx = self.db.get_riwayat_transaksi(tgl_mulai, tgl_akhir, keyword)
        self.riwayat_transaksi_table.setRowCount(0)

        total_pendapatan = 0
        total_barang = 0

        for idx, trx in enumerate(daftar_trx):
            self.riwayat_transaksi_table.insertRow(idx)
            self.riwayat_transaksi_table.setRowHeight(idx, 38)

            total_pendapatan += trx["total_akhir"]
            total_barang += trx["total_item"]

            sel_no = QTableWidgetItem(str(idx + 1))
            sel_id = QTableWidgetItem(trx["id_transaksi"])
            sel_tgl = QTableWidgetItem(trx["tanggal_waktu"])
            sel_kasir = QTableWidgetItem(trx["nama_kasir"])
            sel_metode = QTableWidgetItem(trx["metode_bayar"])
            sel_total = QTableWidgetItem(f"Rp {trx['total_akhir']:,}".replace(",", "."))

            sel_no.setTextAlignment(Qt.AlignCenter)
            sel_id.setTextAlignment(Qt.AlignCenter)
            sel_tgl.setTextAlignment(Qt.AlignCenter)
            sel_metode.setTextAlignment(Qt.AlignCenter)
            sel_total.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            self.riwayat_transaksi_table.setItem(idx, 0, sel_no)
            self.riwayat_transaksi_table.setItem(idx, 1, sel_id)
            self.riwayat_transaksi_table.setItem(idx, 2, sel_tgl)
            self.riwayat_transaksi_table.setItem(idx, 3, sel_kasir)
            self.riwayat_transaksi_table.setItem(idx, 4, sel_metode)
            self.riwayat_transaksi_table.setItem(idx, 5, sel_total)

            # Tombol Detail Transaksi
            aksi_widget = QWidget()
            aksi_layout = QHBoxLayout(aksi_widget)
            aksi_layout.setContentsMargins(4, 2, 4, 2)

            btn_detail = QPushButton("Detail")
            terapkan_gaya_tombol(btn_detail, "detail")  
            btn_detail.clicked.connect(
                lambda checked=False, kode=trx["id_transaksi"]: self.buka_detail_transaksi(kode)
            )
            aksi_layout.addWidget(btn_detail)
            self.riwayat_transaksi_table.setCellWidget(idx, 6, aksi_widget)

        # Perbarui 3 kartu statistik di bagian bawah
        self.barang_terjual_value_label.setText(str(total_barang))
        self.total_pendapatan_value_label.setText(f"Rp {total_pendapatan:,}".replace(",", "."))
        self.total_transaksi_value_label.setText(str(len(daftar_trx)))

    def buka_detail_transaksi(self, id_transaksi: str):
        dialog = DetailTransaksiDialog(self.db, id_transaksi, parent=self)
        dialog.exec_()

    def export_laporan_csv(self):
        tgl_mulai = self.start_date_edit.date().toString("yyyy-MM-dd")
        tgl_akhir = self.end_date_edit.date().toString("yyyy-MM-dd")
        keyword = self.search_struk_input.text().strip()
        daftar_trx = self.db.get_riwayat_transaksi(tgl_mulai, tgl_akhir, keyword)

        if not daftar_trx:
            QMessageBox.information(self, "Data Kosong", "Tidak ada transaksi pada periode ini untuk diekspor.")
            return

        nama_default = f"Laporan_Penjualan_{tgl_mulai}_sd_{tgl_akhir}.csv"
        path_simpan, _ = QFileDialog.getSaveFileName(
            self, "Simpan Laporan Excel (CSV)", nama_default, "CSV Files (*.csv)"
        )
        if not path_simpan:
            return

        with open(path_simpan, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(
                ["No. Struk", "Tanggal & Waktu", "Kasir", "Metode Bayar", "No. Referensi", "Subtotal", "Diskon", "Total Akhir"]
            )
            for trx in daftar_trx:
                writer.writerow(
                    [
                        trx["id_transaksi"],
                        trx["tanggal_waktu"],
                        trx["nama_kasir"],
                        trx["metode_bayar"],
                        trx["no_referensi"],
                        trx["subtotal"],
                        trx["diskon"],
                        trx["total_akhir"],
                    ]
                )

        QMessageBox.information(self, "Ekspor Berhasil", f"Laporan berhasil disimpan ke:\n{path_simpan}")

    def cetak_laporan_penjualan(self):
        tgl_mulai = self.start_date_edit.date().toString("yyyy-MM-dd")
        tgl_akhir = self.end_date_edit.date().toString("yyyy-MM-dd")
        keyword = self.search_struk_input.text().strip()
        daftar_trx = self.db.get_riwayat_transaksi(tgl_mulai, tgl_akhir, keyword)

        total_omzet = sum(t["total_akhir"] for t in daftar_trx)
        total_item = sum(t["total_item"] for t in daftar_trx)

        garis = "=" * 62
        baris = [
            garis,
            "                 LAPORAN PENJUALAN TOKO                 ",
            f"Periode : {tgl_mulai} s/d {tgl_akhir}",
            garis,
            f"{'No. Struk':<18} {'Tanggal':<17} {'Metode':<8} {'Total':>15}",
            "-" * 62,
        ]
        for t in daftar_trx:
            total_str = f"Rp {t['total_akhir']:,}".replace(",", ".")
            baris.append(
                f"{t['id_transaksi']:<18} {t['tanggal_waktu'][:16]:<17} {t['metode_bayar']:<8} {total_str:>15}"
            )
        baris.extend(
            [
                "-" * 62,
                f"Total Transaksi  : {len(daftar_trx)}",
                f"Barang Terjual   : {total_item} item",
                f"Total Pendapatan : Rp {total_omzet:,}".replace(",", "."),
                garis,
            ]
        )

        dialog = QDialog(self)
        dialog.setWindowTitle("Pratinjau Laporan Penjualan")
        dialog.resize(540, 480)
        layout = QVBoxLayout(dialog)

        viewer = QTextEdit()
        viewer.setReadOnly(True)
        viewer.setFont(QFont("Consolas", 10))
        viewer.setText("\n".join(baris))
        layout.addWidget(viewer)

        btn_tutup = QPushButton("Tutup")
        btn_tutup.clicked.connect(dialog.accept)
        layout.addWidget(btn_tutup)
        dialog.exec_()
        
    # ==========================================
    # MANAJEMEN HALAMAN USER
    # ==========================================
    def setup_user(self):
        kolom = ["No", "ID User", "Nama Lengkap", "Username", "Role", "Status", "Aksi"]
        self.user_table.setColumnCount(len(kolom))
        self.user_table.setHorizontalHeaderLabels(kolom)
        self.user_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.user_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.user_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.user_table.verticalHeader().setVisible(False)
        self.user_table.setEditTriggers(self.user_table.NoEditTriggers)

        self.add_user_button.clicked.connect(self.buka_modal_tambah_user)
        self.search_user_button.clicked.connect(self.cari_user)
        self.search_user_input.textChanged.connect(self.cari_user)

        self.load_data_user()

    def cari_user(self):
        keyword = self.search_user_input.text().strip()
        self.load_data_user(keyword)

    def load_data_user(self, keyword: str = ""):
        daftar_user = self.db.get_all_users(keyword)
        self.user_table.setRowCount(0)

        jumlah_aktif = 0
        jumlah_nonaktif = 0

        for idx, usr in enumerate(daftar_user):
            self.user_table.insertRow(idx)
            self.user_table.setRowHeight(idx, 38)

            if usr.is_aktif():
                jumlah_aktif += 1
            else:
                jumlah_nonaktif += 1

            sel_no = QTableWidgetItem(str(idx + 1))
            sel_id = QTableWidgetItem(usr.id_user)
            sel_nama = QTableWidgetItem(usr.nama)
            sel_username = QTableWidgetItem(usr.username)
            sel_role = QTableWidgetItem(usr.role)
            sel_status = QTableWidgetItem(usr.status)

            sel_no.setTextAlignment(Qt.AlignCenter)
            sel_id.setTextAlignment(Qt.AlignCenter)
            sel_role.setTextAlignment(Qt.AlignCenter)
            sel_status.setTextAlignment(Qt.AlignCenter)

            if usr.is_aktif():
                sel_status.setForeground(QColor("#16A34A"))
            else:
                sel_status.setForeground(QColor("#DC2626"))

            self.user_table.setItem(idx, 0, sel_no)
            self.user_table.setItem(idx, 1, sel_id)
            self.user_table.setItem(idx, 2, sel_nama)
            self.user_table.setItem(idx, 3, sel_username)
            self.user_table.setItem(idx, 4, sel_role)
            self.user_table.setItem(idx, 5, sel_status)

            # Tombol Edit & Hapus
            aksi_widget = QWidget()
            aksi_layout = QHBoxLayout(aksi_widget)
            aksi_layout.setContentsMargins(4, 2, 4, 2)
            aksi_layout.setSpacing(6)

            btn_edit = QPushButton("Edit")
            terapkan_gaya_tombol(btn_edit, "edit")  # <-- Ganti setStyleSheet lama dengan ini
            btn_edit.clicked.connect(
                lambda checked=False, uid=usr.id_user: self.buka_modal_edit_user(uid)
            )

            btn_hapus = QPushButton("Hapus")
            terapkan_gaya_tombol(btn_hapus, "delete")  # <-- Ganti setStyleSheet lama dengan ini
            btn_hapus.clicked.connect(
                lambda checked=False, uid=usr.id_user, nama=usr.nama: self.hapus_user(uid, nama)
            )

            aksi_layout.addWidget(btn_edit)
            aksi_layout.addWidget(btn_hapus)
            self.user_table.setCellWidget(idx, 6, aksi_widget)

        # Perbarui label ringkasan di bawah tabel
        self.total_user_value_label.setText(str(len(daftar_user)))
        self.active_user_value_label.setText(str(jumlah_aktif))
        self.inactive_user_value_label.setText(str(jumlah_nonaktif))

    def buka_modal_tambah_user(self):
        dialog = UserDialog(self.db, user=None, parent=self)
        if dialog.exec_():
            self.load_data_user(self.search_user_input.text().strip())

    def buka_modal_edit_user(self, id_user: str):
        usr = self.db.get_user_by_id(id_user)
        if usr:
            dialog = UserDialog(self.db, user=usr, parent=self)
            if dialog.exec_():
                self.load_data_user(self.search_user_input.text().strip())

    def hapus_user(self, id_user: str, nama: str):
        # Cegah Admin menghapus akunnya sendiri yang sedang login
        if id_user == self.user_data.get("id_user"):
            QMessageBox.warning(
                self, "Aksi Ditolak", "Anda tidak dapat menghapus akun yang sedang digunakan login!"
            )
            return

        konfirmasi = QMessageBox.question(
            self,
            "Hapus Pengguna",
            f"Yakin ingin menghapus akun '{nama}' ({id_user})?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if konfirmasi == QMessageBox.Yes:
            try:
                self.db.hapus_user(id_user)
                self.load_data_user(self.search_user_input.text().strip())
            except sqlite3.IntegrityError:
                QMessageBox.warning(
                    self,
                    "Tidak Dapat Dihapus",
                    "Akun ini sudah memiliki riwayat transaksi. Ubah statusnya menjadi 'Nonaktif' melalui tombol Edit.",
                )
                
    # ==========================================
    # MANAJEMEN HALAMAN PENGATURAN
    # ==========================================
    def setup_setting(self):
        self.database_path_input.setReadOnly(True)
        self.save_setting_button.clicked.connect(self.simpan_pengaturan)
        self.load_data_setting()

    def load_data_setting(self):
        data = self.db.get_pengaturan()
        self.nama_toko_input.setText(data.get("nama_toko", "KASIR UMKT"))
        self.alamat_toko_input.setText(data.get("alamat", "-"))
        self.telepon_toko_input.setText(data.get("telepon", "-"))
        self.footer_struk_input.setPlainText(
            data.get("footer_struk", "Terima kasih telah berbelanja!")
        )
        self.printer_model_input.setText(data.get("model_printer", "Default Printer"))

        db_path = getattr(self.db, "db_path", "")
        if db_path:
            self.database_path_input.setText(os.path.abspath(db_path))

    def simpan_pengaturan(self):
        nama_toko = self.nama_toko_input.text().strip()
        alamat = self.alamat_toko_input.text().strip()
        telepon = self.telepon_toko_input.text().strip()
        footer_struk = self.footer_struk_input.toPlainText().strip()
        model_printer = self.printer_model_input.text().strip()

        if not nama_toko:
            QMessageBox.warning(self, "Validasi Gagal", "Nama toko tidak boleh kosong!")
            self.nama_toko_input.setFocus()
            return

        try:
            self.db.simpan_pengaturan(
                nama_toko=nama_toko,
                alamat=alamat,
                telepon=telepon,
                footer_struk=footer_struk,
                model_printer=model_printer,
            )
            QMessageBox.information(
                self, "Berhasil", "Pengaturan toko dan struk berhasil disimpan!"
            )
        except Exception as e:
            QMessageBox.critical(
                self, "Kesalahan Database", f"Gagal menyimpan pengaturan:\n{e}"
            )
    # ==========================================
    # MANAJEMEN HALAMAN DASHBOARD
    # ==========================================
    def setup_dashboard(self):
        # Siapkan tabel Transaksi Terakhir
        kolom = ["No. Struk", "Waktu", "Kasir", "Metode", "Total"]
        self.last_transaction_view.setColumnCount(len(kolom))
        self.last_transaction_view.setHorizontalHeaderLabels(kolom)
        self.last_transaction_view.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.last_transaction_view.verticalHeader().setVisible(False)
        self.last_transaction_view.setEditTriggers(self.last_transaction_view.NoEditTriggers)

        # Pasang widget grafik tren penjualan ke dalam sale_trend_graph
        if self.sale_trend_graph.layout() is None:
            layout_tren = QVBoxLayout(self.sale_trend_graph)
            layout_tren.setContentsMargins(0, 0, 0, 0)
        self.chart_tren_penjualan = GrafikTrenPenjualanWidget(self.sale_trend_graph)
        self.sale_trend_graph.layout().addWidget(self.chart_tren_penjualan)

        # Pasang widget proporsi metode bayar ke dalam graph_sale
        if self.graph_sale.layout() is None:
            layout_metode = QVBoxLayout(self.graph_sale)
            layout_metode.setContentsMargins(0, 0, 0, 0)
        self.chart_metode_bayar = GrafikMetodeBayarWidget(self.graph_sale)
        self.graph_sale.layout().addWidget(self.chart_metode_bayar)

        # Tombol pintasan "Lihat Semua" menuju halaman Penjualan & Inventory
        self.last_transaction_view_button.clicked.connect(
            lambda: self.pindah_halaman(self.page_penjualan, "PENJUALAN")
        )
        self.viewButton.clicked.connect(
            lambda: self.pindah_halaman(self.page_inventory, "INVENTORY")
        )

        self.load_data_dashboard()

    def load_data_dashboard(self):
        data = self.db.get_dashboard_summary()

        # 1. Perbarui Kartu KPI Utama
        self.total_sale_index.setText(
            f"Rp {data['total_pendapatan']:,}".replace(",", ".")
        )
        self.total_transaction_index.setText(str(data["total_transaksi"]))

        # 2. Perbarui Grafik Tren & Metode Pembayaran
        self.chart_tren_penjualan.set_data(data["tren_7_hari"])
        self.chart_metode_bayar.set_data(data["rekap_metode"], data["tren_7_hari"])

        # 3. Perbarui Daftar Produk Terlaris (best_item_list)
        self.best_item_list.clear()
        if not data["produk_terlaris"]:
            self.best_item_list.addItem("Belum ada penjualan produk")
        else:
            for idx, item in enumerate(data["produk_terlaris"], start=1):
                teks = f"#{idx}  {item['nama_barang']}  —  {item['total_terjual']} terjual"
                self.best_item_list.addItem(QListWidgetItem(teks))

        # 4. Perbarui Daftar Stok Menipis (stock_crisi_list)
        self.stock_crisi_list.clear()
        if not data["stok_menipis"]:
            self.stock_crisi_list.addItem("Semua stok barang aman (> 10)")
        else:
            for item in data["stok_menipis"]:
                status_stok = "HABIS" if item["stok"] == 0 else f"Sisa {item['stok']}"
                list_item = QListWidgetItem(
                    f"[{status_stok}]  {item['nama_barang']} ({item['kode_barang']})"
                )
                if item["stok"] == 0:
                    list_item.setForeground(QColor("#DC2626"))
                else:
                    list_item.setForeground(QColor("#D97706"))
                self.stock_crisi_list.addItem(list_item)

        # 5. Perbarui Tabel Transaksi Terakhir (last_transaction_view)
        self.last_transaction_view.setRowCount(0)
        for idx, trx in enumerate(data["transaksi_terakhir"]):
            self.last_transaction_view.insertRow(idx)
            self.last_transaction_view.setRowHeight(idx, 32)

            sel_id = QTableWidgetItem(trx["id_transaksi"])
            sel_waktu = QTableWidgetItem(trx["tanggal_waktu"][11:16])  # Jam:Menit
            sel_kasir = QTableWidgetItem(trx["nama_kasir"])
            sel_metode = QTableWidgetItem(trx["metode_bayar"])
            sel_total = QTableWidgetItem(f"Rp {trx['total_akhir']:,}".replace(",", "."))

            sel_id.setTextAlignment(Qt.AlignCenter)
            sel_waktu.setTextAlignment(Qt.AlignCenter)
            sel_metode.setTextAlignment(Qt.AlignCenter)
            sel_total.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            self.last_transaction_view.setItem(idx, 0, sel_id)
            self.last_transaction_view.setItem(idx, 1, sel_waktu)
            self.last_transaction_view.setItem(idx, 2, sel_kasir)
            self.last_transaction_view.setItem(idx, 3, sel_metode)
            self.last_transaction_view.setItem(idx, 4, sel_total)