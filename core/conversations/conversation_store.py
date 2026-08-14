
from __future__ import annotations

import json

from dataclasses import asdict, dataclass, field

from datetime import datetime, timezone

from pathlib import Path

from typing import List, Optional

from uuid import uuid4

@dataclass

class Conversation:

    id: str

    user_id: str

    business_id: str

    title: str

    messages: List[dict] = field(default_factory=list)

    created_at: str = ""

    updated_at: str = ""

    last_interaction_id: Optional[str] = None

class ConversationStore:

    """

    Persistent conversation storage.

    Each user's conversations are isolated into their own file.

    This is the first persistence layer; the API is intentionally

    storage-backend agnostic so we can move to PostgreSQL later

    without rewriting the chat layer.

    """

    def __init__(

        self,

        storage_dir="aura_platform/conversations",

    ):

        self.storage_dir = Path(storage_dir)

        self.storage_dir.mkdir(

            parents=True,

            exist_ok=True,

        )

    @staticmethod

    def _now() -> str:

        return datetime.now(

            timezone.utc

        ).isoformat()

    @staticmethod

    def _safe_id(value: str) -> str:

        safe = "".join(

            c if c.isalnum() or c in "-_" else "_"

            for c in value

        )

        if not safe:

            raise ValueError("Invalid identifier.")

        return safe

    def _user_path(

        self,

        user_id: str,

    ) -> Path:

        return (

            self.storage_dir

            / f"{self._safe_id(user_id)}.json"

        )

    def _load_raw(

        self,

        user_id: str,

    ) -> List[dict]:

        path = self._user_path(user_id)

        if not path.exists():

            return []

        try:

            data = json.loads(

                path.read_text(

                    encoding="utf-8"

                )

            )

        except (

            json.JSONDecodeError,

            OSError,

        ):

            return []

        if not isinstance(data, list):

            return []

        return data

    def _save_raw(

        self,

        user_id: str,

        conversations: List[dict],

    ) -> None:

        path = self._user_path(user_id)

        temp_path = path.with_suffix(

            ".json.tmp"

        )

        temp_path.write_text(

            json.dumps(

                conversations,

                indent=2,

                ensure_ascii=False,

            ),

            encoding="utf-8",

        )

        temp_path.replace(path)

    @staticmethod

    def _from_dict(

        data: dict,

    ) -> Conversation:

        return Conversation(

            id=data["id"],

            user_id=data["user_id"],

            business_id=data["business_id"],

            title=data.get(

                "title",

                "New conversation",

            ),

            messages=list(

                data.get("messages", [])

            ),

            created_at=data.get(

                "created_at",

                "",

            ),

            updated_at=data.get(

                "updated_at",

                "",

            ),

            last_interaction_id=data.get(

                "last_interaction_id"

            ),

        )

    def create(

        self,

        user_id: str,

        business_id: str,

        title: str = "New conversation",

    ) -> Conversation:

        now = self._now()

        conversation = Conversation(

            id=str(uuid4()),

            user_id=user_id,

            business_id=business_id,

            title=title,

            created_at=now,

            updated_at=now,

        )

        conversations = self._load_raw(

            user_id

        )

        conversations.append(

            asdict(conversation)

        )

        self._save_raw(

            user_id,

            conversations,

        )

        return conversation

    def get(

        self,

        user_id: str,

        conversation_id: str,

    ) -> Optional[Conversation]:

        for item in self._load_raw(

            user_id

        ):

            if item.get("id") == conversation_id:

                return self._from_dict(

                    item

                )

        return None

    def list_for_user(

        self,

        user_id: str,

        business_id: Optional[str] = None,

    ) -> List[Conversation]:

        conversations = [

            self._from_dict(item)

            for item in self._load_raw(

                user_id

            )

            if (

                business_id is None

                or item.get("business_id")

                == business_id

            )

        ]

        return sorted(

            conversations,

            key=lambda c: c.updated_at,

            reverse=True,

        )

    def append_message(

        self,

        user_id: str,

        conversation_id: str,

        role: str,

        content: str,

        hidden: bool = False,

    ) -> Conversation:

        if role not in {

            "user",

            "assistant",

            "system",

        }:

            raise ValueError(

                "Invalid conversation role."

            )

        content = content.strip()

        if not content:

            raise ValueError(

                "Message content cannot be empty."

            )

        conversations = self._load_raw(

            user_id

        )

        for item in conversations:

            if item.get("id") != conversation_id:

                continue

            message = {

                "role": role,

                "content": content,

                "created_at": self._now(),

            }

            if hidden:

                message["hidden"] = True

            item.setdefault(

                "messages",

                []

            ).append(message)

            item["updated_at"] = self._now()

            self._save_raw(

                user_id,

                conversations,

            )

            return self._from_dict(

                item

            )

        raise KeyError(

            "Conversation not found."

        )

    def set_last_interaction_id(

        self,

        user_id: str,

        conversation_id: str,

        interaction_id: Optional[str],

    ) -> Conversation:

        conversations = self._load_raw(

            user_id

        )

        for item in conversations:

            if item.get("id") != conversation_id:

                continue

            item["last_interaction_id"] = (

                interaction_id

            )

            item["updated_at"] = self._now()

            self._save_raw(

                user_id,

                conversations,

            )

            return self._from_dict(

                item

            )

        raise KeyError(

            "Conversation not found."

        )

    def rename(

        self,

        user_id: str,

        conversation_id: str,

        title: str,

    ) -> Conversation:

        title = title.strip()

        if not title:

            raise ValueError(

                "Conversation title cannot be empty."

            )

        conversations = self._load_raw(

            user_id

        )

        for item in conversations:

            if item.get("id") != conversation_id:

                continue

            item["title"] = title

            item["updated_at"] = self._now()

            self._save_raw(

                user_id,

                conversations,

            )

            return self._from_dict(

                item

            )

        raise KeyError(

            "Conversation not found."

        )

    def delete(

        self,

        user_id: str,

        conversation_id: str,

    ) -> bool:

        conversations = self._load_raw(

            user_id

        )

        remaining = [

            item

            for item in conversations

            if item.get("id")

            != conversation_id

        ]

        if len(remaining) == len(

            conversations

        ):

            return False

        self._save_raw(

            user_id,

            remaining,

        )

        return True
