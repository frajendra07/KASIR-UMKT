from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QWidget


class GrafikTrenPenjualanWidget(QWidget):
    """Grafik garis & area untuk tren omzet 7 hari terakhir."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.data = []
        self.setMinimumHeight(140)

    def set_data(self, tren_7_hari: list[dict]):
        self.data = tren_7_hari
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect()
        pad_kiri, pad_kanan, pad_atas, pad_bawah = 18, 18, 22, 26
        area_w = max(10, rect.width() - pad_kiri - pad_kanan)
        area_h = max(10, rect.height() - pad_atas - pad_bawah)

        if not self.data:
            painter.setPen(QColor("#64748B"))
            painter.drawText(rect, Qt.AlignCenter, "Belum ada data transaksi")
            return

        nilai_list = [d["omzet"] for d in self.data]
        max_val = max(nilai_list) if max(nilai_list) > 0 else 1

        # Garis bantu horizontal (3 tingkat)
        grid_pen = QPen(QColor("#CBD5E1"), 1, Qt.DashLine)
        painter.setPen(grid_pen)
        for step in range(3):
            y = pad_atas + (area_h * step / 2)
            painter.drawLine(int(pad_kiri), int(y), int(pad_kiri + area_w), int(y))

        # Hitung koordinat setiap titik
        jumlah = len(self.data)
        step_x = area_w / max(1, jumlah - 1)
        titik = []
        for idx, item in enumerate(self.data):
            x = pad_kiri + idx * step_x
            rasio = item["omzet"] / max_val
            y = pad_atas + area_h - (rasio * area_h)
            titik.append(QPointF(x, y))

        # Isi gradasi di bawah garis
        path_area = QPainterPath()
        path_area.moveTo(titik[0].x(), pad_atas + area_h)
        for pt in titik:
            path_area.lineTo(pt)
        path_area.lineTo(titik[-1].x(), pad_atas + area_h)
        path_area.closeSubpath()

        gradasi = QLinearGradient(0, pad_atas, 0, pad_atas + area_h)
        gradasi.setColorAt(0.0, QColor(59, 130, 246, 95))
        gradasi.setColorAt(1.0, QColor(59, 130, 246, 10))
        painter.fillPath(path_area, gradasi)

        # Gambar garis utama
        line_pen = QPen(QColor("#086288"), 2.5)
        painter.setPen(line_pen)
        for i in range(len(titik) - 1):
            painter.drawLine(titik[i], titik[i + 1])

        # Gambar titik, label tanggal (dd/MM), dan nominal ringkas
        font_kecil = QFont("Segoe UI", 8)
        painter.setFont(font_kecil)

        for idx, pt in enumerate(titik):
            omzet = self.data[idx]["omzet"]
            tgl_pendek = self.data[idx]["tanggal"][5:].replace("-", "/")  # MM/DD

            # Lingkaran titik
            painter.setBrush(QColor("#3B82F6"))
            painter.setPen(QPen(QColor("#FFFFFF"), 1.5))
            painter.drawEllipse(pt, 4, 4)

            # Label tanggal di sumbu X
            painter.setPen(QColor("#1E293B"))
            rect_tgl = QRectF(pt.x() - 22, pad_atas + area_h + 4, 44, 18)
            painter.drawText(rect_tgl, Qt.AlignCenter, tgl_pendek)

            # Label nominal di atas titik jika > 0
            if omzet > 0:
                teks_nilai = (
                    f"{omzet // 1000}k" if omzet >= 1000 else str(omzet)
                )
                painter.setPen(QColor("#0F172A"))
                rect_val = QRectF(pt.x() - 26, pt.y() - 18, 52, 15)
                painter.drawText(rect_val, Qt.AlignCenter, teks_nilai)


class GrafikMetodeBayarWidget(QWidget):
    """Sparkline tren penjualan penuh + ringkasan metode bayar pada kartu Total Penjualan."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rekap = {}
        self.tren = []
        self.setMinimumHeight(110)

    def set_data(self, rekap_metode: dict, tren_data: list = None):
        self.rekap = rekap_metode or {}
        self.tren = tren_data or []
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect()
        footer_h = 26
        pad_x = 14
        pad_top = 14
        pad_bottom = 10

        chart_w = max(10, rect.width() - (pad_x * 2))
        chart_h = max(10, rect.height() - footer_h - pad_top - pad_bottom)

        # 1. Gambar Sparkline di area utama (mengisi ruang putih sesuai wireframe)
        nilai_list = [d["omzet"] for d in self.tren] if self.tren else [0, 0]
        max_val = max(nilai_list) if max(nilai_list) > 0 else 1

        # Garis bantu halus
        painter.setPen(QPen(QColor("#E2E8F0"), 1, Qt.DashLine))
        mid_y = pad_top + (chart_h / 2)
        painter.drawLine(int(pad_x), int(mid_y), int(pad_x + chart_w), int(mid_y))

        jumlah = len(nilai_list)
        step_x = chart_w / max(1, jumlah - 1)
        titik = []
        for idx, val in enumerate(nilai_list):
            x = pad_x + idx * step_x
            rasio = val / max_val
            y = pad_top + chart_h - (rasio * chart_h)
            titik.append(QPointF(x, y))

        if len(titik) >= 2:
            # Area gradasi biru di bawah garis sparkline
            path_area = QPainterPath()
            path_area.moveTo(titik[0].x(), pad_top + chart_h)
            for pt in titik:
                path_area.lineTo(pt)
            path_area.lineTo(titik[-1].x(), pad_top + chart_h)
            path_area.closeSubpath()

            gradasi = QLinearGradient(0, pad_top, 0, pad_top + chart_h)
            gradasi.setColorAt(0.0, QColor(8, 98, 136, 85))
            gradasi.setColorAt(1.0, QColor(59, 130, 246, 8))
            painter.fillPath(path_area, gradasi)

            # Garis utama sparkline
            painter.setPen(QPen(QColor("#086288"), 2.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            for i in range(len(titik) - 1):
                painter.drawLine(titik[i], titik[i + 1])

            # Titik penanda pada setiap data
            for idx, pt in enumerate(titik):
                radius = 4.5 if idx == len(titik) - 1 else 3.0
                warna_titik = QColor("#3B82F6") if idx == len(titik) - 1 else QColor("#086288")
                painter.setBrush(warna_titik)
                painter.setPen(QPen(QColor("#FFFFFF"), 1.5))
                painter.drawEllipse(pt, radius, radius)

        # 2. Garis pemisah & ringkasan metode pembayaran di bagian bawah kartu
        y_footer = rect.height() - footer_h
        painter.setPen(QPen(QColor("#E2E8F0"), 1))
        painter.drawLine(int(pad_x), int(y_footer), int(rect.width() - pad_x), int(y_footer))

        tunai = self.rekap.get("Tunai", 0)
        qris = self.rekap.get("Qris", 0)
        debit = self.rekap.get("Debit", 0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#334155"))
        teks_footer = f"Tunai: Rp {tunai:,}  •  QRIS: Rp {qris:,}  •  Debit: Rp {debit:,}".replace(",", ".")
        painter.drawText(
            QRectF(pad_x, y_footer + 2, chart_w, footer_h - 4),
            Qt.AlignCenter,
            teks_footer,
        )