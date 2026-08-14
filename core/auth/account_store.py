
import hashlib

import hmac

import json

import re

import secrets

from pathlib import Path

from typing import Optional

from uuid import uuid4

from core.auth.account import AURAAccount

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

class AURAAccountStore:

    def __init__(

        self,

        storage_dir: str = "aura_platform/accounts",

    ):

        self.storage_dir = Path(storage_dir)

        self.storage_dir.mkdir(

            parents=True,

            exist_ok=True,

        )

    def _account_path(

        self,

        account_id: str,

    ) -> Path:

        return (

            self.storage_dir

            / f"{account_id}.json"

        )

    def _hash_password(

        self,

        password: str,

        salt_hex: str,

    ) -> str:

        salt = bytes.fromhex(salt_hex)

        derived = hashlib.pbkdf2_hmac(

            "sha256",

            password.encode("utf-8"),

            salt,

            310000,

        )

        return derived.hex()

    def find_by_email(

        self,

        email: str,

    ) -> Optional[AURAAccount]:

        normalized = email.strip().casefold()

        for path in self.storage_dir.glob("*.json"):

            try:

                with open(path, "r") as file:

                    data = json.load(file)

                account = AURAAccount.from_dict(

                    data

                )

                if (

                    account.email

                    .strip()

                    .casefold()

                    == normalized

                ):

                    return account

            except (

                json.JSONDecodeError,

                KeyError,

                TypeError,

            ):

                continue

        return None

    def create_account(

        self,

        email: str,

        password: str,

        user_id: str,

        remember_me: bool = False,

    ) -> AURAAccount:

        email = email.strip().casefold()

        if not email or len(email) > 254 or EMAIL_PATTERN.fullmatch(email) is None:

            raise ValueError(

                "Enter a valid email address."

            )

        if len(password) < 8:

            raise ValueError(

                "Password must be at least 8 characters."

            )

        if self.find_by_email(email):

            raise ValueError(

                "An account with this email already exists."

            )

        salt_hex = secrets.token_hex(16)

        account = AURAAccount(

            account_id=str(uuid4()),

            email=email,

            password_hash=self._hash_password(

                password,

                salt_hex,

            ),

            password_salt=salt_hex,

            user_id=user_id,

            remember_me=remember_me,

        )

        path = self._account_path(account.account_id)
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(
            json.dumps(account.to_dict(), indent=2),
            encoding="utf-8",
        )
        temporary.replace(path)
        try:
            path.chmod(0o600)
        except OSError:
            pass

        return account

    def authenticate(

        self,

        email: str,

        password: str,

    ) -> Optional[AURAAccount]:

        account = self.find_by_email(email)

        if account is None:

            return None

        supplied_hash = self._hash_password(

            password,

            account.password_salt,

        )

        if hmac.compare_digest(

            supplied_hash,

            account.password_hash,

        ):

            return account

        return None
