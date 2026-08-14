
import json

from datetime import datetime, timedelta, timezone

from core.auth.session_store import AURASessionStore

def test_session_token_is_not_stored_in_plaintext(

    tmp_path,

):

    store = AURASessionStore(

        tmp_path / "sessions"

    )

    token = store.create_session(

        "user_a"

    )

    files = list(

        (tmp_path / "sessions").glob(

            "*.json"

        )

    )

    assert len(files) == 1

    raw = files[0].read_text(

        encoding="utf-8"

    )

    assert token not in raw

def test_valid_session_can_be_loaded(

    tmp_path,

):

    store = AURASessionStore(

        tmp_path / "sessions"

    )

    token = store.create_session(

        "user_a"

    )

    session = store.get_session(token)

    assert session is not None

    assert session["user_id"] == "user_a"

def test_remembered_session_has_extended_revocable_expiry(

    tmp_path,

):

    store = AURASessionStore(tmp_path / "sessions")

    normal_token = store.create_session("user_a")

    remembered_token = store.create_session("user_a", remember_me=True)

    normal = store.get_session(normal_token)

    remembered = store.get_session(remembered_token)

    assert remembered["remember_me"] is True

    assert datetime.fromisoformat(remembered["expires_at"]) > datetime.fromisoformat(

        normal["expires_at"]

    )

    assert store.revoke_session(remembered_token) is True

    assert store.get_session(remembered_token) is None

def test_sessions_are_token_isolated(

    tmp_path,

):

    store = AURASessionStore(

        tmp_path / "sessions"

    )

    token_a = store.create_session(

        "user_a"

    )

    token_b = store.create_session(

        "user_b"

    )

    assert (

        store.get_session(

            token_a

        )["user_id"]

        == "user_a"

    )

    assert (

        store.get_session(

            token_b

        )["user_id"]

        == "user_b"

    )

def test_logout_revokes_only_current_session(

    tmp_path,

):

    store = AURASessionStore(

        tmp_path / "sessions"

    )

    first = store.create_session(

        "user_a"

    )

    second = store.create_session(

        "user_a"

    )

    assert store.revoke_session(

        first

    ) is True

    assert store.get_session(

        first

    ) is None

    assert store.get_session(

        second

    ) is not None

def test_revoke_user_sessions_logs_out_every_device(

    tmp_path,

):

    store = AURASessionStore(

        tmp_path / "sessions"

    )

    first = store.create_session(

        "user_a"

    )

    second = store.create_session(

        "user_a"

    )

    other = store.create_session(

        "user_b"

    )

    assert (

        store.revoke_user_sessions(

            "user_a"

        )

        == 2

    )

    assert store.get_session(

        first

    ) is None

    assert store.get_session(

        second

    ) is None

    assert store.get_session(

        other

    ) is not None

def test_expired_session_is_rejected(

    tmp_path,

):

    store = AURASessionStore(

        tmp_path / "sessions"

    )

    token = store.create_session(

        "user_a"

    )

    path = next(

        (tmp_path / "sessions").glob(

            "*.json"

        )

    )

    data = json.loads(

        path.read_text(

            encoding="utf-8"

        )

    )

    data["expires_at"] = (

        datetime.now(timezone.utc)

        - timedelta(minutes=1)

    ).isoformat()

    path.write_text(

        json.dumps(data),

        encoding="utf-8",

    )

    assert store.get_session(

        token

    ) is None
