from DB.base_db import BaseDB
from models.barang import Barang


class BarangRepo(BaseDB):
    def get_stok_krisis(self, batas_aman=5):
        query = """
            SELECT kode_barang, nama_barang, stok 
            FROM barang 
            WHERE stok <= ? 
            ORDER BY stok ASC
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (batas_aman,))
            return [dict(row) for row in cursor.fetchall()]

    def get_all_kategori(self):
        query = "SELECT nama_kategori FROM kategori ORDER BY id_kategori ASC"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            return [row["nama_kategori"] for row in cursor.fetchall()]

    def get_all_barang(self, keyword=""):
        query = """
            SELECT kode_barang, nama_barang, kategori, harga_modal, harga_jual, diskon, stok
            FROM barang
            WHERE kode_barang LIKE ? OR nama_barang LIKE ? OR kategori LIKE ?
            ORDER BY nama_barang ASC
        """
        param = f"%{keyword}%"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (param, param, param))
            return [Barang.from_dict(dict(row)) for row in cursor.fetchall()]

    def get_barang_by_kode(self, kode_barang):
        query = "SELECT * FROM barang WHERE kode_barang = ?"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (kode_barang,))
            row = cursor.fetchone()
            return Barang.from_dict(dict(row)) if row else None

    def tambah_barang(self, barang: Barang):
        query = """
            INSERT INTO barang (kode_barang, nama_barang, kategori, harga_modal, harga_jual, diskon, stok)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        with self.get_connection() as conn:
            conn.execute(
                query,
                (
                    barang.kode_barang,
                    barang.nama_barang,
                    barang.kategori,
                    barang.harga_modal,
                    barang.harga_jual,
                    barang.diskon,
                    barang.stok,
                ),
            )
            conn.commit()

    def update_barang(self, barang: Barang):
        query = """
            UPDATE barang
            SET nama_barang = ?, kategori = ?, harga_modal = ?, harga_jual = ?, diskon = ?, stok = ?
            WHERE kode_barang = ?
        """
        with self.get_connection() as conn:
            conn.execute(
                query,
                (
                    barang.nama_barang,
                    barang.kategori,
                    barang.harga_modal,
                    barang.harga_jual,
                    barang.diskon,
                    barang.stok,
                    barang.kode_barang,
                ),
            )
            conn.commit()

    def hapus_barang(self, kode_barang):
        query = "DELETE FROM barang WHERE kode_barang = ?"
        with self.get_connection() as conn:
            conn.execute(query, (kode_barang,))
            conn.commit()

    def generate_kode_barang(self):
        query = "SELECT kode_barang FROM barang WHERE kode_barang LIKE 'BRG-%' ORDER BY kode_barang DESC LIMIT 1"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            row = cursor.fetchone()
            if row:
                try:
                    nomor_akhir = int(row["kode_barang"].split("-")[1])
                    return f"BRG-{nomor_akhir + 1:03d}"
                except (IndexError, ValueError):
                    pass
            return "BRG-001"
        
    def tambah_kategori(self, nama_kategori: str):
        nama_bersih = nama_kategori.strip().lower()
        # Cek agar tidak duplikat (misal 'Makanan' vs 'makanan')
        cek_query = "SELECT 1 FROM kategori WHERE LOWER(nama_kategori) = ?"
        insert_query = "INSERT INTO kategori (nama_kategori) VALUES (?)"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(cek_query, (nama_bersih,))
            if not cursor.fetchone():
                conn.execute(insert_query, (nama_bersih,))
                conn.commit()
        return nama_bersih