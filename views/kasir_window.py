import os
from PyQt5 import uic
from views.base_window import BaseWindow
from views.kasir_mixin import KasirMixin


class KasirWindow(BaseWindow, KasirMixin):
    def __init__(self, db, user_data):
        super().__init__(db, user_data)
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ui_path = os.path.join(base_dir, "ui", "kasir.ui")
        uic.loadUi(ui_path, self)

        self.init_common_ui()
        self.setup_kasir()