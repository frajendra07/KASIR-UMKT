import os
from PyQt5 import uic
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QDialog,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
)
from views.styles import APP_STYLESHEET


class DetailTransaksiDialog(QDialog):
    def __init__(self, db, id_transaksi: str, parent=None):
        super().__init__(parent)
        self.db = db
        self.id_transaksi = id_transaksi

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ui_path = os.path.join(base_dir, "ui", "modal-detail-transaksi.ui")
        uic.loadUi(ui_path, self)
        self.setStyleSheet(APP_STYLESHEET)
        
        self.setup_tabel()
        self.muat_data()

        self.tutup_button.clicked.connect(self.accept)
        self.cetak_ulang_button.clicked.connect(self.cetak_ulang_struk)
        

    def setup_tabel(self):
        kolom = ["No", "Kode Barang", "Produk", "Harga", "Qty", "Subtotal"]
        self.detail_transaksi_table.setColumnCount(len(kolom))
        self.detail_transaksi_table.setHorizontalHeaderLabels(kolom)
        self.detail_transaksi_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.detail_transaksi_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.detail_transaksi_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.detail_transaksi_table.verticalHeader().setVisible(False)
        self.detail_transaksi_table.setEditTriggers(self.detail_transaksi_table.NoEditTriggers)

    def muat_data(self):
        header, details = self.db.get_struk_transaksi(self.id_transaksi)
        if not header:
            return

        self.header_data = header
        self.detail_data = details

        # Isi header info transaksi
        self.no_struk_value_label.setText(header["id_transaksi"])
        self.tanggal_value_label.setText(header["tanggal_waktu"])
        self.kasir_value_label.setText(header.get("nama_kasir") or header["id_user"])

        info_metode = header["metode_bayar"]
        if header.get("no_referensi") and header["no_referensi"] != "-":
            info_metode += f" ({header['no_referensi']})"
        self.metode_value_label.setText(info_metode)

        # Isi tabel item belanja
        self.detail_transaksi_table.setRowCount(0)
        for idx, item in enumerate(details):
            self.detail_transaksi_table.insertRow(idx)
            self.detail_transaksi_table.setRowHeight(idx, 34)

            sel_no = QTableWidgetItem(str(idx + 1))
            sel_kode = QTableWidgetItem(item["kode_barang"])
            sel_nama = QTableWidgetItem(item.get("nama_barang") or item["kode_barang"])
            sel_harga = QTableWidgetItem(self._format_rupiah(item["harga_satuan"]))
            sel_qty = QTableWidgetItem(str(item["kuantitas"]))
            sel_sub = QTableWidgetItem(self._format_rupiah(item["subtotal_barang"]))

            sel_no.setTextAlignment(Qt.AlignCenter)
            sel_kode.setTextAlignment(Qt.AlignCenter)
            sel_qty.setTextAlignment(Qt.AlignCenter)
            sel_harga.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            sel_sub.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            self.detail_transaksi_table.setItem(idx, 0, sel_no)
            self.detail_transaksi_table.setItem(idx, 1, sel_kode)
            self.detail_transaksi_table.setItem(idx, 2, sel_nama)
            self.detail_transaksi_table.setItem(idx, 3, sel_harga)
            self.detail_transaksi_table.setItem(idx, 4, sel_qty)
            self.detail_transaksi_table.setItem(idx, 5, sel_sub)

        # Isi ringkasan diskon & total belanja (aman terhadap pasangan label _2)
        teks_diskon = self._format_rupiah(header["diskon"])
        teks_total = self._format_rupiah(header["total_akhir"])

        if hasattr(self, "diskon_value_label_2") and ":" in self.diskon_value_label.text():
            self.diskon_value_label_2.setText(teks_diskon)
        else:
            self.diskon_value_label.setText(teks_diskon)

        if hasattr(self, "total_belanja_value_label_2") and ":" in self.total_belanja_value_label.text():
            self.total_belanja_value_label_2.setText(teks_total)
        else:
            self.total_belanja_value_label.setText(teks_total)

    def cetak_ulang_struk(self):
        header = getattr(self, "header_data", None)
        details = getattr(self, "detail_data", [])
        if not header:
            return

        garis = "=" * 38
        baris = [
            garis,
            "       STRUK PEMBAYARAN (SALINAN)     ",
            garis,
            f"No. Trx : {header['id_transaksi']}",
            f"Tanggal : {header['tanggal_waktu']}",
            f"Kasir   : {header.get('nama_kasir', header['id_user'])}",
            f"Metode  : {header['metode_bayar']}",
        ]
        if header.get("no_referensi") and header["no_referensi"] != "-":
            baris.append(f"Ref     : {header['no_referensi']}")
        baris.append("-" * 38)

        for d in details:
            baris.append(f"{d.get('nama_barang', d['kode_barang'])}")
            baris.append(
                f"  {d['kuantitas']} x {d['harga_satuan']:,} = Rp {d['subtotal_barang']:,}".replace(",", ".")
            )

        baris.extend(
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
        isi_struk = "\n".join(baris)

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Cetak Ulang Struk - {header['id_transaksi']}")
        dialog.resize(360, 440)
        layout = QVBoxLayout(dialog)

        viewer = QTextEdit()
        viewer.setReadOnly(True)
        viewer.setFont(QFont("Consolas", 10))
        viewer.setText(isi_struk)
        layout.addWidget(viewer)

        btn_tutup = QPushButton("Tutup")
        btn_tutup.clicked.connect(dialog.accept)
        layout.addWidget(btn_tutup)
        dialog.exec_()

    @staticmethod
    def _format_rupiah(angka: int) -> str:
        return f"Rp {int(angka):,}".replace(",", ".")