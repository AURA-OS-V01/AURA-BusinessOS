
from __future__ import annotations

import hashlib

import json

import secrets

from datetime import datetime, timedelta, timezone

from pathlib import Path

from typing import Optional

class AURASessionStore:

    """

    Server-side AURA session store.

    Security properties:

    - one record per session

    - raw session tokens are never stored on disk

    - sessions expire

    - sessions can be individually revoked

    - sessions are isolated by user_id

    File-backed storage is suitable for the current single-instance

    AURA v1 architecture. The public API is intentionally compatible

    with a future database-backed session implementation.

    """

    SESSION_TTL_HOURS = 12

    REMEMBERED_SESSION_TTL_DAYS = 30

    def __init__(

        self,

        storage_dir: str = "aura_platform/sessions",

    ):

        self.storage_dir = Path(storage_dir)

        self.storage_dir.mkdir(

            parents=True,

            exist_ok=True,

        )

    @staticmethod

    def _now() -> datetime:

        return datetime.now(timezone.utc)

    @staticmethod

    def _hash_token(token: str) -> str:

        return hashlib.sha256(

            token.encode("utf-8")

        ).hexdigest()

    def _session_path(

        self,

        token_hash: str,

    ) -> Path:

        return self.storage_dir / f"{token_hash}.json"

    def create_session(

        self,

        user_id: str,

        remember_me: bool = False,

    ) -> str:

        if not user_id:

            raise ValueError(

                "Session requires a valid user_id."

            )

        token = secrets.token_urlsafe(48)

        token_hash = self._hash_token(token)

        now = self._now()

        if remember_me:

            expires_at = now + timedelta(

                days=self.REMEMBERED_SESSION_TTL_DAYS

            )

        else:

            expires_at = now + timedelta(

                hours=self.SESSION_TTL_HOURS

            )

        record = {

            "token_hash": token_hash,

            "user_id": user_id,

            "remember_me": bool(remember_me),

            "created_at": now.isoformat(),

            "expires_at": expires_at.isoformat(),

            "revoked": False,

        }

        temp_path = self._session_path(

            token_hash

        ).with_suffix(".json.tmp")

        temp_path.write_text(

            json.dumps(

                record,

                indent=2,

            ),

            encoding="utf-8",

        )

        temp_path.replace(

            self._session_path(token_hash)

        )

        try:
            self._session_path(token_hash).chmod(0o600)
        except OSError:
            pass

        return token

    def get_session(

        self,

        token: str,

    ) -> Optional[dict]:

        if not token:

            return None

        token_hash = self._hash_token(token)

        path = self._session_path(token_hash)

        if not path.exists():

            return None

        try:

            data = json.loads(

                path.read_text(

                    encoding="utf-8"

                )

            )

        except (

            json.JSONDecodeError,

            OSError,

            TypeError,

        ):

            return None

        if data.get("token_hash") != token_hash:

            return None

        if data.get("revoked") is True:

            return None

        expires_at_raw = data.get(

            "expires_at"

        )

        if not expires_at_raw:

            return None

        try:

            expires_at = datetime.fromisoformat(

                expires_at_raw

            )

        except ValueError:

            return None

        if expires_at.tzinfo is None:

            expires_at = expires_at.replace(

                tzinfo=timezone.utc

            )

        if expires_at <= self._now():

            self.revoke_session(token)

            return None

        return {

            "user_id": data.get("user_id"),

            "remember_me": bool(

                data.get("remember_me", False)

            ),

            "created_at": data.get(

                "created_at"

            ),

            "expires_at": expires_at_raw,

        }

    def revoke_session(

        self,

        token: str,

    ) -> bool:

        if not token:

            return False

        token_hash = self._hash_token(token)

        path = self._session_path(token_hash)

        if not path.exists():

            return False

        try:

            data = json.loads(

                path.read_text(

                    encoding="utf-8"

                )

            )

        except (

            json.JSONDecodeError,

            OSError,

            TypeError,

        ):

            return False

        data["revoked"] = True

        path.write_text(

            json.dumps(

                data,

                indent=2,

            ),

            encoding="utf-8",

        )

        return True

    def revoke_user_sessions(

        self,

        user_id: str,

    ) -> int:

        revoked = 0

        for path in self.storage_dir.glob(

            "*.json"

        ):

            try:

                data = json.loads(

                    path.read_text(

                        encoding="utf-8"

                    )

                )

            except (

                json.JSONDecodeError,

                OSError,

                TypeError,

            ):

                continue

            if (

                data.get("user_id") == user_id

                and data.get("revoked")

                is not True

            ):

                data["revoked"] = True

                path.write_text(

                    json.dumps(

                        data,

                        indent=2,

                    ),

                    encoding="utf-8",

                )

                revoked += 1

        return revoked

    def cleanup_expired_sessions(

        self,

    ) -> int:

        removed = 0

        now = self._now()

        for path in self.storage_dir.glob(

            "*.json"

        ):

            try:

                data = json.loads(

                    path.read_text(

                        encoding="utf-8"

                    )

                )

                expires_at = (

                    datetime.fromisoformat(

                        data["expires_at"]

                    )

                )

                if expires_at.tzinfo is None:

                    expires_at = (

                        expires_at.replace(

                            tzinfo=timezone.utc

                        )

                    )

                if (

                    expires_at <= now

                    or data.get("revoked")

                    is True

                ):

                    path.unlink()

                    removed += 1

            except (

                json.JSONDecodeError,

                KeyError,

                OSError,

                TypeError,

                ValueError,

            ):

                continue

        return removed
