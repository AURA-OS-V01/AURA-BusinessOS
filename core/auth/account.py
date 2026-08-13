
from dataclasses import dataclass, asdict

@dataclass

class AURAAccount:

    account_id: str

    email: str

    password_hash: str

    password_salt: str

    user_id: str

    remember_me: bool = False

    def to_dict(self):

        return asdict(self)

    @classmethod

    def from_dict(cls, data: dict):

        return cls(

            account_id=data["account_id"],

            email=data["email"],

            password_hash=data["password_hash"],

            password_salt=data["password_salt"],

            user_id=data["user_id"],

            remember_me=data.get("remember_me", False),

        )

