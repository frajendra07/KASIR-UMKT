class Barang:
    def __init__(
        self,
        kode_barang: str,
        nama_barang: str,
        kategori: str,
        harga_modal: int,
        harga_jual: int,
        diskon: int = 0,
        stok: int = 0,
    ):
        self.kode_barang = kode_barang
        self.nama_barang = nama_barang
        self.kategori = kategori
        self.harga_modal = int(harga_modal)
        self.harga_jual = int(harga_jual)
        self.diskon = int(diskon)
        self.stok = int(stok)

    def is_stok_krisis(self, batas_aman: int = 5) -> bool:
        return self.stok <= batas_aman

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            kode_barang=data["kode_barang"],
            nama_barang=data["nama_barang"],
            kategori=data["kategori"],
            harga_modal=data["harga_modal"],
            harga_jual=data["harga_jual"],
            diskon=data.get("diskon", 0),
            stok=data["stok"],
        )