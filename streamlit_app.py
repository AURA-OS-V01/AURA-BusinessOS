from core.auth.session_runtime import (

    create_authenticated_session,

    logout_session,

    resolve_session_user,

)

from core.auth.browser_session import (

    queue_remembered_session,

    remembered_token_from_request,

    render_queued_cookie_action,

)

from core.user.onboarding_router import resolve_post_login_step

import streamlit as st
import random
import time

from core.user import (

    AURAUserProfile,

    AURAUserProfileStore,

)

from core.ai.chat.aura_chat_agent import AURAChatAgent
from core.ai.voice_chat import GeminiVoiceTranscriber, speech_autoplay_html

from core.business.business_entity import BusinessEntity

from core.ui.startup_workspace import (

    render_startup_page,

    startup_navigation_pages,

)

from core.ui.auth_onboarding import render_auth_and_onboarding
from core.ui.product_design import render_product_design

from core.conversations.conversation_store import ConversationStore

from core.conversations.conversation_runtime import (

    append_internal_turn,

    append_turn,

    conversation_messages_as_chat,

    ensure_conversation,

    save_interaction_id,

)

from core.auth import (

    AURAAccountStore,

    AURASessionStore,

)

st.set_page_config(

    page_title="AURA",

    page_icon="💡",

    layout="wide",

    initial_sidebar_state="expanded",

)

render_product_design()

# ============================================================

# STORES

# ============================================================

profile_store = AURAUserProfileStore()

account_store = AURAAccountStore()

session_store = AURASessionStore()

conversation_store = ConversationStore()

# ============================================================

# SESSION STATE

# ============================================================

def _render_aura_home_css():

    """Premium AURA Home visual system."""

    st.markdown(

        """

<style>

/* ---------- Main Home atmosphere ---------- */

[data-testid="stAppViewContainer"] {

    background:

        radial-gradient(

            circle at 58% 38%,

            rgba(64, 80, 180, 0.16) 0%,

            rgba(34, 43, 100, 0.08) 24%,

            rgba(14, 17, 24, 0.00) 55%

        ),

        #0d1016;

}

/* ---------- AURA signature ---------- */

@keyframes auraMarkFloat {

    0%, 100% {

        transform: translateY(0px) scale(1);

        opacity: .82;

    }

    50% {

        transform: translateY(-3px) scale(1.06);

        opacity: 1;

    }

}

@keyframes auraMarkGlow {

    0%, 100% {

        filter:

            drop-shadow(

                0 0 7px

                rgba(126, 141, 255, .35)

            );

    }

    50% {

        filter:

            drop-shadow(

                0 0 16px

                rgba(126, 141, 255, .75)

            );

    }

}

.aura-home-hero {

    width: 100%;

    max-width: 900px;

    margin: 72px auto 0 auto;

    text-align: center;

}

.aura-signature-mark {

    display: inline-flex;

    align-items: center;

    justify-content: center;

    width: 48px;

    height: 48px;

    margin-bottom: 20px;

    font-size: 38px;

    line-height: 1;

    background:

        linear-gradient(

            135deg,

            #ffffff 0%,

            #aeb8ff 38%,

            #8f7cff 68%,

            #7be7ff 100%

        );

    -webkit-background-clip: text;

    background-clip: text;

    color: transparent;

    animation:

        auraMarkFloat 3.2s ease-in-out infinite,

        auraMarkGlow 3.2s ease-in-out infinite;

}

.aura-greeting-line {

    font-size: clamp(30px, 4vw, 48px);

    font-weight: 420;

    line-height: 1.22;

    letter-spacing: -0.035em;

    color: rgba(255,255,255,.96);

}

.aura-followup-line {

    margin-top: 12px;

    font-size: clamp(18px, 2.2vw, 26px);

    font-weight: 350;

    line-height: 1.4;

    color: rgba(255,255,255,.68);

}

.aura-cursor {

    display: inline-block;

    margin-left: 3px;

    opacity: .75;

}

/* ---------- Chat input ---------- */

[data-testid="stChatInput"] {

    max-width: 860px;

    margin-left: auto;

    margin-right: auto;

}

[data-testid="stChatInput"] > div {

    border-radius: 28px !important;

    background:

        rgba(33, 36, 44, 0.88) !important;

    border:

        1px solid rgba(

            255,

            255,

            255,

            .09

        ) !important;

    box-shadow:

        inset 0 1px 0

        rgba(255,255,255,.05),

        0 18px 45px

        rgba(0,0,0,.18) !important;

    backdrop-filter:

        blur(20px)

        saturate(135%);

    -webkit-backdrop-filter:

        blur(20px)

        saturate(135%);

}

[data-testid="stChatInput"] textarea {

    font-size: 16px !important;

}

/* ---------- Sidebar refinement ---------- */

[data-testid="stSidebar"] {

    background:

        linear-gradient(

            180deg,

            #151923 0%,

            #12151d 100%

        );

}

[data-testid="stSidebar"] hr {

    border-color:

        rgba(

            255,

            255,

            255,

            .08

        );

}

[data-testid="stSidebar"] button {

    border-radius: 14px !important;

}

</style>

""",

        unsafe_allow_html=True,

    )

def _aura_setup_marker():

    from pathlib import Path

    return Path(

        "aura_platform/.account_setup_complete"

    )

def _aura_has_completed_account_setup():

    return _aura_setup_marker().exists()

def _aura_mark_account_setup_complete():

    marker = _aura_setup_marker()

    marker.parent.mkdir(

        parents=True,

        exist_ok=True,

    )

    marker.touch(

        exist_ok=True

    )

