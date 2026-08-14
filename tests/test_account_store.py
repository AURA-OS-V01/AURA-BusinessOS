import pytest

from core.auth.account_store import AURAAccountStore


def test_account_store_validates_and_normalizes_email(tmp_path):
    store = AURAAccountStore(tmp_path / "accounts")

    with pytest.raises(ValueError, match="valid email"):
        store.create_account("not-an-email", "StrongPass1!", "user-invalid")

    account = store.create_account("  DAVID@EXAMPLE.COM  ", "StrongPass1!", "user-a")

    assert account.email == "david@example.com"
    assert store.authenticate("david@example.com", "StrongPass1!").user_id == "user-a"
    assert store.authenticate("david@example.com", "wrong-password") is None
    assert not list((tmp_path / "accounts").glob("*.tmp"))
