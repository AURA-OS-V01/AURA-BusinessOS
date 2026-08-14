from pathlib import Path

from streamlit.testing.v1 import AppTest

from core.auth.session_store import AURASessionStore
from core.user.user_profile import AURAUserProfile
from core.user.user_profile_store import AURAUserProfileStore


def test_startup_hub_and_automations_load(tmp_path, monkeypatch):
    """Exercise the chat-first startup dashboards without calling Gemini."""

    project_root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(tmp_path)

    user_id = "startup_ui_test"
    profiles = AURAUserProfileStore()
    sessions = AURASessionStore()
    profiles.save(
        AURAUserProfile(
            user_id=user_id,
            name="David",
            purpose="start_business",
            onboarding_complete=True,
            onboarding_context={
                "has_business_idea": True,
                "business_idea": "AI automation agency",
                "location": "Harare, Zimbabwe",
                "stage": "Just exploring",
                "resources": "iPad and internet",
                "current_problem": "Finding first customers",
            },
            current_step="workspace",
            has_entered_workspace_before=True,
        )
    )
    token = sessions.create_session(user_id)

    app = AppTest.from_file(
        str(project_root / "streamlit_app.py"),
        default_timeout=20,
    )
    app.session_state["auth_session_token"] = token
    app.session_state["authenticated_user_id"] = user_id
    app.session_state["onboarding_step"] = "workspace"
    app.session_state["app_page"] = "Startup Hub"
    app.run()

    assert not app.exception
    assert "Startup Hub" in [item.value for item in app.title]

    assert any(item.label == "Validate my idea" for item in app.button)

    assert not any(item.label == "＋ New chat" for item in app.button)

    assert not any(item.label == "Saved chats" for item in app.selectbox)

    app.session_state["app_page"] = "Automations"
    app.session_state["aura_primary_navigation"] = "Automations"
    app.run()
    assert not app.exception
    assert "Automations" in [item.value for item in app.title]
    assert not any(item.label == "Automate recurring work" for item in app.button)

    app.session_state["app_page"] = "Business OS"
    app.session_state["aura_primary_navigation"] = "Business OS"
    app.run()
    assert not app.exception
    assert "AURA Business OS" in [item.value for item in app.title]
    page_text = " ".join(item.value for item in app.markdown)
    assert all(mode in page_text for mode in ("Build", "Run", "Manage", "Grow"))

    app.session_state["app_page"] = "Capabilities"
    app.session_state["aura_primary_navigation"] = "Capabilities"
    app.run()
    assert not app.exception
    assert "AURA capabilities" in [item.value for item in app.title]
    assert any(item.label == "Use with AURA" for item in app.button)

    app.session_state["app_page"] = "Connections"
    app.session_state["aura_primary_navigation"] = "Connections"
    app.run()
    assert not app.exception
    assert "Connections" in [item.value for item in app.title]
    assert any("intentionally inactive" in item.value for item in app.warning)
    assert any(item.label == "Download connection checklist" for item in app.download_button)

    app.session_state["app_page"] = "Dashboard"
    app.session_state["aura_primary_navigation"] = "Dashboard"
    app.run()
    assert not app.exception
    assert "Dashboard" in [item.value for item in app.title]
    assert any(item.label == "Build my lead list" for item in app.button)
    assert not any(item.label == "Hear recommendation" for item in app.button)

    app.session_state["app_page"] = "Command Centre"
    app.session_state["aura_primary_navigation"] = "Command Centre"
    app.run()
    assert not app.exception
    assert "Command Centre" in [item.value for item in app.title]
    assert any(item.label == "Add goal" for item in app.button)
    assert any(item.label == "Add task" for item in app.button)

    app.session_state["app_page"] = "Settings"
    app.session_state["aura_primary_navigation"] = "Settings"
    app.run()
    assert not app.exception
    assert "Settings" in [item.value for item in app.title]
    assert any(item.label == "Download my AURA data" for item in app.download_button)