if "auth_session_token" not in st.session_state:

    st.session_state.auth_session_token = None

if "authenticated_user_id" not in st.session_state:

    st.session_state.authenticated_user_id = None

if not st.session_state.auth_session_token:

    _remembered_browser_token = remembered_token_from_request()

    if _remembered_browser_token:

        st.session_state.auth_session_token = _remembered_browser_token

# Validate the browser-held session token on every Streamlit rerun.

# Never trust authenticated_user_id by itself.

_resolved_session_user = resolve_session_user(

    session_store,

    st.session_state.auth_session_token,

)

_candidate_session_token = st.session_state.auth_session_token

if _resolved_session_user is None:

    if _candidate_session_token:

        queue_remembered_session(None)

    st.session_state.auth_session_token = None

    st.session_state.authenticated_user_id = None

else:

    st.session_state.authenticated_user_id = (

        _resolved_session_user

    )

if "auth_mode" not in st.session_state:

    st.session_state.auth_mode = "login"

render_queued_cookie_action()




















def _render_aura_signature():

    return












def _render_login_greeting(profile):

    """Render a clean native AURA entrance greeting."""

    import random
    import html

    import time

    token = str(

        st.session_state.get(

            "auth_session_token"

        )

        or "anonymous"

    )

    played_key = (

        "_aura_greeting_played_"

        + token

    )

    name = str(

        getattr(

            profile,

            "name",

            None,

        )

        or "there"

    ).strip()

    name = html.escape(name)

    returning = bool(

        getattr(

            profile,

            "has_entered_workspace_before",

            False,

        )

        or int(

            getattr(

                profile,

                "workspace_visits",

                0,

            )

            or 0

        ) > 1

    )

    if returning:

        opening = random.choice([

            f"Welcome back, {name}.",

            f"Good to see you, {name}.",

            f"Hi {name}, welcome back.",

        ])

        follow_up = random.choice([

            "How may I help you?",

            "What would you like to work on?",

            "What can I help you with today?",

        ])

    else:

        opening = random.choice([

            f"Hi {name}.",

            f"Welcome, {name}.",

            f"Nice to meet you, {name}.",

        ])

        follow_up = random.choice([

            "How may I help you?",

            "What would you like help with?",

            "Where would you like to begin?",

        ])

    # centered hero

    left, center, right = st.columns(

        [1.2, 3.6, 1.2]

    )

    with center:

        st.markdown(

            "<div style='height:48px'></div>",

            unsafe_allow_html=True,

        )

        mark = st.empty()

        title = st.empty()

        subtitle = st.empty()

        mark.markdown(

            "<div style='text-align:center;font-size:40px;'><svg width='46' height='46' viewBox='0 0 48 48' xmlns='http://www.w3.org/2000/svg' aria-label='AURA intelligence' style='display:inline-block;overflow:visible'><circle cx='24' cy='21' r='13' fill='#8b5cf6' opacity='.10'><animate attributeName='r' values='12;17;12' dur='2.2s' repeatCount='indefinite'/><animate attributeName='opacity' values='.06;.24;.06' dur='2.2s' repeatCount='indefinite'/></circle><g fill='none' stroke='#f4f4f5' stroke-width='2.3' stroke-linecap='round' stroke-linejoin='round'><path d='M17 20a7 7 0 1 1 14 0c0 3-1.5 4.7-3.2 6.4-1 1-1.3 1.7-1.3 2.6h-5c0-.9-.3-1.6-1.3-2.6C18.5 24.7 17 23 17 20z'/><path d='M21.5 33h5M22.5 36h3M24 7V4M12.7 11.7l-2.1-2.1M35.3 11.7l2.1-2.1M11 21H8M40 21h-3'/></g></svg></div>",

            unsafe_allow_html=True,

        )

        if st.session_state.get(

            played_key,

            False,

        ):

            title.markdown(

                f"<h1 style='text-align:center;margin-bottom:8px;'>{opening}</h1>",

                unsafe_allow_html=True,

            )

            subtitle.markdown(

                f"<div style='text-align:center;font-size:24px;opacity:.72;'>{follow_up}</div>",

                unsafe_allow_html=True,

            )

            return

        first = ""

        for index, word in enumerate(

            opening.split()

        ):

            if index:

                first += " "

            first += word

            title.markdown(

                f"<h1 style='text-align:center;margin-bottom:8px;'>{first} ▌</h1>",

                unsafe_allow_html=True,

            )

            time.sleep(0.30)

        title.markdown(

            f"<h1 style='text-align:center;margin-bottom:8px;'>{first}</h1>",

            unsafe_allow_html=True,

        )

        time.sleep(1.0)

        second = ""

        for index, word in enumerate(

            follow_up.split()

        ):

            if index:

                second += " "

            second += word

            subtitle.markdown(

                f"<div style='text-align:center;font-size:24px;opacity:.72;'>{second} ▌</div>",

                unsafe_allow_html=True,

            )

            time.sleep(0.30)

        subtitle.markdown(

            f"<div style='text-align:center;font-size:24px;opacity:.72;'>{second}</div>",

            unsafe_allow_html=True,

        )

    st.session_state[

        played_key

    ] = True









