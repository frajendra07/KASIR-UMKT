import os
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QIntValidator
from PyQt5.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from models.barang import Barang
from models.transaksi import ItemKeranjang, Transaksi
from views.styles import terapkan_gaya_tombol
from views.barcode_scanner_dialog import BarcodeScannerDialog


class PilihBarangDialog(QDialog):
    """Popup pemilihan barang saat hasil pencarian menemukan lebih dari 1 produk."""

    def __init__(self, daftar_barang: list[Barang], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pilih Produk")
        self.resize(560, 340)
        self.barang_terpilih = None
        self.daftar_barang = daftar_barang

        layout = QVBoxLayout(self)
        info = QLabel("Ditemukan beberapa produk. Klik dua kali atau pilih lalu tekan Tambah:")
        layout.addWidget(info)

        self.tabel = QTableWidget(len(daftar_barang), 4)
        self.tabel.setHorizontalHeaderLabels(["Kode", "Nama Produk", "Harga Jual", "Stok"])
        self.tabel.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabel.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabel.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabel.verticalHeader().setVisible(False)

        for idx, brg in enumerate(daftar_barang):
            self.tabel.setItem(idx, 0, QTableWidgetItem(brg.kode_barang))
            self.tabel.setItem(idx, 1, QTableWidgetItem(brg.nama_barang))
            self.tabel.setItem(idx, 2, QTableWidgetItem(f"Rp {brg.harga_jual:,}".replace(",", ".")))
            self.tabel.setItem(idx, 3, QTableWidgetItem(str(brg.stok)))

        self.tabel.selectRow(0)
        self.tabel.doubleClicked.connect(self.pilih_baris)
        layout.addWidget(self.tabel)

        btn_pilih = QPushButton("Tambahkan ke Keranjang")
        btn_pilih.setStyleSheet(
            "background-color: #16A34A; color: white; font-weight: bold; padding: 8px; border-radius: 5px;"
        )
        btn_pilih.clicked.connect(self.pilih_baris)
        layout.addWidget(btn_pilih)

    def pilih_baris(self):
        row = self.tabel.currentRow()
        if 0 <= row < len(self.daftar_barang):
            self.barang_terpilih = self.daftar_barang[row]
            self.accept()


class KasirMixin:
    """Mixin OOP yang menyediakan logika transaksi kasir untuk AdminWindow & KasirWindow."""

    def setup_kasir(self):
        self.keranjang: dict[str, ItemKeranjang] = {}
        self.metode_pembayaran_aktif = "Tunai"
        self.last_transaksi_id = None

        # Konfigurasi tabel keranjang (7 kolom sesuai desain UI)
        kolom = ["No", "Kode Barang", "Produk", "Harga", "Qty", "Subtotal", "Aksi"]
        self.kasir_tableWidget.setColumnCount(len(kolom))
        self.kasir_tableWidget.setHorizontalHeaderLabels(kolom)
        self.kasir_tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.kasir_tableWidget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.kasir_tableWidget.horizontalHeader().setSectionResizeMode(4, QHeaderView.Fixed)
        self.kasir_tableWidget.setColumnWidth(4, 110)
        self.kasir_tableWidget.horizontalHeader().setSectionResizeMode(6, QHeaderView.Fixed)
        self.kasir_tableWidget.setColumnWidth(6, 100)
        self.kasir_tableWidget.verticalHeader().setVisible(False)
        self.kasir_tableWidget.setEditTriggers(self.kasir_tableWidget.NoEditTriggers)
        # Kunci field output agar tidak diketik manual
        self.id_input.setReadOnly(True)
        self.subtotal_input.setReadOnly(True)
        self.total_input.setReadOnly(True)
        self.change_tunai_input.setReadOnly(True)

        # Validator angka untuk input diskon & nominal bayar
        validator = QIntValidator(0, 999999999, self)
        self.diskon_input.setValidator(validator)
        self.nominal_tunai_input.setValidator(validator)
        self.nominal_qris_input.setValidator(validator)
        self.nominal_debit_input.setValidator(validator)

        # Isi opsi ComboBox QRIS & Debit jika masih kosong di .ui
        if self.provider_qris_comboBox.count() == 0:
            self.provider_qris_comboBox.addItems(
                ["QRIS Umum", "GoPay", "OVO", "DANA", "ShopeePay", "Mobile Banking"]
            )
        if self.bank_debit_comboBox.count() == 0:
            self.bank_debit_comboBox.addItems(
                ["BCA", "BRI", "BNI", "Mandiri", "BSI", "CIMB Niaga"]
            )

        # Hubungkan sinyal pencarian & keranjang
        self.search_item_button.clicked.connect(self.cari_dan_tambah_barang)
        self.search_item_input.returnPressed.connect(self.cari_dan_tambah_barang)
        self.diskon_input.textChanged.connect(self.hitung_ringkasan_kasir)

        # Hubungkan tombol pilihan metode pembayaran
        self.tunai_button.clicked.connect(lambda: self.pilih_metode_bayar("Tunai"))
        self.qris_button.clicked.connect(lambda: self.pilih_metode_bayar("QRIS"))
        self.debit_button.clicked.connect(lambda: self.pilih_metode_bayar("Debit"))
        self.nominal_tunai_input.textChanged.connect(self.hitung_kembalian_tunai)

        # Hubungkan tombol aksi transaksi
        self.payment_proses_button.clicked.connect(self.proses_pembayaran)
        self.print_receipt_button.clicked.connect(self.cetak_struk_terakhir)
        self.cancel_transaction_button.clicked.connect(self.batal_transaksi)
        
        # Pasang tombol Scan Barcode tepat di sebelah kiri kotak pencarian
        if not hasattr(self, "scan_barcode_button"):
            induk_cari = self.search_item_input.parentWidget()
            self.scan_barcode_button = QPushButton("Scan Barcode", induk_cari)
            self.scan_barcode_button.setObjectName("scanBarcodeBtn")
            self.scan_barcode_button.setStyleSheet("""
                QPushButton#scanBarcodeBtn {
                    background-color: #086288;
                    color: #FFFFFF;
                    border: none;
                    border-radius: 6px;
                    padding: 6px 14px;
                    font-weight: bold;
                    font-size: 12px;
                }
                QPushButton#scanBarcodeBtn:hover {
                    background-color: #064E6C;
                }
            """)

            # Cari QHBoxLayout yang membungkus search_item_input
            target_hbox = None
            if isinstance(induk_cari.layout(), QHBoxLayout):
                target_hbox = induk_cari.layout()
            else:
                for hbox in induk_cari.findChildren(QHBoxLayout):
                    if hbox.indexOf(self.search_item_input) != -1:
                        target_hbox = hbox
                        break

            if target_hbox is not None:
                idx_input = target_hbox.indexOf(self.search_item_input)
                target_hbox.insertWidget(max(0, idx_input), self.scan_barcode_button)
            else:
                geo = self.search_item_input.geometry()
                self.scan_barcode_button.setGeometry(
                    max(12, geo.x() - 135), geo.y(), 125, geo.height()
                )

        self.scan_barcode_button.clicked.connect(self.buka_scanner_barcode)

        self.reset_form_kasir()

    def reset_form_kasir(self):
        self.keranjang.clear()
        self.render_tabel_keranjang()
        self.id_input.setText(self.db.generate_id_transaksi())
        self.search_item_input.clear()
        self.diskon_input.setText("0")
        self.nominal_tunai_input.clear()
        self.change_tunai_input.setText("0")
        self.reference_qris_input.clear()
        self.reference_debit_input.clear()
        self.pilih_metode_bayar("Tunai")
        self.hitung_ringkasan_kasir()
        self.search_item_input.setFocus()

    def pilih_metode_bayar(self, metode: str):
        self.metode_pembayaran_aktif = metode
        style_aktif = "background-color: #0284C7; color: white; font-weight: bold; border-radius: 5px;"
        style_biasa = ""

        self.tunai_button.setStyleSheet(style_aktif if metode == "Tunai" else style_biasa)
        self.qris_button.setStyleSheet(style_aktif if metode == "QRIS" else style_biasa)
        self.debit_button.setStyleSheet(style_aktif if metode == "Debit" else style_biasa)

        total_saat_ini = self._ambil_angka(self.total_input.text())

        if metode == "Tunai":
            self.payment_widget.setCurrentWidget(self.tunai_page)
            self.hitung_kembalian_tunai()
        elif metode == "QRIS":
            self.payment_widget.setCurrentWidget(self.qris_page)
            self.nominal_qris_input.setText(str(total_saat_ini))
        elif metode == "Debit":
            self.payment_widget.setCurrentWidget(self.debit_page)
            self.nominal_debit_input.setText(str(total_saat_ini))

    def cari_dan_tambah_barang(self):
        keyword = self.search_item_input.text().strip()
        if not keyword:
            return

        # 1. Cek kecocokan persis kode_barang (mendukung scan barcode)
        barang_persis = self.db.get_barang_by_kode(keyword)
        if barang_persis:
            self.tambah_ke_keranjang(barang_persis)
            self.search_item_input.clear()
            return

        # 2. Cari berdasarkan sebagian kode atau nama barang
        hasil = self.db.get_all_barang(keyword)
        if not hasil:
            QMessageBox.information(self, "Tidak Ditemukan", f"Produk '{keyword}' tidak ditemukan.")
            return

        if len(hasil) == 1:
            self.tambah_ke_keranjang(hasil[0])
            self.search_item_input.clear()
        else:
            dialog = PilihBarangDialog(hasil, parent=self)
            if dialog.exec_() and dialog.barang_terpilih:
                self.tambah_ke_keranjang(dialog.barang_terpilih)
                self.search_item_input.clear()

    def tambah_ke_keranjang(self, barang: Barang):
        if barang.stok <= 0:
            QMessageBox.warning(self, "Stok Habis", f"Stok '{barang.nama_barang}' sedang kosong!")
            return

        if barang.kode_barang in self.keranjang:
            item = self.keranjang[barang.kode_barang]
            if item.qty + 1 > barang.stok:
                QMessageBox.warning(
                    self, "Stok Terbatas", f"Stok '{barang.nama_barang}' hanya tersisa {barang.stok}."
                )
                return
            item.qty += 1
        else:
            self.keranjang[barang.kode_barang] = ItemKeranjang(barang, qty=1)

        self.render_tabel_keranjang()
        self.sinkronkan_diskon_otomatis()

    def ubah_qty_keranjang(self, kode_barang: str, delta: int):
        if kode_barang not in self.keranjang:
            return
        item = self.keranjang[kode_barang]
        qty_baru = item.qty + delta

        if qty_baru <= 0:
            del self.keranjang[kode_barang]
        elif qty_baru > item.barang.stok:
            QMessageBox.warning(
                self, "Stok Terbatas", f"Maksimal pembelian '{item.barang.nama_barang}' adalah {item.barang.stok}."
            )
            return
        else:
            item.qty = qty_baru

        self.render_tabel_keranjang()
        self.sinkronkan_diskon_otomatis()

    def hapus_item_keranjang(self, kode_barang: str):
        if kode_barang in self.keranjang:
            del self.keranjang[kode_barang]
            self.render_tabel_keranjang()
            self.sinkronkan_diskon_otomatis()

    def render_tabel_keranjang(self):
        self.kasir_tableWidget.setRowCount(0)

        for idx, (kode, item) in enumerate(self.keranjang.items()):
            self.kasir_tableWidget.insertRow(idx)
            self.kasir_tableWidget.setRowHeight(idx, 38)

            sel_no = QTableWidgetItem(str(idx + 1))
            sel_kode = QTableWidgetItem(kode)
            sel_nama = QTableWidgetItem(item.barang.nama_barang)
            sel_harga = QTableWidgetItem(f"Rp {item.harga_normal:,}".replace(",", "."))
            sel_sub = QTableWidgetItem(f"Rp {item.subtotal_kotor:,}".replace(",", "."))

            sel_no.setTextAlignment(Qt.AlignCenter)
            sel_kode.setTextAlignment(Qt.AlignCenter)
            sel_harga.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            sel_sub.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            self.kasir_tableWidget.setItem(idx, 0, sel_no)
            self.kasir_tableWidget.setItem(idx, 1, sel_kode)
            self.kasir_tableWidget.setItem(idx, 2, sel_nama)
            self.kasir_tableWidget.setItem(idx, 3, sel_harga)
            self.kasir_tableWidget.setItem(idx, 5, sel_sub)
            self.kasir_tableWidget.setRowHeight(idx, 40)

            # Widget pengatur Qty (- [angka] +)
            qty_widget = QWidget()
            qty_widget.setObjectName("cellContainer")
            qty_widget.setStyleSheet("#cellContainer { background: transparent; }")
            qty_layout = QHBoxLayout(qty_widget)
            qty_layout.setContentsMargins(4, 2, 4, 2)
            qty_layout.setSpacing(6)
            qty_layout.setAlignment(Qt.AlignCenter)

            style_qty = """
                #cellContainer QPushButton#qtyBtn {
                    background-color: #334155;
                    color: #FFFFFF;
                    border: none;
                    border-radius: 5px;
                    padding: 0px;
                    margin: 0px;
                    min-width: 26px;
                    max-width: 26px;
                    min-height: 26px;
                    max-height: 26px;
                    font-weight: bold;
                    font-size: 14px;
                }
                #cellContainer QPushButton#qtyBtn:hover {
                    background-color: #1E293B;
                }
            """

            btn_kurang = QPushButton("-")
            btn_kurang.setObjectName("qtyBtn")
            btn_kurang.setFixedSize(26, 26)
            btn_kurang.setStyleSheet(style_qty)
            btn_kurang.clicked.connect(lambda checked=False, k=kode: self.ubah_qty_keranjang(k, -1))

            lbl_qty = QLabel(str(item.qty))
            lbl_qty.setAlignment(Qt.AlignCenter)
            lbl_qty.setMinimumWidth(24)
            lbl_qty.setStyleSheet(
                "background: transparent; color: #1E293B; font-weight: bold; font-size: 13px; padding: 0px;"
            )

            btn_tambah = QPushButton("+")
            btn_tambah.setObjectName("qtyBtn")
            btn_tambah.setFixedSize(26, 26)
            btn_tambah.setStyleSheet(style_qty)
            btn_tambah.clicked.connect(lambda checked=False, k=kode: self.ubah_qty_keranjang(k, 1))

            qty_layout.addWidget(btn_kurang)
            qty_layout.addWidget(lbl_qty)
            qty_layout.addWidget(btn_tambah)
            self.kasir_tableWidget.setCellWidget(idx, 4, qty_widget)

            # Tombol Hapus
            aksi_widget = QWidget()
            aksi_widget.setObjectName("cellContainer")
            aksi_widget.setStyleSheet("#cellContainer { background: transparent; }")
            aksi_layout = QHBoxLayout(aksi_widget)
            aksi_layout.setContentsMargins(4, 2, 4, 2)
            aksi_layout.setAlignment(Qt.AlignCenter)

            btn_hapus = QPushButton("Hapus")
            btn_hapus.setObjectName("hapusBtn")
            btn_hapus.setFixedSize(72, 28)
            btn_hapus.setStyleSheet("""
                #cellContainer QPushButton#hapusBtn {
                    background-color: #DC2626;
                    color: #FFFFFF;
                    border: none;
                    border-radius: 5px;
                    padding: 0px;
                    margin: 0px;
                    min-width: 72px;
                    max-width: 72px;
                    min-height: 28px;
                    max-height: 28px;
                    font-weight: bold;
                    font-size: 12px;
                }
                #cellContainer QPushButton#hapusBtn:hover {
                    background-color: #B91C1C;
                }
            """)
            btn_hapus.clicked.connect(lambda checked=False, k=kode: self.hapus_item_keranjang(k))
            aksi_layout.addWidget(btn_hapus)
            self.kasir_tableWidget.setCellWidget(idx, 6, aksi_widget)

    def sinkronkan_diskon_otomatis(self):
        total_diskon_produk = sum(item.total_diskon for item in self.keranjang.values())
        self.diskon_input.setText(str(total_diskon_produk))
        self.hitung_ringkasan_kasir()

    def hitung_ringkasan_kasir(self):
        subtotal = sum(item.subtotal_kotor for item in self.keranjang.values())
        diskon = int(self.diskon_input.text() or 0)
        total_akhir = max(0, subtotal - diskon)

        self.subtotal_input.setText(self._format_rupiah(subtotal))
        self.total_input.setText(self._format_rupiah(total_akhir))

        if self.metode_pembayaran_aktif == "QRIS":
            self.nominal_qris_input.setText(str(total_akhir))
        elif self.metode_pembayaran_aktif == "Debit":
            self.nominal_debit_input.setText(str(total_akhir))
        else:
            self.hitung_kembalian_tunai()

    def hitung_kembalian_tunai(self):
        total_akhir = self._ambil_angka(self.total_input.text())
        uang_bayar = int(self.nominal_tunai_input.text() or 0)
        selisih = uang_bayar - total_akhir

        if selisih >= 0:
            self.change_tunai_input.setText(self._format_rupiah(selisih))
            self.change_tunai_input.setStyleSheet("color: #16A34A; font-weight: bold;")
        else:
            self.change_tunai_input.setText(f"Kurang {self._format_rupiah(abs(selisih))}")
            self.change_tunai_input.setStyleSheet("color: #DC2626; font-weight: bold;")

    def proses_pembayaran(self):
        if not self.keranjang:
            QMessageBox.warning(self, "Keranjang Kosong", "Tambahkan barang terlebih dahulu!")
            return

        subtotal = self._ambil_angka(self.subtotal_input.text())
        diskon = int(self.diskon_input.text() or 0)
        total_akhir = self._ambil_angka(self.total_input.text())

        if self.metode_pembayaran_aktif == "Tunai":
            uang_bayar = int(self.nominal_tunai_input.text() or 0)
            if uang_bayar < total_akhir:
                QMessageBox.warning(self, "Pembayaran Kurang", "Nominal uang tunai kurang dari Total!")
                self.nominal_tunai_input.setFocus()
                return
            kembalian = uang_bayar - total_akhir
            no_referensi = "-"

        elif self.metode_pembayaran_aktif == "QRIS":
            uang_bayar = int(self.nominal_qris_input.text() or total_akhir)
            if uang_bayar < total_akhir:
                QMessageBox.warning(self, "Pembayaran Kurang", "Nominal QRIS tidak sesuai Total!")
                return
            provider = self.provider_qris_comboBox.currentText()
            ref = self.reference_qris_input.text().strip()
            if not ref:
                QMessageBox.warning(self, "Referensi Kosong", "Masukkan nomor referensi transaksi QRIS!")
                self.reference_qris_input.setFocus()
                return
            kembalian = 0
            no_referensi = f"{provider} - {ref}"

        else:  # Debit
            uang_bayar = int(self.nominal_debit_input.text() or total_akhir)
            if uang_bayar < total_akhir:
                QMessageBox.warning(self, "Pembayaran Kurang", "Nominal Debit tidak sesuai Total!")
                return
            bank = self.bank_debit_comboBox.currentText()
            ref = self.reference_debit_input.text().strip()
            if not ref:
                QMessageBox.warning(self, "Referensi Kosong", "Masukkan nomor referensi/approval Debit!")
                self.reference_debit_input.setFocus()
                return
            kembalian = 0
            no_referensi = f"{bank} - {ref}"

        transaksi = Transaksi(
            id_transaksi=self.id_input.text(),
            id_user=self.user_data["id_user"],
            subtotal=subtotal,
            diskon=diskon,
            total_akhir=total_akhir,
            metode_bayar=self.metode_pembayaran_aktif,
            uang_bayar=uang_bayar,
            kembalian=kembalian,
            no_referensi=no_referensi,
        )

        try:
            self.db.simpan_transaksi(transaksi, list(self.keranjang.values()))
            self.last_transaksi_id = transaksi.id_transaksi

            # Perbarui indikator lonceng stok menipis (inherited dari BaseWindow)
            if hasattr(self, "perbarui_indikator_notif"):
                self.perbarui_indikator_notif()

            QMessageBox.information(
                self,
                "Transaksi Berhasil",
                f"Transaksi {transaksi.id_transaksi} berhasil disimpan!\n"
                f"Kembalian: {self._format_rupiah(kembalian)}",
            )
            self.reset_form_kasir()
        except Exception as e:
            QMessageBox.critical(self, "Gagal Memproses Transaksi", f"Terjadi kesalahan:\n{e}")

    def batal_transaksi(self):
        if not self.keranjang:
            return
        konfirmasi = QMessageBox.question(
            self,
            "Batalkan Transaksi",
            "Kosongkan seluruh keranjang belanja saat ini?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if konfirmasi == QMessageBox.Yes:
            self.reset_form_kasir()

    def cetak_struk_terakhir(self):
        if not self.last_transaksi_id:
            QMessageBox.information(
                self, "Belum Ada Transaksi", "Selesaikan satu transaksi terlebih dahulu untuk mencetak struk."
            )
            return

        header, details = self.db.get_struk_transaksi(self.last_transaksi_id)
        if not header:
            return

        setting = self.db.get_pengaturan()
        garis = "=" * 38
        teks_struk = [
            garis,
            setting["nama_toko"].center(38),
        ]
        if setting.get("alamat") and setting["alamat"] != "-":
            teks_struk.append(setting["alamat"].center(38))
        if setting.get("telepon") and setting["telepon"] != "-":
            teks_struk.append(f"Telp: {setting['telepon']}".center(38))

        teks_struk.extend(
            [
                garis,
                f"No. Trx : {header['id_transaksi']}",
                f"Tanggal : {header['tanggal_waktu']}",
                f"Kasir   : {header.get('nama_kasir', header['id_user'])}",
                f"Metode  : {header['metode_bayar']}",
            ]
        )
        if header["no_referensi"] != "-":
            teks_struk.append(f"Ref     : {header['no_referensi']}")
        teks_struk.append("-" * 38)

        for d in details:
            teks_struk.append(f"{d['nama_barang']}")
            teks_struk.append(
                f"  {d['kuantitas']} x {d['harga_satuan']:,} = Rp {d['subtotal_barang']:,}".replace(",", ".")
            )

        teks_struk.extend(
            [
                "-" * 38,
                f"Subtotal  : {self._format_rupiah(header['subtotal'])}",
                f"Diskon    : {self._format_rupiah(header['diskon'])}",
                f"TOTAL     : {self._format_rupiah(header['total_akhir'])}",
                f"Bayar     : {self._format_rupiah(header['uang_bayar'])}",
                f"Kembalian : {self._format_rupiah(header['kembalian'])}",
                garis,
            ]
        )
        for baris_footer in setting["footer_struk"].splitlines():
            teks_struk.append(baris_footer.center(38))
        teks_struk.append(garis)
        
        isi_struk = "\n".join(teks_struk)

        # Tampilkan pratinjau struk & simpan salinan .txt di folder struk/
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        folder_struk = os.path.join(base_dir, "struk")
        os.makedirs(folder_struk, exist_ok=True)
        path_file = os.path.join(folder_struk, f"{header['id_transaksi']}.txt")
        with open(path_file, "w", encoding="utf-8") as f:
            f.write(isi_struk)

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Struk - {header['id_transaksi']}")
        dialog.resize(360, 460)
        layout = QVBoxLayout(dialog)

        viewer = QTextEdit()
        viewer.setReadOnly(True)
        viewer.setFont(QFont("Consolas", 10))
        viewer.setText(isi_struk)
        layout.addWidget(viewer)

        info_simpan = QLabel(f"Tersimpan di: struk/{header['id_transaksi']}.txt")
        info_simpan.setStyleSheet("color: #475569; font-size: 11px;")
        layout.addWidget(info_simpan)

        btn_tutup = QPushButton("Tutup")
        btn_tutup.clicked.connect(dialog.accept)
        layout.addWidget(btn_tutup)
        dialog.exec_()
        
    def buka_scanner_barcode(self):
        dialog = BarcodeScannerDialog(parent=self, mode_berkelanjutan=True)
        dialog.barcode_terdeteksi.connect(self.proses_hasil_scan)
        dialog.exec_()

    def proses_hasil_scan(self, kode_barcode: str):
        barang = self.db.get_barang_by_kode(kode_barcode)
        if barang:
            self.tambah_ke_keranjang(barang)
        else:
            QMessageBox.warning(
                self,
                "Barcode Tidak Terdaftar",
                f"Kode barcode '{kode_barcode}' belum terdaftar di Inventory.",
            )

    @staticmethod
    def _format_rupiah(angka: int) -> str:
        return f"Rp {int(angka):,}".replace(",", ".")

    @staticmethod
    def _ambil_angka(teks: str) -> int:
        bersih = "".join(ch for ch in teks if ch.isdigit())
        return int(bersih) if bersih else 0