from DB.base_db import BaseDB


class SettingRepo(BaseDB):
    def get_pengaturan(self) -> dict:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT OR IGNORE INTO pengaturan (id_setting) VALUES (1)")
            conn.commit()

            cursor.execute("SELECT * FROM pengaturan WHERE id_setting = 1")
            row = cursor.fetchone()
            if row:
                return dict(row)

            return {
                "id_setting": 1,
                "nama_toko": "KASIR UMKT",
                "alamat": "-",
                "telepon": "-",
                "footer_struk": "Terima kasih telah berbelanja!",
                "model_printer": "Default Printer",
            }

    def simpan_pengaturan(
        self,
        nama_toko: str,
        alamat: str,
        telepon: str,
        footer_struk: str,
        model_printer: str,
    ):
        query = """
            INSERT OR REPLACE INTO pengaturan (
                id_setting, nama_toko, alamat, telepon, footer_struk, model_printer
            ) VALUES (1, ?, ?, ?, ?, ?)
        """
        with self.get_connection() as conn:
            conn.execute(
                query,
                (
                    nama_toko.strip(),
                    alamat.strip() or "-",
                    telepon.strip() or "-",
                    footer_struk.strip() or "Terima kasih telah berbelanja!",
                    model_printer.strip() or "Default Printer",
                ),
            )
            conn.commit()