def _render_aura_sidebar_css():

    st.markdown(

        """

<style>

[data-testid="stSidebar"] {

    background: #11141b;

    border-right: 1px solid rgba(255,255,255,.06);

}

[data-testid="stSidebar"] > div:first-child {

    padding-top: 18px;

}

[data-testid="stSidebar"] .stRadio > label {

    display: none;

}

[data-testid="stSidebar"] div[role="radiogroup"] {

    gap: 4px;

}

[data-testid="stSidebar"] div[role="radiogroup"] label {

    padding: 9px 10px;

    border-radius: 10px;

    border: none !important;

    background: transparent;

}

[data-testid="stSidebar"] div[role="radiogroup"] label:hover {

    background: rgba(255,255,255,.05);

}

[data-testid="stSidebar"] button {

    border-radius: 10px !important;

    min-height: 42px;

}

[data-testid="stSidebar"] hr {

    margin: 16px 0;

    border-color: rgba(255,255,255,.07);

}

</style>

""",

        unsafe_allow_html=True,

    )



def _render_app_sidebar(profile):

    _render_aura_sidebar_css()

    """Render the main logged-in AURA application navigation."""

    if "app_page" not in st.session_state:

        st.session_state.app_page = "Home"

    with st.sidebar:

        st.markdown(
            """
<div class="aura-brand-lockup">
    <div class="aura-brand-mark" aria-hidden="true">♢</div>
    <div><div class="aura-brand-name">AURA</div><div class="aura-brand-subtitle">Business OS</div></div>
</div>
""",
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="aura-system-pill"><i></i><span>Owner controls active</span></div>',
            unsafe_allow_html=True,
        )

        if getattr(profile, "purpose", None) == "start_business":

            pages = startup_navigation_pages()

        else:

            pages = [

                "Home",

                "Dashboard",

                "Command Centre",

                "Business OS",

                "Business",

                "Capabilities",

                "Automations",

                "Connections",

                "Settings",

            ]

        navigation_labels = {
            "Home": "◌  Ask AURA",
            "Dashboard": "▦  Dashboard",
            "Command Centre": "◎  Command Centre",
            "Business OS": "◇  Business OS",
            "Business": "▱  Business profile",
            "Startup Hub": "↗  Startup Hub",
            "Capabilities": "✦  Capabilities",
            "Automations": "⌁  Automations",
            "Connections": "⊹  Connections",
            "Settings": "⚙  Settings",
        }

        st.markdown('<div class="aura-nav-label">Workspace</div>', unsafe_allow_html=True)

        if st.session_state.app_page not in pages:

            st.session_state.app_page = "Home"

        navigation_key = "aura_primary_navigation"

        if st.session_state.get(navigation_key) not in pages:

            st.session_state.pop(navigation_key, None)

        navigation_index = (

            None

            if navigation_key in st.session_state

            else pages.index(st.session_state.app_page)

        )

        selected = st.radio(

            "Navigation",

            pages,

            index=navigation_index,

            label_visibility="collapsed",

            key=navigation_key,

            format_func=lambda page: navigation_labels.get(page, page),

        )

        if selected is None:

            selected = st.session_state.app_page

        st.session_state.app_page = selected

        user_name = getattr(

            profile,

            "name",

            None,

        ) or "User"

        context = dict(getattr(profile, "onboarding_context", {}) or {})
        workspace_name = (
            context.get("business_name")
            or context.get("business_idea")
            or "Owner workspace"
        )
        st.markdown("---")
        st.caption(f"{user_name} · Owner")
        st.caption(str(workspace_name)[:54])

    return st.session_state.app_page


def _open_live_help():
    st.session_state.app_page = "Home"
    st.session_state.aura_primary_navigation = "Home"
    st.session_state.aura_live_help = True
    st.session_state.aura_pending_prompt = (
        "[AURA GUIDED ACTION: APP HELP] Give me a short tour of AURA, ask what "
        "I want to accomplish, and recommend the best tool. Then guide me through "
        "the process one step at a time and do any work your tools can complete."
    )


def _render_workspace_actions(profile):
    """One persistent top-right guide with direct AURA assistance."""
    spacer, guide_col = st.columns([12, 1])
    del spacer
    with guide_col:
        with st.popover(
            "❔", help="AURA guide and live help",
            key=f"guide_{profile.user_id}", width="content",
        ):
            st.markdown("### Guide & live help")
            st.write("1. Tell AURA the result you want in ordinary language.")
            st.write("2. Give it the real business information it asks for.")
            st.write("3. Review anything AURA prepares before approving an external action.")
            st.markdown("**Built-in work AURA can handle**")
            st.caption(
                "Lead routing · follow-ups · content · proposals · reports · "
                "data extraction · onboarding · ad analysis · alerts · automations"
            )
            st.info(
                "Recommended: ask AURA whenever you are unsure. Ask it "
                "what a feature does or what you should do next."
            )
            st.toggle(
                "Voice Coach", key="aura_voice_coach",
                help="AURA speaks after a voice interaction when the browser allows audio playback.",
            )
            st.button(
                "Ask AURA now", type="primary", icon=":material/chat:",
                key=f"guide_start_{profile.user_id}", on_click=_open_live_help,
                use_container_width=True,
            )
            with st.expander("Microphone not working?"):
                st.write(
                    "Allow microphone access for this app.github.dev site in Chrome. "
                    "If Chrome still blocks recording, attach a saved voice note using "
                    "the plus icon in the same message box. AURA will transcribe it."
                )


def _queue_home_action(prompt):
    st.session_state.aura_pending_prompt = prompt


