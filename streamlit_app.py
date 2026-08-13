
import streamlit as st
import random
import time

from core.user import (

    AURAUserProfile,

    AURAUserProfileStore,

)

from core.ai.chat.aura_chat_agent import AURAChatAgent

from core.business.business_entity import BusinessEntity

from core.conversations.conversation_store import ConversationStore

from core.conversations.conversation_runtime import (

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

    page_icon="◉",

    layout="centered",

)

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

if "temp_user_id" not in st.session_state:

    st.session_state.temp_user_id = "local_user"

if "authenticated_user_id" not in st.session_state:

    st.session_state.authenticated_user_id = None

    remembered_session = session_store.load_session()

    if (

        remembered_session

        and remembered_session.get("remember_me") is True

        and remembered_session.get("user_id")

    ):

        remembered_user_id = remembered_session["user_id"]

        remembered_profile = profile_store.load(

            remembered_user_id

        )

        if remembered_profile is not None:

            st.session_state.authenticated_user_id = (

                remembered_user_id

            )

if "auth_mode" not in st.session_state:

    st.session_state.auth_mode = "create"

def current_user_id():

    return (

        st.session_state.authenticated_user_id

        or st.session_state.temp_user_id

    )

def load_profile():

    return profile_store.load(

        current_user_id()

    )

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

        profile = AURAUserProfile(

            user_id=current_user_id(),

        )

    return profile

profile = load_profile()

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

    create_tab, login_tab = st.tabs(

        [

            "Create Account",

            "Log In",

        ]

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

                    if remember_me:

                        session_store.create_session(

                            user_id=account.user_id,

                            remember_me=True,

                        )

                    else:

                        session_store.clear_session()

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

                if login_remember:

                    session_store.create_session(

                        user_id=account.user_id,

                        remember_me=True,

                    )

                else:

                    session_store.clear_session()

                logged_in_profile = profile_store.load(

                    account.user_id

                )

                if logged_in_profile is None:

                    st.error(

                        "Account exists, but the AURA profile "

                        "could not be found."

                    )

                else:

                    st.session_state.onboarding_step = "complete"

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

        context.get("business_idea")

        or "New Business"

    )

    business = BusinessEntity(

        id=f"{profile.user_id}_business_01",

        name=business_name,

        industry="Startup",

        location=context.get("location", ""),

        stage=context.get("stage", "startup"),

        memory_id=f"{profile.user_id}_memory_01",

    )

    conversation_key = (

        f"active_conversation_{profile.user_id}_{business.id}"

    )

    existing_conversation_id = st.session_state.get(

        conversation_key

    )

    conversation = ensure_conversation(

        store=conversation_store,

        user_id=profile.user_id,

        business_id=business.id,

        conversation_id=existing_conversation_id,

        title="AURA Chat",

    )

    st.session_state[conversation_key] = (

        conversation.id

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

    st.title("AURA")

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

    st.subheader(

        st.session_state[transition_key]

    )

    for message in st.session_state[messages_key]:

        with st.chat_message(message["role"]):

            st.write(message["content"])

    prompt = st.chat_input(

        "Talk to AURA..."

    )

    if prompt:

        st.session_state[messages_key].append(

            {

                "role": "user",

                "content": prompt,

            }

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

        st.session_state[messages_key].append(

            {

                "role": "assistant",

                "content": response,

            }

        )

        if not response.startswith("AURA error:"):

            append_turn(

                store=conversation_store,

                user_id=profile.user_id,

                conversation_id=conversation.id,

                user_message=prompt,

                assistant_message=response,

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

    if st.button(

        "Log Out",

        use_container_width=True,

    ):

        session_store.clear_session()

        st.session_state.authenticated_user_id = None

        st.session_state.onboarding_step = "auth"

        st.rerun()


