
import json

import secrets

from pathlib import Path

from typing import Optional

class AURASessionStore:

    def __init__(

        self,

        storage_path: str = "aura_platform/session.json",

    ):

        self.storage_path = Path(storage_path)

        self.storage_path.parent.mkdir(

            parents=True,

            exist_ok=True,

        )

    def create_session(

        self,

        user_id: str,

        remember_me: bool,

    ) -> str:

        token = secrets.token_urlsafe(32)

        data = {

            "token": token,

            "user_id": user_id,

            "remember_me": remember_me,

        }

        with open(self.storage_path, "w") as file:

            json.dump(data, file, indent=2)

        return token

    def load_session(self) -> Optional[dict]:

        if not self.storage_path.exists():

            return None

        try:

            with open(self.storage_path, "r") as file:

                return json.load(file)

        except (

            json.JSONDecodeError,

            TypeError,

        ):

            return None

    def clear_session(self) -> None:

        if self.storage_path.exists():

            self.storage_path.unlink()