def _render_home_starters(profile):
    """Useful first moves without exposing internal tool prompts in chat."""
    import html as html_lib

    context = dict(getattr(profile, "onboarding_context", {}) or {})
    stage = html_lib.escape(str(context.get("stage") or "Workspace ready"))
    priority = html_lib.escape(str(context.get("current_problem") or "Choose the next useful outcome"))
    st.markdown(
        (
            '<div class="aura-home-context">'
            f'{stage} &nbsp;·&nbsp; Current focus: {priority[:120]}'
            "</div>"
        ),
        unsafe_allow_html=True,
    )
    actions = (
        (
            "Plan my day",
            "[AURA QUICK ACTION: DAILY PLAN] Review my verified goals, open tasks, risks, approvals, and current business priority. Give me a short owner plan for today, ordered by impact and urgency. Do not invent missing facts.",
        ),
        (
            "Find next customer",
            "[AURA QUICK ACTION: NEXT CUSTOMER] Use my saved offer, market context, and lead records to help me identify the most realistic next customer segment and the next outreach action. Ask only for the one missing fact that matters most.",
        ),
        (
            "Review the business",
            "[AURA QUICK ACTION: BUSINESS REVIEW] Review my authoritative dashboard, command-centre records, recent activity, and approval queue. Separate facts, gaps, risks, and recommendations, then give me the single best next move.",
        ),
        (
            "Test an idea",
            "[AURA QUICK ACTION: TEST IDEA] Help me pressure-test a business, offer, campaign, or growth idea. Start with what AURA already knows, distinguish assumptions from evidence, and turn the result into a small measurable test.",
        ),
    )
    columns = st.columns(4)
    for column, (label, prompt) in zip(columns, actions):
        column.button(
            label,
            key=f"home_starter_{profile.user_id}_{label}",
            use_container_width=True,
            on_click=_queue_home_action,
            args=(prompt,),
        )

def current_user_id():

    return st.session_state.authenticated_user_id

def load_profile():

    user_id = current_user_id()

    return profile_store.load(user_id) if user_id else None

def save_profile(profile):

    profile_store.save(profile)

def get_session_transition(profile, returning=False):

    name = profile.name.strip() or "there"

    if returning:

        options = [

            f"Welcome back, {name}. Shall we continue where we left off?",

            f"Ready to pick up where we left off, {name}?",

            f"Want to continue from where we stopped, {name}?",

            f"Alright, {name}. Shall we carry on?",

            f"Good to see you again, {name}. Ready to continue?",

            f"Let's pick things back up, {name}.",

        ]

    elif profile.personal_intelligence_enabled:

        options = [

            f"Alright, {name}. Shall we begin?",

            f"Ready when you are, {name}.",

            f"Let's get into it, {name}.",

            f"Want to get started, {name}?",

            f"Let's get to work, {name}.",

        ]

    else:

        options = [

            f"Ready to get started, {name}?",

            f"Shall we begin, {name}?",

            f"Ready when you are, {name}.",

            f"Let's continue, {name}.",

        ]

    return random.choice(options)

def get_or_create_profile():

    profile = load_profile()

    if profile is None:

        if not current_user_id():

            raise RuntimeError("An authenticated user is required.")

        profile = AURAUserProfile(

            user_id=current_user_id(),

        )

    return profile

profile = load_profile()

if render_auth_and_onboarding(

    account_store,

    session_store,

    profile_store,

):

    st.stop()

profile = load_profile()

st.session_state.onboarding_step = "workspace"

if "onboarding_step" not in st.session_state:

    if (

        st.session_state.authenticated_user_id

        and profile is not None

        and profile.onboarding_complete

    ):

        st.session_state.onboarding_step = (

            getattr(profile, "current_step", "workspace")

        )

    elif profile is None or not profile.name:

        st.session_state.onboarding_step = "name"

    elif not profile.purpose:

        st.session_state.onboarding_step = "purpose"

    elif not profile.onboarding_complete:

        st.session_state.onboarding_step = "personal_intelligence"

    else:

        st.session_state.onboarding_step = "auth"

# ============================================================

# NAME

# ============================================================

if st.session_state.onboarding_step == "name":

    st.title("Welcome to AURA")

    st.subheader(

        "Your personal assistant for building, "

        "running, and growing your business."

    )

    st.write("")

    st.write("### What should I call you?")

    name = st.text_input(

        "Your name",

        placeholder="Enter your name",

        label_visibility="collapsed",

    )

    if st.button(

        "Continue",

        use_container_width=True,

        disabled=not name.strip(),

    ):

        profile = get_or_create_profile()

        profile.name = name.strip()

        save_profile(profile)

        st.session_state.onboarding_step = "purpose"

        st.rerun()

# ============================================================

# PURPOSE

# ============================================================

elif st.session_state.onboarding_step == "purpose":

    profile = get_or_create_profile()

    st.title(

        f"What are you here to do, {profile.name}?"

    )

    st.caption(

        "This helps AURA understand how it should "

        "work with you from day one."

    )

    st.write("")

    col1, col2 = st.columns(2)

    with col1:

        if st.button(

            "🚀 Start a Business",

            use_container_width=True,

        ):

            profile.purpose = "start_business"

            save_profile(profile)

            st.session_state.onboarding_step = (

                "personal_intelligence"

            )

            st.rerun()

    with col2:

        if st.button(

            "🏢 Run a Business",

            use_container_width=True,

        ):

            profile.purpose = "run_business"

            save_profile(profile)

            st.session_state.onboarding_step = (

                "personal_intelligence"

            )

            st.rerun()

# ============================================================

# PERSONAL INTELLIGENCE

