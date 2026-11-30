from datetime import datetime
from models.barang import Barang


class ItemKeranjang:
    def __init__(self, barang: Barang, qty: int = 1):
        self.barang = barang
        self.qty = int(qty)

    @property
    def harga_normal(self) -> int:
        return self.barang.harga_jual

    @property
    def diskon_satuan(self) -> int:
        return self.barang.diskon

    @property
    def harga_netto(self) -> int:
        return max(0, self.barang.harga_jual - self.barang.diskon)

    @property
    def subtotal_kotor(self) -> int:
        return self.harga_normal * self.qty

    @property
    def total_diskon(self) -> int:
        return self.diskon_satuan * self.qty

    @property
    def subtotal_bersih(self) -> int:
        return self.harga_netto * self.qty


class Transaksi:
    def __init__(
        self,
        id_transaksi: str,
        id_user: str,
        subtotal: int,
        diskon: int,
        total_akhir: int,
        metode_bayar: str,
        uang_bayar: int,
        kembalian: int,
        no_referensi: str = "-",
        tanggal_waktu: str = None,
    ):
        self.id_transaksi = id_transaksi
        self.id_user = id_user
        self.tanggal_waktu = tanggal_waktu or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.subtotal = int(subtotal)
        self.diskon = int(diskon)
        self.total_akhir = int(total_akhir)
        self.metode_bayar = metode_bayar
        self.no_referensi = no_referensi.strip() if no_referensi and no_referensi.strip() else "-"
        self.uang_bayar = int(uang_bayar)
        self.kembalian = int(kembalian)