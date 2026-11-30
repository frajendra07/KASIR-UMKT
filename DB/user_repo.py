from DB.base_db import BaseDB
from models.user import User


class UserRepo(BaseDB):
    def cek_login(self, username, password):
        query = """
            SELECT id_user, username, role, nama, status 
            FROM user 
            WHERE username = ? AND password = ?
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (username, password))
            row = cursor.fetchone()
            return dict(row) if row else None
        
    def generate_id_user(self) -> str:
        """Membuat ID user otomatis berformat USR-001, USR-002, dst."""
        query = "SELECT id_user FROM user WHERE id_user LIKE 'USR-%' ORDER BY id_user DESC LIMIT 1"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            row = cursor.fetchone()
            if row:
                try:
                    nomor = int(row["id_user"].split("-")[-1])
                    return f"USR-{nomor + 1:03d}"
                except (IndexError, ValueError):
                    pass
            return "USR-001"

    def get_all_users(self, keyword: str = "") -> list[User]:
        if keyword:
            query = """
                SELECT * FROM user 
                WHERE id_user LIKE ? OR nama LIKE ? OR username LIKE ? OR role LIKE ?
                ORDER BY id_user ASC
            """
            param = f"%{keyword}%"
            params = (param, param, param, param)
        else:
            query = "SELECT * FROM user ORDER BY id_user ASC"
            params = ()

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [User.from_dict(dict(row)) for row in cursor.fetchall()]

    def get_user_by_id(self, id_user: str):
        query = "SELECT * FROM user WHERE id_user = ?"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (id_user,))
            row = cursor.fetchone()
            return User.from_dict(dict(row)) if row else None

    def tambah_user(self, user: User):
        query = """
            INSERT INTO user (id_user, username, password, role, nama, status)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        with self.get_connection() as conn:
            conn.execute(
                query,
                (user.id_user, user.username, user.password, user.role, user.nama, user.status),
            )
            conn.commit()

    def update_user(self, user: User, ubah_password: bool = True):
        with self.get_connection() as conn:
            if ubah_password:
                query = """
                    UPDATE user 
                    SET username = ?, password = ?, role = ?, nama = ?, status = ?
                    WHERE id_user = ?
                """
                params = (user.username, user.password, user.role, user.nama, user.status, user.id_user)
            else:
                query = """
                    UPDATE user 
                    SET username = ?, role = ?, nama = ?, status = ?
                    WHERE id_user = ?
                """
                params = (user.username, user.role, user.nama, user.status, user.id_user)

            conn.execute(query, params)
            conn.commit()

    def hapus_user(self, id_user: str):
        query = "DELETE FROM user WHERE id_user = ?"
        with self.get_connection() as conn:
            conn.execute(query, (id_user,))
            conn.commit()