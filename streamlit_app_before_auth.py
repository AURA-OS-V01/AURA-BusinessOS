
import streamlit as st

from core.user import (

    AURAUserProfile,

    AURAUserProfileStore,

)

st.set_page_config(

    page_title="AURA",

    page_icon="◉",

    layout="centered",

)

# ============================================================

# TEMPORARY USER ID

# Real account identity will replace this later.

# ============================================================

USER_ID = "local_user"

profile_store = AURAUserProfileStore()

profile = profile_store.load(USER_ID)

# ============================================================

# SESSION STATE

# ============================================================

if "onboarding_step" not in st.session_state:

    if profile is None:

        st.session_state.onboarding_step = "name"

    elif not profile.name:

        st.session_state.onboarding_step = "name"

    elif not profile.purpose:

        st.session_state.onboarding_step = "purpose"

    elif not profile.onboarding_complete:

        st.session_state.onboarding_step = "personal_intelligence"

    else:

        st.session_state.onboarding_step = "complete"

# ============================================================

# HELPERS

# ============================================================

def save_profile(profile):

    profile_store.save(profile)

def get_or_create_profile():

    current = profile_store.load(USER_ID)

    if current is None:

        current = AURAUserProfile(

            user_id=USER_ID,

        )

    return current

# ============================================================

# WELCOME / NAME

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

        "You will be able to change this later in settings."

    )

    if st.button(

        "Continue",

        use_container_width=True,

    ):

        profile.personal_intelligence_enabled = enabled

        save_profile(profile)

        st.session_state.onboarding_step = "complete"

        st.rerun()

# ============================================================

# NEXT STAGE

# ============================================================

elif st.session_state.onboarding_step == "complete":

    profile = get_or_create_profile()

    st.title(f"You're set, {profile.name}.")

    if profile.purpose == "start_business":

        st.write(

            "AURA now knows you're here to build a business."

        )

    else:

        st.write(

            "AURA now knows you're here to run a business."

        )

    if profile.personal_intelligence_enabled:

        st.success("Personal Intelligence: On")

    else:

        st.info("Personal Intelligence: Off")

    st.write("")

    st.subheader("Next: Create or sign in to your AURA account")

    st.caption(

        "We'll build the account and remember-login system next."

    )

