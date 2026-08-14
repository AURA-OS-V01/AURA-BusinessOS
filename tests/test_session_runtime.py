
from core.auth.session_runtime import (

    create_authenticated_session,

    logout_session,

    resolve_session_user,

)

from core.auth.session_store import AURASessionStore

def test_browser_token_resolves_authenticated_user(

    tmp_path,

):

    store = AURASessionStore(

        tmp_path / "sessions"

    )

    token = create_authenticated_session(

        store,

        "user_a",

    )

    assert (

        resolve_session_user(

            store,

            token,

        )

        == "user_a"

    )

def test_missing_token_is_not_authenticated(

    tmp_path,

):

    store = AURASessionStore(

        tmp_path / "sessions"

    )

    assert (

        resolve_session_user(

            store,

            None,

        )

        is None

    )

def test_fake_token_is_not_authenticated(

    tmp_path,

):

    store = AURASessionStore(

        tmp_path / "sessions"

    )

    assert (

        resolve_session_user(

            store,

            "fake-session-token",

        )

        is None

    )

def test_logout_revokes_browser_session(

    tmp_path,

):

    store = AURASessionStore(

        tmp_path / "sessions"

    )

    token = create_authenticated_session(

        store,

        "user_a",

    )

    assert logout_session(

        store,

        token,

    ) is True

    assert (

        resolve_session_user(

            store,

            token,

        )

        is None

    )

def test_logging_out_one_session_does_not_kill_another(

    tmp_path,

):

    store = AURASessionStore(

        tmp_path / "sessions"

    )

    first = create_authenticated_session(

        store,

        "user_a",

    )

    second = create_authenticated_session(

        store,

        "user_a",

    )

    logout_session(

        store,

        first,

    )

    assert (

        resolve_session_user(

            store,

            first,

        )

        is None

    )

    assert (

        resolve_session_user(

            store,

            second,

        )

        == "user_a"

    )

