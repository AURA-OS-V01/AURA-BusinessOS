import json
from pathlib import Path
from typing import List

class BusinessMemory:
    """Provides isolated, persistent file-based memory storage for each business entity."""
    
    def __init__(self, storage_dir="aura_platform/workspaces"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _get_path(self, business_id: str) -> Path:
        return self.storage_dir / f"{business_id}_memory.json"

    def store(self, business_id: str, insight: str):
        """Appends a new verified operational lesson or customer pattern to business memory."""
        filepath = self._get_path(business_id)
        memories = self.retrieve_all(business_id)
        if insight not in memories:
            memories.append(insight)
            with open(filepath, "w") as f:
                json.dump(memories, f, indent=2)

    def delete(

        self,

        business_id: str,

        insight: str,

    ) -> bool:

        """Delete an exact business memory."""

        filepath = self._get_path(business_id)

        memories = self.retrieve_all(business_id)

        normalized = insight.strip().casefold()

        remaining = [

            memory

            for memory in memories

            if memory.strip().casefold() != normalized

        ]

        if len(remaining) == len(memories):

            return False

        with open(filepath, "w") as f:

            json.dump(remaining, f, indent=2)

        return True

    def update(

        self,

        business_id: str,

        old_insight: str,

        new_insight: str,

    ) -> bool:

        """Replace an exact business memory."""

        filepath = self._get_path(business_id)

        memories = self.retrieve_all(business_id)

        old_normalized = old_insight.strip().casefold()

        new_insight = new_insight.strip()

        if not old_normalized or not new_insight:

            return False

        updated = False

        new_memories = []

        for memory in memories:

            if (

                not updated

                and isinstance(memory, str)

                and memory.strip().casefold() == old_normalized

            ):

                new_memories.append(new_insight)

                updated = True

            else:

                new_memories.append(memory)

        if not updated:

            return False

        with open(filepath, "w") as f:

            json.dump(new_memories, f, indent=2)

        return True

    def retrieve(self, business_id: str, limit: int = 5) -> List[str]:
        """Retrieves recent memories for strategic context."""
        memories = self.retrieve_all(business_id)
        return memories[-limit:]

    def retrieve_all(self, business_id: str) -> List[str]:
        filepath = self._get_path(business_id)
        if not filepath.exists():
            return []
        with open(filepath, "r") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
