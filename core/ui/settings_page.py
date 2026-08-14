"""Account, workspace, privacy, and export settings for AURA."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import streamlit as st

from core.auth.browser_session import queue_remembered_session
from core.auth.session_store import AURASessionStore
from core.automation import AutomationChangeRequestStore, AutomationStore
from core.business.command_center import BusinessCommandCenter
from core.memory.business_memory import BusinessMemory
from core.memory.user_memory import UserMemory
from core.operations import OperationsHub
from core.ui.product_design import render_empty_state, render_page_intro


def _business_id(profile) -> str:
    return f"{profile.user_id}_business_01"


def _save_notice(message: str) -> None:
    st.session_state.aura_settings_flash = message
    st.rerun()


def _workspace_export(profile) -> dict:
    business_id = _business_id(profile)
    return {
        "schema_version": 1,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "profile": profile.to_dict(),
        "business_memory": BusinessMemory().retrieve_all(business_id),
        "personal_memory": UserMemory().retrieve_all(profile.user_id),
        "operations": OperationsHub().dashboard(business_id),
        "command_centre": BusinessCommandCenter().export_snapshot(business_id),
        "automations": AutomationStore().list(business_id),
        "automation_requests": AutomationChangeRequestStore().list(business_id),
        "exclusions": ["password hashes", "session tokens", "provider secrets"],
    }


def _sign_out(profile, every_device: bool) -> None:
    sessions = AURASessionStore()
    if every_device:
        sessions.revoke_user_sessions(profile.user_id)
    else:
        token = st.session_state.get("auth_session_token")
        if token:
            sessions.revoke_session(token)
    queue_remembered_session(None)
    st.session_state.auth_session_token = None
    st.session_state.authenticated_user_id = None
    st.session_state.onboarding_step = "auth"
    st.session_state.auth_mode = "login"
    st.session_state.app_page = "Home"
    st.rerun()


def render_settings(profile, profile_store) -> None:
    render_page_intro(
        "Workspace control",
        "Settings",
        "Keep AURA aligned with how you work, what it may remember, and which business context it should use.",
    )
    message = st.session_state.pop("aura_settings_flash", None)
    if message:
        st.success(message)

    profile_tab, preferences_tab, data_tab, security_tab = st.tabs(
        ["Profile & business", "AURA preferences", "Privacy & data", "Security"]
    )

    context = dict(profile.onboarding_context or {})
    preferences = dict(context.get("preferences") or {})

    with profile_tab:
        st.markdown("### Owner profile")
        with st.form("settings_owner_profile"):
            name = st.text_input("Your name", value=profile.name)
            submitted = st.form_submit_button("Save owner profile", type="primary", use_container_width=True)
        if submitted:
            cleaned = " ".join(name.strip().split())
            if not cleaned:
                st.error("Your name cannot be empty.")
            else:
                profile.name = cleaned
                profile_store.save(profile)
                _save_notice("Owner profile updated.")

        st.markdown("### Business context")
        with st.form("settings_business_context"):
            if profile.purpose == "start_business":
                business_name = st.text_input(
                    "Working business name (optional)", value=str(context.get("business_name") or "")
                )
                business_idea = st.text_area(
                    "Business idea", value=str(context.get("business_idea") or "")
                )
                industry = st.text_input("Industry (optional)", value=str(context.get("industry") or ""))
            else:
                business_name = st.text_input("Business name", value=str(context.get("business_name") or ""))
                business_idea = ""
                industry = st.text_input("Industry", value=str(context.get("industry") or ""))
            location = st.text_input("Primary location", value=str(context.get("location") or ""))
            stage = st.text_input("Current stage", value=str(context.get("stage") or ""))
            current_problem = st.text_area(
                "Current priority or challenge", value=str(context.get("current_problem") or "")
            )
            save_business = st.form_submit_button("Save business context", type="primary", use_container_width=True)
        if save_business:
            updated = dict(context)
            updated.update({
                "business_name": business_name.strip(),
                "industry": industry.strip(),
                "location": location.strip(),
                "stage": stage.strip(),
                "current_problem": current_problem.strip(),
            })
            if profile.purpose == "start_business":
                updated["business_idea"] = business_idea.strip()
            profile.onboarding_context = updated
            profile_store.save(profile)
            _save_notice("Business context updated. AURA will use it on the next turn.")

    with preferences_tab:
        st.markdown("### How AURA should work with you")
        with st.form("settings_aura_preferences"):
            personal_intelligence = st.toggle(
                "Personal Intelligence",
                value=profile.personal_intelligence_enabled,
                help="Allows AURA to remember working preferences separately from business facts.",
            )
            styles = ["Concise", "Balanced", "Detailed"]
            saved_style = str(preferences.get("response_style") or "Balanced").title()
            response_style = st.select_slider(
                "Response detail", options=styles,
                value=saved_style if saved_style in styles else "Balanced",
            )
            c1, c2 = st.columns(2)
            currencies = ["USD", "ZiG", "ZAR"]
            saved_currency = str(preferences.get("currency") or "USD")
            currency = c1.selectbox(
                "Default currency", currencies,
                index=currencies.index(saved_currency) if saved_currency in currencies else 0,
            )
            timezones = ["Africa/Harare", "Africa/Johannesburg", "UTC"]
            saved_timezone = str(preferences.get("timezone") or "Africa/Harare")
            timezone_name = c2.selectbox(
                "Timezone", timezones,
                index=timezones.index(saved_timezone) if saved_timezone in timezones else 0,
            )
            start_view_options = ["Ask AURA", "Dashboard", "Command Centre"]
            saved_view = str(preferences.get("start_view") or "Ask AURA")
            start_view = st.selectbox(
                "Preferred starting view", start_view_options,
                index=start_view_options.index(saved_view) if saved_view in start_view_options else 0,
            )
            weekly_review = st.toggle(
                "Show a weekly review reminder", value=bool(preferences.get("weekly_review", True))
            )
            save_preferences = st.form_submit_button("Save AURA preferences", type="primary", use_container_width=True)
        if save_preferences:
            updated = dict(context)
            updated["preferences"] = {
                "response_style": response_style.casefold(),
                "currency": currency,
                "timezone": timezone_name,
                "start_view": start_view,
                "weekly_review": weekly_review,
            }
            profile.personal_intelligence_enabled = personal_intelligence
            profile.onboarding_context = updated
            profile_store.save(profile)
            _save_notice("AURA preferences saved.")

        st.info(
            "These preferences guide AURA's behaviour. They do not grant permission to approve "
            "automations or activate external connections."
        )

    with data_tab:
        st.markdown("### Export your workspace")
        st.write(
            "Download the profile, local business records, memories, command-centre data, "
            "automations, and approval requests stored by this AURA instance."
        )
        export = _workspace_export(profile)
        st.download_button(
            "Download my AURA data",
            data=json.dumps(export, indent=2, ensure_ascii=False, default=str),
            file_name="AURA-workspace-export.json",
            mime="application/json",
            type="primary",
            use_container_width=True,
        )
        st.caption("Password hashes, raw session tokens, and provider secrets are excluded.")

        st.markdown("### Memory visibility")
        personal = export["personal_memory"]
        business = export["business_memory"]
        c1, c2 = st.columns(2)
        c1.metric("Personal memories", len(personal))
        c2.metric("Business memories", len(business))
        with st.expander("View personal memory"):
            if personal:
                for memory in personal:
                    st.write(f"- {memory}")
            else:
                render_empty_state("No personal memory", "AURA has not saved a personal preference for this account.")
        with st.expander("View business memory"):
            if business:
                for memory in business:
                    st.write(f"- {memory}")
            else:
                render_empty_state("No business memory", "AURA has not saved a durable business fact yet.")
        st.caption("To correct or forget a specific memory, tell AURA exactly what should change or be forgotten.")

    with security_tab:
        st.markdown("### Sessions")
        st.write("Signing out revokes the server-side session instead of only hiding the workspace in this browser.")
        c1, c2 = st.columns(2)
        if c1.button("Sign out this device", use_container_width=True):
            _sign_out(profile, every_device=False)
        if c2.button("Sign out every device", use_container_width=True):
            _sign_out(profile, every_device=True)
        st.markdown("### Product security status")
        st.success("Owner approval gates are active for automation changes and queued external actions.")
        st.warning(
            "This checkpoint still uses file-backed local storage. A public multi-user launch needs a "
            "managed database, encrypted secret storage, backups, rate limiting, and deployment monitoring."
        )

