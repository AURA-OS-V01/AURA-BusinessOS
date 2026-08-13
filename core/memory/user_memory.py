
import json

from pathlib import Path

from typing import List

class UserMemory:

    """

    Persistent file-backed personal memory.

    Personal memory is isolated by user_id and must never share

    storage files with business memory.

    """

    def __init__(self, storage_dir="aura_platform/user_memory"):

        self.storage_dir = Path(storage_dir)

        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _get_path(self, user_id: str) -> Path:

        return self.storage_dir / f"{user_id}_memory.json"

    def retrieve_all(self, user_id: str) -> List[str]:

        filepath = self._get_path(user_id)

        if not filepath.exists():

            return []

        try:

            with open(filepath, "r", encoding="utf-8") as f:

                data = json.load(f)

        except (json.JSONDecodeError, OSError):

            return []

        if not isinstance(data, list):

            return []

        return [

            memory

            for memory in data

            if isinstance(memory, str)

        ]

    def retrieve(self, user_id: str, limit: int = 5) -> List[str]:

        memories = self.retrieve_all(user_id)

        return memories[-limit:]

    def store(self, user_id: str, memory: str) -> bool:

        memory = memory.strip()

        if not memory:

            return False

        memories = self.retrieve_all(user_id)

        normalized = memory.casefold()

        for existing in memories:

            if existing.strip().casefold() == normalized:

                return False

        memories.append(memory)

        with open(

            self._get_path(user_id),

            "w",

            encoding="utf-8",

        ) as f:

            json.dump(

                memories,

                f,

                indent=2,

                ensure_ascii=False,

            )

        return True

    def delete(self, user_id: str, memory: str) -> bool:

        normalized = memory.strip().casefold()

        if not normalized:

            return False

        memories = self.retrieve_all(user_id)

        remaining = [

            existing

            for existing in memories

            if existing.strip().casefold() != normalized

        ]

        if len(remaining) == len(memories):

            return False

        with open(

            self._get_path(user_id),

            "w",

            encoding="utf-8",

        ) as f:

            json.dump(

                remaining,

                f,

                indent=2,

                ensure_ascii=False,

            )

        return True

    def update(

        self,

        user_id: str,

        old_memory: str,

        new_memory: str,

    ) -> bool:

        old_normalized = old_memory.strip().casefold()

        new_memory = new_memory.strip()

        if not old_normalized or not new_memory:

            return False

        memories = self.retrieve_all(user_id)

        # Do not create duplicate personal memories.

        new_normalized = new_memory.casefold()

        for existing in memories:

            if (

                existing.strip().casefold() == new_normalized

                and existing.strip().casefold() != old_normalized

            ):

                return False

        updated = False

        result = []

        for existing in memories:

            if (

                not updated

                and existing.strip().casefold() == old_normalized

            ):

                result.append(new_memory)

                updated = True

            else:

                result.append(existing)

        if not updated:

            return False

        with open(

            self._get_path(user_id),

            "w",

            encoding="utf-8",

        ) as f:

            json.dump(

                result,

                f,

                indent=2,

                ensure_ascii=False,

            )

        return True

