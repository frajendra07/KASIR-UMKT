class User:
    def __init__(
        self,
        id_user: str,
        username: str,
        password: str,
        role: str,
        nama: str,
        status: str = "Aktif",
    ):
        self.id_user = id_user
        self.username = username
        self.password = password
        self.role = role
        self.nama = nama
        self.status = status

    def is_aktif(self) -> bool:
        return self.status == "Aktif"

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            id_user=data["id_user"],
            username=data["username"],
            password=data["password"],
            role=data["role"],
            nama=data["nama"],
            status=data.get("status", "Aktif"),
        )