# ============================================================

elif (

    st.session_state.onboarding_step

    == "personal_intelligence"

):

    profile = get_or_create_profile()

    st.title("Personal Intelligence")

    st.write(

        f"{profile.name}, AURA can learn how you work, "

        "communicate, make decisions, and prefer to be helped."

    )

    st.write(

        "Over time this allows AURA to feel more like a "

        "professional assistant who genuinely knows you."

    )

    st.info(

        "Business memory and essential account information "

        "remain separate from Personal Intelligence."

    )

    enabled = st.toggle(

        "Enable Personal Intelligence",

        value=profile.personal_intelligence_enabled,

    )

    st.caption(

        "You can change this later in settings."

    )

    if st.button(

        "Continue",

        use_container_width=True,

    ):

        profile.personal_intelligence_enabled = enabled

        save_profile(profile)

        st.session_state.onboarding_step = "auth"

        st.rerun()

# ============================================================

# AUTH

# ============================================================

elif st.session_state.onboarding_step == "auth":

    profile = get_or_create_profile()

    st.title(f"Almost there, {profile.name}.")

    if _aura_has_completed_account_setup():

        login_tab, create_tab = st.tabs(

            ["Log In", "Create Account"]

        )

    else:

        create_tab, login_tab = st.tabs(

            ["Create Account", "Log In"]

        )



    if _aura_has_completed_account_setup():

        st.markdown(

            """

            <style>

            div[data-baseweb="tab-list"] {

                display: none !important;

            }

            </style>

            """,

            unsafe_allow_html=True,

        )


    # --------------------------------------------------------

    # CREATE ACCOUNT

    # --------------------------------------------------------

    with create_tab:

        email = st.text_input(

            "Email",

            key="create_email",

        )

        password = st.text_input(

            "Password",

            type="password",

            key="create_password",

        )

        confirm_password = st.text_input(

            "Confirm password",

            type="password",

            key="confirm_password",

        )

        # ----------------------------------------------------

        # PASSWORD STRENGTH

        # ----------------------------------------------------

        score = 0

        if len(password) >= 8:

            score += 1

        if len(password) >= 12:

            score += 1

        if any(char.isupper() for char in password):

            score += 1

        if any(char.islower() for char in password):

            score += 1

        if any(char.isdigit() for char in password):

            score += 1

        if any(

            not char.isalnum()

            for char in password

        ):

            score += 1

        strength_percent = score / 6

        if password:

            st.progress(strength_percent)

            if score <= 2:

                st.error("Password strength: Weak")

            elif score <= 4:

                st.warning("Password strength: Good")

            else:

                st.success("Password strength: Strong")

            missing = []

            if len(password) < 8:

                missing.append("8+ characters")

            if not any(

                char.isupper()

                for char in password

            ):

                missing.append("uppercase letter")

            if not any(

                char.islower()

                for char in password

            ):

                missing.append("lowercase letter")

            if not any(

                char.isdigit()

                for char in password

            ):

                missing.append("number")

            if not any(

                not char.isalnum()

                for char in password

            ):

                missing.append("special character")

            if missing:

                st.caption(

                    "Try adding: "

                    + ", ".join(missing)

                )

        remember_me = st.checkbox(

            "Remember me",

            value=True,

            key="create_remember",

        )

        if st.button(

            "Create Account",

            use_container_width=True,

        ):

            if password != confirm_password:

                st.error(

                    "Passwords do not match."

                )

            elif len(password) < 8:

                st.error(

                    "Password must be at least 8 characters."

                )

            else:

                try:

                    account = account_store.create_account(

                        email=email,

                        password=password,

                        user_id=profile.user_id,

                        remember_me=remember_me,

                    )

                    profile.onboarding_complete = True

                    profile.current_step = "complete"

                    save_profile(profile)

                    st.session_state.authenticated_user_id = (

                        account.user_id

                    )

                    st.session_state.auth_session_token = (

                        create_authenticated_session(

                            session_store,

                            account.user_id,

                            remember_me=remember_me,

                        )

                    )

                    st.session_state.onboarding_step = "complete"

                    st.rerun()

                except ValueError as exc:

                    st.error(str(exc))

    # --------------------------------------------------------

    # LOGIN

    # --------------------------------------------------------

    with login_tab:

        login_email = st.text_input(

            "Email",

            key="login_email",

        )

        login_password = st.text_input(

            "Password",

            type="password",

            key="login_password",

        )

        login_remember = st.checkbox(

            "Remember me",

            value=True,

            key="login_remember",

        )

        if st.button(

            "Log In",

            use_container_width=True,

        ):

            account = account_store.authenticate(

                login_email,

                login_password,

            )

            if account is None:

                st.error(

                    "Invalid email or password."

                )

            else:

                st.session_state.authenticated_user_id = (

                    account.user_id

                )

                account.remember_me = login_remember

                st.session_state.auth_session_token = (

                    create_authenticated_session(

                        session_store,

                        account.user_id,

                        remember_me=login_remember,

                    )

                )

                logged_in_profile = profile_store.load(

                    account.user_id

                )

                if logged_in_profile is None:

                    st.error(

                        "Account exists, but the AURA profile "

                        "could not be found."

                    )

                else:

                    st.session_state.onboarding_step = resolve_post_login_step(logged_in_profile)

                    st.rerun()

