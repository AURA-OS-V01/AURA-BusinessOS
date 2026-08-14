"""Login-first authentication and resumable account onboarding UI."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from uuid import uuid4

import streamlit as st

from core.auth.browser_session import queue_remembered_session
from core.auth.session_runtime import create_authenticated_session
from core.integrations import GmailConnector, WhatsAppConnector
from core.user import AURAUserProfile
from core.user.onboarding_router import resolve_post_login_step


SETUP_STEPS = (
    "setup_identity",
    "setup_mode",
    "setup_personal_intelligence",
    "setup_business",
    "setup_connections",
)


def _render_auth_brand():
    st.markdown(
        """
<div class="aura-auth-brand">
    <div class="aura-auth-mark" aria-hidden="true">♢</div>
    <strong>AURA</strong>
    <span>Owner-controlled business intelligence</span>
</div>
""",
        unsafe_allow_html=True,
    )


def _go_to(step: str):
    st.session_state.onboarding_step = step


def _setup_header(step: str, title: str, caption: str):
    position = SETUP_STEPS.index(step) + 1
    st.caption(f"Account setup · Step {position} of {len(SETUP_STEPS)}")
    st.progress(position / len(SETUP_STEPS))
    st.title(title)
    st.caption(caption)


def _password_score(password: str) -> tuple[int, list[str]]:
    checks = (
        (len(password) >= 8, "8+ characters"),
        (any(character.isupper() for character in password), "uppercase letter"),
        (any(character.islower() for character in password), "lowercase letter"),
        (any(character.isdigit() for character in password), "number"),
        (any(not character.isalnum() for character in password), "special character"),
    )
    return sum(passed for passed, _ in checks), [label for passed, label in checks if not passed]


def _finish_auth(account, remember, session_store, profile=None):
    token = create_authenticated_session(
        session_store, account.user_id, remember_me=remember
    )
    st.session_state.auth_session_token = token
    st.session_state.authenticated_user_id = account.user_id
    queue_remembered_session(token if remember else None)
    context = dict(getattr(profile, "onboarding_context", {}) or {}) if profile else {}
    preferences = dict(context.get("preferences") or {})
    preferred = {
        "Ask AURA": "Home",
        "Dashboard": "Dashboard",
        "Command Centre": "Command Centre",
    }.get(str(preferences.get("start_view") or "Ask AURA"), "Home")
    st.session_state.app_page = preferred
    st.session_state.aura_primary_navigation = preferred


def _render_login(account_store, session_store, profile_store):
    _render_auth_brand()
    _, panel, _ = st.columns([1, 1.08, 1])
    with panel:
        st.title("Welcome back")
        st.caption("Log in to continue to your private AURA workspace.")
        with st.form("aura_login_form"):
            email = st.text_input("Email", autocomplete="email", placeholder="you@example.com")
            password = st.text_input("Password", type="password", autocomplete="current-password")
            remember = st.checkbox(
                "Remember me", value=True,
                help="Uses a revocable, expiring session. Do not enable this on a shared device.",
            )
            submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)
        if submitted:
            account = account_store.authenticate(email, password)
            if account is None:
                st.error("Invalid email or password.")
            else:
                profile = profile_store.load(account.user_id)
                if profile is None:
                    profile = AURAUserProfile(user_id=account.user_id, current_step="setup_identity")
                    profile_store.save(profile)
                _finish_auth(account, remember, session_store, profile)
                st.session_state.onboarding_step = resolve_post_login_step(profile)
                st.rerun()

        st.write("")
        st.caption("New to AURA?")
        if st.button("Create an account", type="tertiary", key="show_create_account"):
            st.session_state.auth_mode = "signup"
            st.rerun()


def _render_signup(account_store, session_store, profile_store):
    _render_auth_brand()
    _, panel, _ = st.columns([1, 1.08, 1])
    with panel:
        st.title("Create your AURA account")
        st.caption("Create the account first. A short guided workspace setup comes next.")
        with st.form("aura_signup_form"):
            email = st.text_input("Email", autocomplete="email", placeholder="you@example.com")
            password = st.text_input("Password", type="password", autocomplete="new-password")
            confirm = st.text_input("Confirm password", type="password", autocomplete="new-password")
            remember = st.checkbox(
                "Remember me", value=True,
                help="Keep this account signed in on this device with a revocable, expiring session.",
            )
            submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)

        score, missing = _password_score(password)
        if password:
            st.progress(score / 5)
            st.caption("Password needs: " + (", ".join(missing) if missing else "all requirements met"))
        if submitted:
            if password != confirm:
                st.error("Passwords do not match.")
            elif score < 4 or len(password) < 8:
                st.error("Use at least 8 characters and include uppercase, lowercase, and a number or symbol.")
            else:
                try:
                    account = account_store.create_account(
                        email=email, password=password, user_id=str(uuid4()),
                        remember_me=remember,
                    )
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    profile = AURAUserProfile(user_id=account.user_id, current_step="setup_identity")
                    profile_store.save(profile)
                    _finish_auth(account, remember, session_store, profile)
                    st.session_state.onboarding_step = "setup_identity"
                    st.rerun()

        st.write("")
        st.caption("Already have an account?")
        if st.button("Log in", type="tertiary", key="show_login"):
            st.session_state.auth_mode = "login"
            st.rerun()


def _render_identity(profile, profile_store):
    _setup_header("setup_identity", "Let’s set up AURA", "First, tell AURA what to call you.")
    with st.form("setup_identity_form"):
        name = st.text_input("Your name", value=profile.name, placeholder="Example: David")
        submitted = st.form_submit_button("Continue", type="primary", use_container_width=True)
    if submitted:
        name = " ".join(name.strip().split())
        if not name:
            st.error("Enter your name to continue.")
        else:
            profile.name = name
            profile.current_step = "setup_mode"
            profile_store.save(profile)
            _go_to("setup_mode")
            st.rerun()


def _render_mode(profile, profile_store):
    _setup_header(
        "setup_mode", f"What are you working on, {profile.name}?",
        "AURA will configure the right workspace, tools, dashboard, and guidance.",
    )
    current = profile.purpose or "start_business"
    choice = st.radio(
        "Choose your workspace", ("start_business", "run_business"),
        index=0 if current == "start_business" else 1,
        format_func=lambda value: "Start a business" if value == "start_business" else "Run an existing business",
    )
    col1, col2 = st.columns(2)
    col1.button("Back", use_container_width=True, on_click=_go_to, args=("setup_identity",))
    if col2.button("Continue", type="primary", use_container_width=True):
        profile.purpose = choice
        profile.current_step = "setup_personal_intelligence"
        profile_store.save(profile)
        _go_to("setup_personal_intelligence")
        st.rerun()


def _render_personal_intelligence(profile, profile_store):
    _setup_header(
        "setup_personal_intelligence", "Personal Intelligence",
        "Choose whether AURA may learn your working preferences and communication style.",
    )
    st.info("Personal Intelligence is separate from essential account data and business memory.")
    enabled = st.toggle(
        "Enable Personal Intelligence", value=profile.personal_intelligence_enabled,
        help="You can change this later in Settings.",
    )
    col1, col2 = st.columns(2)
    col1.button("Back", use_container_width=True, on_click=_go_to, args=("setup_mode",))
    if col2.button("Continue", type="primary", use_container_width=True):
        profile.personal_intelligence_enabled = enabled
        profile.current_step = "setup_business"
        profile_store.save(profile)
        _go_to("setup_business")
        st.rerun()


def _starting_business_fields(context):
    has_idea = st.radio(
        "Do you already have a business idea?", ("Yes", "Not yet"),
        index=0 if context.get("has_business_idea", True) else 1, horizontal=True,
    )
    idea = st.text_area(
        "What are you trying to build?", value=context.get("business_idea", ""),
        placeholder="Example: An AI automation agency for businesses in Zimbabwe.",
        disabled=has_idea == "Not yet",
    )
    location = st.text_input("Where are you based?", value=context.get("location", ""))
    stages = (
        "Just exploring", "Researching the market", "Building something",
        "Looking for first customers", "Already making some sales",
    )
    saved_stage = context.get("stage", stages[0])
    stage = st.selectbox("Current stage", stages, index=stages.index(saved_stage) if saved_stage in stages else 0)
    resources = st.text_area("What resources do you have?", value=context.get("resources", ""))
    problem = st.text_area("What do you need help with first?", value=context.get("current_problem", ""))
    return {
        "has_business_idea": has_idea == "Yes",
        "business_idea": idea.strip() if has_idea == "Yes" else "",
        "location": location.strip(), "stage": stage, "resources": resources.strip(),
        "current_problem": problem.strip(),
    }


def _running_business_fields(context):
    name = st.text_input("Business name", value=context.get("business_name", ""))
    industry = st.text_input("Industry", value=context.get("industry", ""))
    location = st.text_input("Primary location", value=context.get("location", ""))
    stages = ("Early operations", "Established", "Growing", "Scaling", "Restructuring")
    saved_stage = context.get("stage", stages[0])
    stage = st.selectbox("Business stage", stages, index=stages.index(saved_stage) if saved_stage in stages else 0)
    team_size = st.number_input("Team size", min_value=1, value=max(1, int(context.get("team_size", 1))))
    goal = st.text_area("Main business goal", value=context.get("primary_goal", ""))
    problem = st.text_area("Biggest current challenge", value=context.get("current_problem", ""))
    tools = st.text_area("Tools you already use", value=context.get("current_tools", ""))
    return {
        "business_name": name.strip(), "industry": industry.strip(),
        "location": location.strip(), "stage": stage, "team_size": int(team_size),
        "primary_goal": goal.strip(), "current_problem": problem.strip(),
        "current_tools": tools.strip(),
    }


def _render_business(profile, profile_store):
    starting = profile.purpose == "start_business"
    _setup_header(
        "setup_business",
        "Tell AURA about what you’re building" if starting else "Tell AURA about your business",
        "This becomes the starting context for your workspace and recommendations.",
    )
    existing = dict(profile.onboarding_context or {})
    values = _starting_business_fields(existing) if starting else _running_business_fields(existing)
    col1, col2 = st.columns(2)
    col1.button("Back", use_container_width=True, on_click=_go_to, args=("setup_personal_intelligence",))
    if col2.button("Continue", type="primary", use_container_width=True):
        if not values.get("location"):
            st.error("Enter your location to continue.")
        elif starting and values["has_business_idea"] and not values["business_idea"]:
            st.error("Describe the business idea or select ‘Not yet’.")
        elif not starting and (not values["business_name"] or not values["industry"]):
            st.error("Enter the business name and industry.")
        elif not values.get("current_problem"):
            st.error("Tell AURA what you need help with first.")
        else:
            if "startup_workspace" in existing:
                values["startup_workspace"] = existing["startup_workspace"]
            profile.onboarding_context = values
            profile.current_step = "setup_connections"
            profile_store.save(profile)
            _go_to("setup_connections")
            st.rerun()


def _render_connections(profile, profile_store):
    _setup_header(
        "setup_connections", "Ready to launch AURA",
        "Review the core service and optional business channels.",
    )
    gemini_ready = bool(os.getenv("GEMINI_API_KEY", "").strip())
    whatsapp = WhatsAppConnector().status()
    gmail = GmailConnector().status()
    st.markdown(f"**AURA intelligence:** {'Ready' if gemini_ready else 'Administrator setup required'}")
    whatsapp_state = "Configuration detected · activation still locked" if whatsapp["configured"] else "Optional · connect later"
    gmail_state = "Configuration detected · activation still locked" if gmail["configured"] else "Optional · connect later"
    st.markdown(f"**WhatsApp Business:** {whatsapp_state}")
    st.markdown(f"**Gmail / Google Workspace:** {gmail_state}")
    st.caption(
        "AURA never asks you to paste provider access tokens here. Optional channels "
        "can be connected securely after launch from the help icon."
    )
    if not gemini_ready:
        st.error("GEMINI_API_KEY is missing from the deployment. An administrator must configure it before AURA can launch.")
    col1, col2 = st.columns(2)
    col1.button("Back", use_container_width=True, on_click=_go_to, args=("setup_business",))
    if col2.button("Launch AURA", type="primary", use_container_width=True, disabled=not gemini_ready):
        context = dict(profile.onboarding_context or {})
        context["setup_status"] = {
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "whatsapp_connected": False,
            "gmail_connected": False,
        }
        profile.onboarding_context = context
        profile.onboarding_complete = True
        profile.current_step = "workspace"
        profile_store.save(profile)
        st.session_state.onboarding_step = "workspace"
        st.session_state.app_page = "Home"
        st.rerun()


def render_auth_and_onboarding(account_store, session_store, profile_store) -> bool:
    """Return False only when an authenticated profile is ready for workspace."""
    user_id = st.session_state.get("authenticated_user_id")
    if not user_id:
        st.session_state.onboarding_step = "auth"
        if st.session_state.get("auth_mode", "login") == "signup":
            _render_signup(account_store, session_store, profile_store)
        else:
            _render_login(account_store, session_store, profile_store)
        return True
    profile = profile_store.load(user_id)
    if profile is None:
        profile = AURAUserProfile(user_id=user_id, current_step="setup_identity")
        profile_store.save(profile)
    step = resolve_post_login_step(profile)
    st.session_state.onboarding_step = step
    if step == "workspace":
        return False
    renderers = {
        "setup_identity": _render_identity,
        "setup_mode": _render_mode,
        "setup_personal_intelligence": _render_personal_intelligence,
        "setup_business": _render_business,
        "setup_connections": _render_connections,
    }
    renderers.get(step, _render_identity)(profile, profile_store)
    return True
