"""Browser persistence bridge for AURA's remembered server sessions.

The server remains authoritative: the browser stores only an opaque session
token, while expiry and revocation are checked by AURASessionStore.
"""

from __future__ import annotations

import json

import streamlit as st


COOKIE_NAME = "aura_remembered_session"
COOKIE_MAX_AGE_SECONDS = 30 * 24 * 60 * 60


def remembered_token_from_request() -> str | None:
    try:
        value = st.context.cookies.get(COOKIE_NAME)
    except Exception:
        return None
    return str(value).strip() if value else None


def queue_remembered_session(token: str | None):
    st.session_state["_aura_browser_cookie_action"] = token or ""


def render_queued_cookie_action():
    if "_aura_browser_cookie_action" not in st.session_state:
        return
    token = st.session_state.pop("_aura_browser_cookie_action")
    if token:
        cookie = (
            f"{COOKIE_NAME}={token}; Max-Age={COOKIE_MAX_AGE_SECONDS}; "
            "Path=/; Secure; SameSite=Strict"
        )
    else:
        cookie = f"{COOKIE_NAME}=; Max-Age=0; Path=/; Secure; SameSite=Strict"
    encoded = json.dumps(cookie)
    st.html(
        f"<script>document.cookie={encoded};</script>",
        unsafe_allow_javascript=True,
    )
