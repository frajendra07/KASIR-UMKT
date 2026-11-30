import time
import cv2
import numpy as np
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)
from views.styles import APP_STYLESHEET

try:
    from pyzbar import pyzbar
    HAS_PYZBAR = True
except Exception:
    HAS_PYZBAR = False

try:
    import winsound
    HAS_WINSOUND = True
except ImportError:
    HAS_WINSOUND = False


class BarcodeScannerDialog(QDialog):
    """Dialog pemindai barcode menggunakan kamera laptop atau kamera HP (URL/Virtual Cam)."""

    barcode_terdeteksi = pyqtSignal(str)

    def __init__(self, parent=None, mode_berkelanjutan: bool = True):
        super().__init__(parent)
        self.mode_berkelanjutan = mode_berkelanjutan
        self.cap = None
        self.last_code = ""
        self.last_scan_time = 0.0

        # Siapkan detector cadangan sekali saja agar tidak berat per frame
        self.cv_detector = None
        if not HAS_PYZBAR and hasattr(cv2, "barcode"):
            try:
                self.cv_detector = cv2.barcode.BarcodeDetector()
            except Exception:
                self.cv_detector = None

        # Pre-processing CLAHE & kernel penajam garis barcode
        self.clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        self.kernel_tajam = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)

        self.setWindowTitle("Scanner Barcode Kamera")
        self.resize(560, 480)
        self.setStyleSheet(APP_STYLESHEET)

        self._setup_ui()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_frame)

        # Otomatis nyalakan kamera default saat dialog dibuka
        self.mulai_kamera()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # --- Baris Pilihan Sumber Kamera ---
        baris_sumber = QHBoxLayout()
        self.combo_kamera = QComboBox()
        self.combo_kamera.addItem("Kamera Laptop (Index 0)", 0)
        self.combo_kamera.addItem("Kamera HP - iVCam / USB (Index 1)", 1)
        self.combo_kamera.addItem("Kamera HP - iVCam Cadangan (Index 2)", 2)
        self.combo_kamera.addItem("Kamera HP via Wi-Fi (IP Webcam URL)", "url")
        self.combo_kamera.currentIndexChanged.connect(self._on_sumber_berubah)

        self.input_url = QLineEdit()
        self.input_url.setPlaceholderText("Contoh: http://192.168.1.5:8080/video")
        self.input_url.setVisible(False)

        self.btn_hubungkan = QPushButton("Hubungkan")
        self.btn_hubungkan.setStyleSheet(
            "background-color: #086288; color: white; font-weight: bold; padding: 6px 14px; border-radius: 5px;"
        )
        self.btn_hubungkan.clicked.connect(self.mulai_kamera)

        baris_sumber.addWidget(self.combo_kamera, 2)
        baris_sumber.addWidget(self.input_url, 3)
        baris_sumber.addWidget(self.btn_hubungkan)
        layout.addLayout(baris_sumber)

        # --- Area Pratinjau Video Kamera ---
        self.label_kamera = QLabel("Memuat kamera...")
        self.label_kamera.setAlignment(Qt.AlignCenter)
        self.label_kamera.setMinimumSize(520, 340)
        self.label_kamera.setStyleSheet(
            "background-color: #1E293B; color: #F8FAFC; border-radius: 8px; font-size: 13px;"
        )
        layout.addWidget(self.label_kamera, 1)

        # --- Label Status & Tombol Tutup ---
        baris_bawah = QHBoxLayout()
        self.label_status = QLabel("Arahkan barcode barang ke dalam kotak target...")
        self.label_status.setStyleSheet("color: #1E293B; font-weight: bold;")

        self.btn_tutup = QPushButton("Selesai / Tutup")
        self.btn_tutup.setStyleSheet(
            "background-color: #334155; color: white; font-weight: bold; padding: 7px 16px; border-radius: 5px;"
        )
        self.btn_tutup.clicked.connect(self.close)

        baris_bawah.addWidget(self.label_status, 1)
        baris_bawah.addWidget(self.btn_tutup)
        layout.addLayout(baris_bawah)

    def _on_sumber_berubah(self):
        is_url = self.combo_kamera.currentData() == "url"
        self.input_url.setVisible(is_url)
        if not is_url:
            self.mulai_kamera()

    def mulai_kamera(self):
        self.hentikan_kamera()
        sumber = self.combo_kamera.currentData()

        if sumber == "url":
            sumber = self.input_url.text().strip()
            if not sumber:
                self.label_kamera.setText("Masukkan URL stream dari aplikasi IP Webcam HP lalu klik Hubungkan.")
                return

        self.label_kamera.setText("Menghubungkan ke kamera...")
        self.cap = cv2.VideoCapture(sumber)

        if not self.cap.isOpened():
            self.label_kamera.setText("Kamera tidak ditemukan atau gagal terhubung.")
            return

        # Tingkatkan resolusi & aktifkan autofokus agar garis barcode tajam
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 1)

        self.timer.start(30)

    def _update_frame(self):
        if not self.cap or not self.cap.isOpened():
            return

        ret, frame = self.cap.read()
        if not ret or frame is None:
            return

        # Proses deteksi barcode dengan multi-tahap kontras
        kode_terbaca = self._deteksi_barcode(frame)
        if kode_terbaca:
            sekarang = time.time()
            # Cegah pembacaan ganda untuk barang yang sama dalam 2 detik
            if kode_terbaca != self.last_code or (sekarang - self.last_scan_time) > 2.0:
                self.last_code = kode_terbaca
                self.last_scan_time = sekarang

                if HAS_WINSOUND:
                    winsound.Beep(1200, 120)

                self.label_status.setText(f"Terbaca: {kode_terbaca}")
                self.label_status.setStyleSheet("color: #059669; font-weight: bold;")
                self.barcode_terdeteksi.emit(kode_terbaca)

                if not self.mode_berkelanjutan:
                    self.accept()
                    return

        # Gambar kotak panduan target di tengah kamera
        h, w, _ = frame.shape
        box_w, box_h = int(w * 0.55), int(h * 0.32)
        x1, y1 = (w - box_w) // 2, (h - box_h) // 2
        x2, y2 = x1 + box_w, y1 + box_h
        cv2.rectangle(frame, (x1, y1), (x2, y2), (59, 130, 246), 2)

        # Konversi BGR (OpenCV) ke RGB (PyQt5)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        qt_img = QImage(rgb_frame.data, w, h, 3 * w, QImage.Format_RGB888).copy()
        pixmap = QPixmap.fromImage(qt_img).scaled(
            self.label_kamera.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.label_kamera.setPixmap(pixmap)

    def _decode_single_image(self, img, draw_target) -> str:
        if HAS_PYZBAR:
            barcodes = pyzbar.decode(img)
            for bc in barcodes:
                kode = bc.data.decode("utf-8", errors="ignore").strip()
                if kode:
                    x, y, w, h = bc.rect
                    cv2.rectangle(draw_target, (x, y), (x + w, y + h), (16, 185, 129), 3)
                    return kode
        elif self.cv_detector is not None:
            ok, decoded_info, _, points = self.cv_detector.detectAndDecode(img)
            if ok and decoded_info:
                for idx, kode in enumerate(decoded_info):
                    kode_bersih = kode.strip()
                    if kode_bersih:
                        if points is not None and len(points) > idx:
                            pts = points[idx].astype(int)
                            cv2.polylines(draw_target, [pts], True, (16, 185, 129), 3)
                        return kode_bersih
        return ""

    def _deteksi_barcode(self, frame) -> str:
        # Tahap 1: Grayscale langsung (paling cepat)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        kode = self._decode_single_image(gray, frame)
        if kode:
            return kode

        # Tahap 2: Tingkatkan kontras (CLAHE) + tajamkan garis (atasi pantulan kemasan plastik)
        kontras = self.clahe.apply(gray)
        tajam = cv2.filter2D(kontras, -1, self.kernel_tajam)
        kode = self._decode_single_image(tajam, frame)
        if kode:
            return kode

        # Tahap 3: Binarisasi Otsu untuk pencahayaan redup/silau
        _, biner = cv2.threshold(kontras, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return self._decode_single_image(biner, frame)

    def hentikan_kamera(self):
        if self.timer.isActive():
            self.timer.stop()
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def closeEvent(self, event):
        self.hentikan_kamera()
        super().closeEvent(event)