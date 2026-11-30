APP_STYLESHEET = """
/* =========================================
   TABEL DATA (INVENTORY, PENJUALAN, USER, DASHBOARD)
   ========================================= */
QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F8FAFC;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    gridline-color: #E2E8F0;
    font-size: 13px;
    selection-background-color: #DBEAFE;
    selection-color: #0F172A;
    outline: 0;
}

QTableWidget::item {
    padding: 6px 10px;
}

QTableWidget::item:hover {
    background-color: #F1F5F9;
}

QHeaderView::section {
    background-color: #086288;
    color: #FFFFFF;
    font-weight: bold;
    font-size: 13px;
    padding: 8px 10px;
    border: none;
    border-right: 1px solid #0B749E;
}

QHeaderView::section:last {
    border-right: none;
}

/* =========================================
   LIST WIDGET (BARANG TERLARIS & STOK KRISIS)
   ========================================= */
QListWidget {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 6px;
    font-size: 13px;
    outline: 0;
}

QListWidget::item {
    padding: 8px 10px;
    border-bottom: 1px solid #F1F5F9;
    border-radius: 4px;
}

QListWidget::item:hover {
    background-color: #F0F9FF;
}

QListWidget::item:selected {
    background-color: #DBEAFE;
    color: #0F172A;
}

/* =========================================
   INPUT, COMBOBOX & DATE EDIT
   ========================================= */
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QDateEdit:focus {
    border: 2px solid #3B82F6;
}

QLineEdit:read-only {
    background-color: #F1F5F9;
    color: #475569;
}

/* =========================================
   TOMBOL AKSI DINAMIS DI DALAM TABEL
   ========================================= */
QPushButton[btnType="detail"] {
    background-color: #086288;
    color: #FFFFFF;
    border: none;
    border-radius: 5px;
    padding: 5px 12px;
    font-weight: bold;
    font-size: 12px;
}
QPushButton[btnType="detail"]:hover {
    background-color: #064E6C;
}

QPushButton[btnType="edit"] {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
    border-radius: 5px;
    padding: 5px 12px;
    font-weight: bold;
    font-size: 12px;
}
QPushButton[btnType="edit"]:hover {
    background-color: #1D4ED8;
}

QPushButton[btnType="delete"] {
    background-color: #DC2626;
    color: #FFFFFF;
    border: none;
    border-radius: 5px;
    padding: 5px 12px;
    font-weight: bold;
    font-size: 12px;
}
QPushButton[btnType="delete"]:hover {
    background-color: #B91C1C;
}

QPushButton[btnType="qty"] {
    background-color: #334155;
    color: #FFFFFF;
    border: none;
    border-radius: 5px;
    padding: 0px;
    margin: 0px;
    min-width: 0px;
    min-height: 0px;
    font-weight: bold;
    font-size: 14px;
}
QPushButton[btnType="qty"]:hover {
    background-color: #1E293B;
}

/* =========================================
   SCROLLBAR MODERN & RAMPING
   ========================================= */
QScrollBar:vertical {
    background: #F1F5F9;
    width: 8px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #94A3B8;
    min-height: 24px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #64748B;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""


def terapkan_gaya_tombol(tombol, tipe: str):
    """Memberi style pada tombol dinamis tanpa merusak stylesheet global."""
    tombol.setProperty("btnType", tipe)
    tombol.style().unpolish(tombol)
    tombol.style().polish(tombol)