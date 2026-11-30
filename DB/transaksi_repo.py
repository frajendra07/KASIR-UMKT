from datetime import datetime, timedelta
from DB.base_db import BaseDB
from models.transaksi import ItemKeranjang, Transaksi


class TransaksiRepo(BaseDB):
    def generate_id_transaksi(self) -> str:
        """Membuat ID transaksi unik berformat TRX-YYYYMMDD-001."""
        tanggal_hari_ini = datetime.now().strftime("%Y%m%d")
        prefix = f"TRX-{tanggal_hari_ini}-"
        query = """
            SELECT id_transaksi FROM transaksi 
            WHERE id_transaksi LIKE ? 
            ORDER BY id_transaksi DESC LIMIT 1
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (f"{prefix}%",))
            row = cursor.fetchone()
            if row:
                try:
                    urut_akhir = int(row["id_transaksi"].split("-")[-1])
                    return f"{prefix}{urut_akhir + 1:03d}"
                except (IndexError, ValueError):
                    pass
            return f"{prefix}001"

    def simpan_transaksi(self, trx: Transaksi, items: list[ItemKeranjang]):
        query_trx = """
            INSERT INTO transaksi (
                id_transaksi, id_user, tanggal_waktu, subtotal, diskon,
                total_akhir, metode_bayar, no_referensi, uang_bayar, kembalian
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        query_detail = """
            INSERT INTO detail_transaksi (
                id_transaksi, kode_barang, harga_satuan, kuantitas, subtotal_barang
            ) VALUES (?, ?, ?, ?, ?)
        """
        query_potong_stok = """
            UPDATE barang 
            SET stok = stok - ? 
            WHERE kode_barang = ? AND stok >= ?
        """

        with self.get_connection() as conn:
            cursor = conn.cursor()
            # 1. Simpan header transaksi
            cursor.execute(
                query_trx,
                (
                    trx.id_transaksi,
                    trx.id_user,
                    trx.tanggal_waktu,
                    trx.subtotal,
                    trx.diskon,
                    trx.total_akhir,
                    trx.metode_bayar,
                    trx.no_referensi,
                    trx.uang_bayar,
                    trx.kembalian,
                ),
            )

            # 2. Simpan setiap item & kurangi stok barang
            for item in items:
                cursor.execute(
                    query_detail,
                    (
                        trx.id_transaksi,
                        item.barang.kode_barang,
                        item.harga_netto,
                        item.qty,
                        item.subtotal_bersih,
                    ),
                )
                cursor.execute(
                    query_potong_stok,
                    (item.qty, item.barang.kode_barang, item.qty),
                )
                if cursor.rowcount == 0:
                    raise ValueError(
                        f"Stok barang '{item.barang.nama_barang}' tidak mencukupi!"
                    )

            conn.commit()

    def get_struk_transaksi(self, id_transaksi: str):
        query_header = """
            SELECT t.*, u.nama AS nama_kasir
            FROM transaksi t
            LEFT JOIN user u ON t.id_user = u.id_user
            WHERE t.id_transaksi = ?
        """
        query_detail = """
            SELECT d.*, b.nama_barang
            FROM detail_transaksi d
            LEFT JOIN barang b ON d.kode_barang = b.kode_barang
            WHERE d.id_transaksi = ?
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query_header, (id_transaksi,))
            header = cursor.fetchone()
            if not header:
                return None, []

            cursor.execute(query_detail, (id_transaksi,))
            details = [dict(row) for row in cursor.fetchall()]
            return dict(header), details
        
    def get_riwayat_transaksi(self, start_date: str, end_date: str, keyword: str = ""):
        query = """
            SELECT 
                t.id_transaksi,
                t.tanggal_waktu,
                t.subtotal,
                t.diskon,
                t.total_akhir,
                t.metode_bayar,
                t.no_referensi,
                t.uang_bayar,
                t.kembalian,
                COALESCE(u.nama, t.id_user) AS nama_kasir,
                COALESCE(SUM(d.kuantitas), 0) AS total_item
            FROM transaksi t
            LEFT JOIN user u ON t.id_user = u.id_user
            LEFT JOIN detail_transaksi d ON t.id_transaksi = d.id_transaksi
            WHERE SUBSTR(t.tanggal_waktu, 1, 10) BETWEEN ? AND ?
            AND (
                t.id_transaksi LIKE ? 
                OR COALESCE(u.nama, t.id_user) LIKE ? 
                OR t.metode_bayar LIKE ?
            )
            GROUP BY t.id_transaksi
            ORDER BY t.tanggal_waktu DESC
        """
        param = f"%{keyword}%"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (start_date, end_date, param, param, param))
            return [dict(row) for row in cursor.fetchall()]
        
        
    #==========================#
    #   MILIK DASHBOARD        #
    #==========================#
    
    def get_dashboard_summary(self) -> dict:
        hari_ini = datetime.now()
        daftar_7_hari = [
            (hari_ini - timedelta(days=i)).strftime("%Y-%m-%d")
            for i in range(6, -1, -1)
        ]
        batas_awal = daftar_7_hari[0]

        with self.get_connection() as conn:
            cursor = conn.cursor()

            # 1. Total Pendapatan & Total Transaksi
            cursor.execute(
                "SELECT COUNT(*) AS jml_trx, COALESCE(SUM(total_akhir), 0) AS total_omzet FROM transaksi"
            )
            row_kpi = cursor.fetchone()
            total_transaksi = row_kpi["jml_trx"] if row_kpi else 0
            total_pendapatan = row_kpi["total_omzet"] if row_kpi else 0

            # 2. Transaksi Terakhir (8 terbaru)
            cursor.execute(
                """
                SELECT t.id_transaksi, t.tanggal_waktu, t.total_akhir, t.metode_bayar,
                    COALESCE(u.nama, t.id_user) AS nama_kasir
                FROM transaksi t
                LEFT JOIN user u ON t.id_user = u.id_user
                ORDER BY t.tanggal_waktu DESC
                LIMIT 8
                """
            )
            transaksi_terakhir = [dict(r) for r in cursor.fetchall()]

            # 3. Produk Terlaris (Top 5)
            cursor.execute(
                """
                SELECT d.kode_barang,
                    COALESCE(b.nama_barang, d.kode_barang) AS nama_barang,
                    SUM(d.kuantitas) AS total_terjual
                FROM detail_transaksi d
                LEFT JOIN barang b ON d.kode_barang = b.kode_barang
                GROUP BY d.kode_barang
                ORDER BY total_terjual DESC
                LIMIT 5
                """
            )
            produk_terlaris = [dict(r) for r in cursor.fetchall()]

            # 4. Stok Menipis (stok <= 10)
            cursor.execute(
                """
                SELECT kode_barang, nama_barang, stok
                FROM barang
                WHERE stok <= 10
                ORDER BY stok ASC, nama_barang ASC
                LIMIT 10
                """
            )
            stok_menipis = [dict(r) for r in cursor.fetchall()]

            # 5. Tren Penjualan 7 Hari Terakhir
            cursor.execute(
                """
                SELECT SUBSTR(tanggal_waktu, 1, 10) AS tanggal,
                    COALESCE(SUM(total_akhir), 0) AS omzet
                FROM transaksi
                WHERE SUBSTR(tanggal_waktu, 1, 10) >= ?
                GROUP BY SUBSTR(tanggal_waktu, 1, 10)
                """,
                (batas_awal,),
            )
            map_omzet = {r["tanggal"]: r["omzet"] for r in cursor.fetchall()}
            tren_7_hari = [
                {"tanggal": tgl, "omzet": map_omzet.get(tgl, 0)}
                for tgl in daftar_7_hari
            ]

            # 6. Rekap Metode Pembayaran
            cursor.execute(
                """
                SELECT metode_bayar, COALESCE(SUM(total_akhir), 0) AS total
                FROM transaksi
                GROUP BY metode_bayar
                """
            )
            rekap_metode = {r["metode_bayar"]: r["total"] for r in cursor.fetchall()}

            return {
                "total_pendapatan": total_pendapatan,
                "total_transaksi": total_transaksi,
                "transaksi_terakhir": transaksi_terakhir,
                "produk_terlaris": produk_terlaris,
                "stok_menipis": stok_menipis,
                "tren_7_hari": tren_7_hari,
                "rekap_metode": rekap_metode,
            }