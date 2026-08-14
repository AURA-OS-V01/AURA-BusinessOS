
import json

from pathlib import Path

from typing import Optional

from core.user.user_profile import AURAUserProfile

class AURAUserProfileStore:

    """Persistent storage for AURA user identity and onboarding state."""

    def __init__(

        self,

        storage_dir: str = "aura_platform/users",

    ):

        self.storage_dir = Path(storage_dir)

        self.storage_dir.mkdir(

            parents=True,

            exist_ok=True,

        )

    def _get_path(

        self,

        user_id: str,

    ) -> Path:

        return (

            self.storage_dir

            / f"{user_id}_profile.json"

        )

    def save(

        self,

        profile: AURAUserProfile,

    ) -> None:

        path = self._get_path(

            profile.user_id

        )
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(
            json.dumps(profile.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        temporary.replace(path)

    def load(

        self,

        user_id: str,

    ) -> Optional[AURAUserProfile]:

        path = self._get_path(user_id)

        if not path.exists():

            return None

        try:

            with open(path, "r", encoding="utf-8") as file:

                data = json.load(file)

            return AURAUserProfile.from_dict(

                data

            )

        except (

            json.JSONDecodeError,

            KeyError,

            TypeError,

        ):

            return None

    def exists(

        self,

        user_id: str,

    ) -> bool:

        return self._get_path(

            user_id

        ).exists()
