
def resolve_post_login_step(profile):

    """

    Route an authenticated user using their persisted profile state.

    A returning user who has already entered the workspace must never

    be forced through startup onboarding again.

    """

    if profile is None:

        return "auth"

    if (

        getattr(

            profile,

            "has_entered_workspace_before",

            False,

        )

        or getattr(profile, "onboarding_complete", False)

    ):

        return "workspace"

    current_step = getattr(

        profile,

        "current_step",

        None,

    )

    if current_step == "workspace":

        return "workspace"

    setup_steps = {

        "setup_identity",

        "setup_mode",

        "setup_personal_intelligence",

        "setup_business",

        "setup_connections",

    }

    if current_step in setup_steps:

        return current_step

    if not str(getattr(profile, "name", "") or "").strip():

        return "setup_identity"

    if getattr(profile, "purpose", None) not in {

        "start_business",

        "run_business",

    }:

        return "setup_mode"

    # Legacy incomplete profiles resume at the business-context step.

    return "setup_business"
