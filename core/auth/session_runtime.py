
from __future__ import annotations

from typing import Optional

from core.auth.session_store import AURASessionStore

def resolve_session_user(

    store: AURASessionStore,

    token: Optional[str],

) -> Optional[str]:

    """

    Resolve an authenticated user from a server-side session token.

    A user_id supplied by browser/session state alone is never trusted.

    """

    if not token:

        return None

    session = store.get_session(token)

    if session is None:

        return None

    user_id = session.get("user_id")

    if not user_id:

        return None

    return user_id

def create_authenticated_session(

    store: AURASessionStore,

    user_id: str,

    remember_me: bool = False,

) -> str:

    return store.create_session(

        user_id=user_id,

        remember_me=remember_me,

    )

def logout_session(

    store: AURASessionStore,

    token: Optional[str],

) -> bool:

    if not token:

        return False

    return store.revoke_session(token)

