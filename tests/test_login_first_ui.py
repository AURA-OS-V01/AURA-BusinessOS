from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_first_visit_starts_on_login_and_links_to_account_creation(
    tmp_path,
    monkeypatch,
):
    project_root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(tmp_path)

    app = AppTest.from_file(
        str(project_root / "streamlit_app.py"),
        default_timeout=20,
    )
    app.run()

    assert not app.exception
    assert "Welcome back" in [item.value for item in app.title]
    assert any(item.label == "Log in" for item in app.button)
    assert any(item.label == "Create an account" for item in app.button)
    assert any(item.label == "Remember me" for item in app.checkbox)

    create_link = next(
        item for item in app.button if item.label == "Create an account"
    )
    create_link.click().run()

    assert not app.exception
    assert "Create your AURA account" in [item.value for item in app.title]
    assert any(item.label == "Log in" for item in app.button)
