from DB.barang_repo import BarangRepo
from DB.transaksi_repo import TransaksiRepo
from DB.user_repo import UserRepo
from DB.setting_repo import SettingRepo

class DatabaseManager(UserRepo, BarangRepo, TransaksiRepo, SettingRepo):
    """Menggabungkan seluruh repository database ke dalam satu pintu akses."""
    pass