def save_startup_draft(user_id):

    """Persist startup onboarding progress immediately."""

    profile = profile_store.load(user_id)

    if profile is None:

        return

    prefix = f"startup_{user_id}_"

    context = dict(

        profile.onboarding_context or {}

    )

    idea_choice = st.session_state.get(

        prefix + "has_idea"

    )

    if idea_choice is not None:

        context["has_business_idea"] = (

            idea_choice

            == "Yes, I already have an idea"

        )

    context["business_idea"] = (

        st.session_state.get(

            prefix + "business_idea",

            context.get("business_idea", ""),

        )

    )

    context["location"] = (

        st.session_state.get(

            prefix + "location",

            context.get("location", ""),

        )

    )

    context["stage"] = (

        st.session_state.get(

            prefix + "stage",

            context.get(

                "stage",

                "Just exploring",

            ),

        )

    )

    context["resources"] = (

        st.session_state.get(

            prefix + "resources",

            context.get("resources", ""),

        )

    )

    context["current_problem"] = (

        st.session_state.get(

            prefix + "current_problem",

            context.get("current_problem", ""),

        )

    )

    profile.onboarding_context = context

    profile_store.save(profile)

# ============================================================

# COMPLETE

# ============================================================

if st.session_state.onboarding_step == "complete":

    profile = get_or_create_profile()

    if profile.purpose == "start_business":

        context = dict(

            profile.onboarding_context or {}

        )

        prefix = f"startup_{profile.user_id}_"

        st.session_state.setdefault(

            prefix + "has_idea",

            (

                "Yes, I already have an idea"

                if context.get("has_business_idea", True)

                else "Not yet"

            ),

        )

        st.session_state.setdefault(

            prefix + "business_idea",

            context.get("business_idea", ""),

        )

        st.session_state.setdefault(

            prefix + "location",

            context.get("location", ""),

        )

        st.session_state.setdefault(

            prefix + "stage",

            context.get(

                "stage",

                "Just exploring",

            ),

        )

        st.session_state.setdefault(

            prefix + "resources",

            context.get("resources", ""),

        )

        st.session_state.setdefault(

            prefix + "current_problem",

            context.get("current_problem", ""),

        )

        st.title(

            f"Alright, {profile.name}. Let's figure out what you're building."

        )

        st.caption(

            "AURA will use this to understand your situation "

            "before becoming your day-to-day business assistant."

        )

        has_idea = st.radio(

            "Do you already have a business idea?",

            [

                "Yes, I already have an idea",

                "Not yet",

            ],

            horizontal=True,

            key=prefix + "has_idea",

            on_change=save_startup_draft,

            args=(profile.user_id,),

        )

        if has_idea == "Yes, I already have an idea":

            business_idea = st.text_area(

                "What are you trying to build?",

                placeholder=(

                    "Example: I want to start an AI automation "

                    "agency for businesses in Zimbabwe."

                ),

                key=prefix + "business_idea",

                on_change=save_startup_draft,

                args=(profile.user_id,),

            )

        else:

            business_idea = ""

        location = st.text_input(

            "Where are you based?",

            placeholder="Example: Harare, Zimbabwe",

            key=prefix + "location",

            on_change=save_startup_draft,

            args=(profile.user_id,),

        )

        stage = st.selectbox(

            "What stage are you at?",

            [

                "Just exploring",

                "Researching the market",

                "Building something",

                "Looking for first customers",

                "Already making some sales",

            ],

            key=prefix + "stage",

            on_change=save_startup_draft,

            args=(profile.user_id,),

        )

        resources = st.text_area(

            "What resources do you currently have?",

            placeholder=(

                "Example: iPad, internet access, some time, "

                "no capital, basic AI knowledge."

            ),

            key=prefix + "resources",

            on_change=save_startup_draft,

            args=(profile.user_id,),

        )

        current_problem = st.text_area(

            "What's the biggest thing you need help with right now?",

            placeholder=(

                "Example: I don't know which niche to target "

                "or what service to sell first."

            ),

            key=prefix + "current_problem",

            on_change=save_startup_draft,

            args=(profile.user_id,),

        )

        if st.button(

            "Finish Setup",

            use_container_width=True,

        ):

            save_startup_draft(

                profile.user_id

            )

            if (

                has_idea == "Yes, I already have an idea"

                and not business_idea.strip()

            ):

                st.error(

                    "Tell AURA what business you're trying to build."

                )

            elif not location.strip():

                st.error(

                    "Tell AURA where you're based."

                )

            elif not current_problem.strip():

                st.error(

                    "Tell AURA what you need help with right now."

                )

            else:

                profile.onboarding_context = {

                    "has_business_idea": (

                        has_idea

                        == "Yes, I already have an idea"

                    ),

                    "business_idea": business_idea.strip(),

                    "location": location.strip(),

                    "stage": stage,

                    "resources": resources.strip(),

                    "current_problem": current_problem.strip(),

                }

                profile.onboarding_complete = True

                profile.current_step = "workspace"

                save_profile(profile)

                st.session_state.onboarding_step = "workspace"

                st.rerun()

    else:

        st.title(

            f"Alright, {profile.name}. Let's learn about your business."

        )

        st.info(

            "The Run a Business onboarding flow is coming next."

        )

