from dataclasses import dataclass


@dataclass(eq=False)
class User:
    user_id: int
    username: str
    role: str
    password_hash: str
    salt: str
    full_name: str = ""
    id_number: str = ""
    email: str = ""
    birthdate: str = ""
    city: str = ""
    contact: str = ""
    photo_filename: str = ""

    @property
    def is_admin(self) -> bool:
        return self.role.strip().lower() == "admin"