elif st.session_state.onboarding_step == "workspace":

    profile = get_or_create_profile()

    context = profile.onboarding_context or {}

    business_name = (

        context.get("business_name")

        or context.get("business_idea")

        or "New Business"

    )

    business = BusinessEntity(

        id=f"{profile.user_id}_business_01",

        name=business_name,

        industry=context.get("industry", "Startup"),

        location=context.get("location", ""),

        stage=context.get("stage", "startup"),

        memory_id=f"{profile.user_id}_memory_01",

    )

    current_page = _render_app_sidebar(

        profile

    )

    _render_workspace_actions(profile)

    shared_business_os_pages = {
        "Business OS", "Dashboard", "Command Centre", "Capabilities",
        "Automations", "Connections", "Settings",
    }

    if (

        (profile.purpose == "start_business" or current_page in shared_business_os_pages)

        and render_startup_page(

            current_page,

            profile,

            profile_store,

        )

    ):

        st.stop()

    if current_page == "Business":

        st.title("Business")

        st.write(

            "Your business workspace is being prepared."

        )

        st.caption(

            "This will hold your business profile, goals, "

            "current priorities, and AURA-powered business tools."

        )

        st.stop()

    if current_page == "Dashboard":

        st.title("Dashboard")

        st.write(

            "Your business intelligence dashboard is being prepared."

        )

        st.caption(

            "Only real connected metrics and insights will appear here."

        )

        st.stop()

    if current_page == "Settings":

        st.title("Settings")

        st.write(

            "Manage your AURA account and preferences."

        )

        if st.button(

            "Log Out",

            use_container_width=True,

            key="settings_logout",

        ):

            logout_session(

                session_store,

                st.session_state.get(

                    "auth_session_token"

                ),

            )

            queue_remembered_session(None)

            st.session_state.auth_session_token = None

            st.session_state.authenticated_user_id = None

            for key in list(

                st.session_state.keys()

            ):

                if key.startswith(

                    (

                        "aura_agent_",

                        "messages_",

                        "active_conversation_",

                        "conversation_selector_",

            "transition_",

            "_aura_login_greeting_",

                    )

                ):

                    del st.session_state[key]

            st.session_state.onboarding_step = "auth"

            st.session_state.app_page = "Home"

            st.session_state.auth_mode = "login"

            st.rerun()

        st.stop()

    # Home continues into the existing AURA workspace below.

    legacy_suggestion = st.session_state.pop(

        "aura_chat_suggestion",

        None,

    )

    if legacy_suggestion:
        st.session_state.aura_pending_prompt = legacy_suggestion






    _render_login_greeting(

        profile

    )

    conversation_key = (

        f"active_conversation_{profile.user_id}_{business.id}"

    )

    _login_token = str(

        st.session_state.get(

            "auth_session_token"

        )

        or "anonymous"

    )

    _fresh_home_key = (

        f"_aura_fresh_home_{profile.user_id}_{business.id}"

    )

    if (

        st.session_state.get(

            _fresh_home_key

        )

        != _login_token

    ):

        _fresh_conversation = (

            conversation_store.create(

                user_id=profile.user_id,

                business_id=business.id,

                title="New conversation",

            )

        )

        st.session_state[

            conversation_key

        ] = _fresh_conversation.id



        st.session_state[

            f"_aura_session_started_"

            f"{profile.user_id}_"

            f"{_fresh_conversation.id}"

        ] = False

        st.session_state[

            _fresh_home_key

        ] = _login_token

    selector_key = (

        f"conversation_selector_{profile.user_id}_{business.id}"

    )

    conversations = conversation_store.list_for_user(

        profile.user_id,

        business_id=business.id,

    )

    active_id = st.session_state.get(

        conversation_key

    )

    valid_ids = {

        item.id

        for item in conversations

    }

    if active_id not in valid_ids:

        active_id = (

            conversations[0].id

            if conversations

            else None

        )

    if active_id is None:

        created = conversation_store.create(

            user_id=profile.user_id,

            business_id=business.id,

            title="New conversation",

        )

        active_id = created.id

        conversations = [created]

    st.session_state[conversation_key] = (

        active_id

    )

    conversation_lookup = {

        item.id: item

        for item in conversations

    }

    if (

        selector_key not in st.session_state

        or st.session_state[selector_key]

        not in conversation_lookup

    ):

        st.session_state[selector_key] = (

            active_id

        )

    # Conversation persistence remains active, but its management panel is
    # intentionally hidden so AURA stays focused on the current chat.
    conversation = ensure_conversation(

        store=conversation_store,

        user_id=profile.user_id,

        business_id=business.id,

        conversation_id=st.session_state[

            conversation_key

        ],

        title="New conversation",

    )

    agent_key = (

        f"aura_agent_{profile.user_id}_{conversation.id}"

    )

    if agent_key not in st.session_state:

        st.session_state[agent_key] = AURAChatAgent(

            business,

            user_profile=profile,

            previous_interaction_id=(

                conversation.last_interaction_id

            ),

        )

    agent = st.session_state[agent_key]

    messages_key = (

        f"messages_{profile.user_id}_{conversation.id}"

    )

    if messages_key not in st.session_state:

        st.session_state[messages_key] = (

            conversation_messages_as_chat(

                conversation

            )

        )


    transition_key = f"transition_{profile.user_id}"

    if transition_key not in st.session_state:

        returning_user = getattr(

            profile,

            "has_entered_workspace_before",

            False,

        )

        st.session_state[transition_key] = get_session_transition(

            profile,

            returning=returning_user,

        )

        profile.workspace_visits = (

            getattr(

                profile,

                "workspace_visits",

                0,

            )

            + 1

        )

        profile.has_entered_workspace_before = True

        profile.current_step = "workspace"

        save_profile(profile)

    def _render_chat_turn(role, content):

        """Render one production AURA chat turn."""

        import html

        content = html.escape(

            str(content or "")

        ).replace("\\n", "<br>")

        if role == "user":

            user_html = (

                '<div style="'

                'width:100%;'

                'display:flex;'

                'justify-content:flex-end;'

                'align-items:flex-start;'

                'margin:10px 0 18px 0;'

                '">'

                '<div style="'

                'display:inline-block;'

                'width:auto;'

                'max-width:68%;'

                'padding:11px 16px;'

                'border-radius:22px 22px 6px 22px;'

                'background:rgba(255,255,255,0.09);'

                'border:1px solid rgba(255,255,255,0.13);'

                'box-shadow:'

                'inset 0 1px 0 rgba(255,255,255,0.16),'

                '0 8px 28px rgba(0,0,0,0.16);'

                'backdrop-filter:blur(18px) saturate(160%);'

                '-webkit-backdrop-filter:blur(18px) saturate(160%);'

                'font-size:16px;'

                'line-height:1.5;'

                'overflow-wrap:anywhere;'

                '">'

                + content

                + '</div></div>'

            )

            st.markdown(

                user_html,

                unsafe_allow_html=True,

            )

        else:

            assistant_html = (

                '<div style="'

                'width:100%;'

                'display:flex;'

                'justify-content:flex-start;'

                'margin:8px 0 22px 0;'

                '">'

                '<div style="'

                'max-width:82%;'

                'font-size:16px;'

                'line-height:1.6;'

                'overflow-wrap:anywhere;'

                '">'

                + content

                + '</div></div>'

            )

            st.markdown(

                assistant_html,

                unsafe_allow_html=True,

            )



    _session_started_key = (

        f"_aura_session_started_{profile.user_id}_{conversation.id}"

    )

    _session_started = bool(

        st.session_state.get(

            _session_started_key,

            False,

        )

    )

    if not _session_started:

        _render_aura_signature()

        _render_home_starters(profile)

    else:

        for message in st.session_state[messages_key]:

            _render_chat_turn(

                message.get(

                    "role",

                    "assistant",

                ),

                message.get(

                    "content",

                    "",

                ),

            )





    pending_prompt = st.session_state.pop("aura_pending_prompt", None)
    prompt_is_internal = bool(str(pending_prompt or "").strip())
    chat_value = st.chat_input(
        "Talk to AURA...", key=f"chat_composer_{conversation.id}",
        accept_audio=True, audio_sample_rate=16000,
        accept_file=True, file_type=["wav", "mp3", "aac", "ogg", "flac", "m4a"],
    )
    prompt = str(pending_prompt or "").strip() or None
    used_voice = False
    if prompt:
        pass
    elif isinstance(chat_value, str):
        prompt = chat_value.strip()
    elif chat_value is not None:
        prompt = str(chat_value.text or "").strip()
        voice_audio = chat_value.audio
        if voice_audio is None and chat_value.files:
            voice_audio = chat_value.files[0]
        if voice_audio is not None:
            used_voice = True
            try:
                with st.spinner("Listening..."):
                    transcript = GeminiVoiceTranscriber().transcribe(
                        voice_audio.getvalue(), getattr(voice_audio, "type", "audio/wav")
                    )
                prompt = f"{prompt}\n{transcript}".strip() if prompt else transcript
            except Exception as exc:
                st.error(f"AURA could not understand that recording: {exc}")
                prompt = None

    if prompt:

        if not prompt_is_internal:

            st.session_state[messages_key].append(

                {

                    "role": "user",

                    "content": prompt,

                }

            )


        st.session_state[

            _session_started_key

        ] = True



        if not prompt_is_internal:

            _render_chat_turn(

                "user",

                prompt,

            )


        with st.chat_message("assistant"):

            with st.spinner("AURA is thinking..."):

                try:

                                response = agent.ask(prompt)

                except Exception as exc:

                    response = f"AURA error: {exc}"

            placeholder = st.empty()

            displayed = ""

            words = response.split(" ")

            for index, word in enumerate(words):

                if index == 0:

                    displayed = word

                else:

                    displayed += " " + word

                placeholder.markdown(

                    displayed + " ▌"

                )

                time.sleep(0.12)

            placeholder.markdown(displayed)
            if st.session_state.get("aura_voice_coach"):
                st.html(
                    speech_autoplay_html(response),
                    unsafe_allow_javascript=True,
                )

        st.session_state[messages_key].append(

            {

                "role": "assistant",

                "content": response,

            }

        )

        if not response.startswith("AURA error:"):

            if prompt_is_internal:

                append_internal_turn(

                    store=conversation_store,

                    user_id=profile.user_id,

                    conversation_id=conversation.id,

                    internal_prompt=prompt,

                    assistant_message=response,

                )

            else:

                append_turn(

                    store=conversation_store,

                    user_id=profile.user_id,

                    conversation_id=conversation.id,

                    user_message=prompt,

                    assistant_message=response,

                )

            if not prompt_is_internal and conversation.title in {

                "New conversation",

                "AURA Chat",

            }:

                generated_title = (

                    prompt.strip()

                    .replace("\n", " ")

                )

                if len(generated_title) > 48:

                    generated_title = (

                        generated_title[:45]

                        .rstrip()

                        + "..."

                    )

                if generated_title:

                    conversation_store.rename(

                        profile.user_id,

                        conversation.id,

                        generated_title,

                    )

            save_interaction_id(

                store=conversation_store,

                user_id=profile.user_id,

                conversation_id=conversation.id,

                interaction_id=(

                    agent.previous_interaction_id

                ),

            )

    st.divider()
