
from types import SimpleNamespace

from core.user.onboarding_router import (

    resolve_post_login_step,

)

def test_returning_user_goes_directly_to_workspace():

    profile = SimpleNamespace(

        onboarding_complete=True,

        current_step="workspace",

        has_entered_workspace_before=True,

    )

    assert (

        resolve_post_login_step(profile)

        == "workspace"

    )

def test_previous_workspace_visit_overrides_old_step():

    profile = SimpleNamespace(

        onboarding_complete=True,

        current_step="complete",

        has_entered_workspace_before=True,

    )

    assert (

        resolve_post_login_step(profile)

        == "workspace"

    )

def test_workspace_step_routes_to_workspace():

    profile = SimpleNamespace(

        onboarding_complete=True,

        current_step="workspace",

        has_entered_workspace_before=False,

    )

    assert (

        resolve_post_login_step(profile)

        == "workspace"

    )

def test_first_time_user_still_gets_setup():

    profile = SimpleNamespace(

        onboarding_complete=False,

        current_step="complete",

        has_entered_workspace_before=False,

        name="David",

        purpose="start_business",

    )

    assert (

        resolve_post_login_step(profile)

        == "setup_business"

    )

def test_new_profile_starts_with_identity_setup():

    profile = SimpleNamespace(

        onboarding_complete=False,

        current_step="setup_identity",

        has_entered_workspace_before=False,

        name="",

        purpose=None,

    )

    assert resolve_post_login_step(profile) == "setup_identity"

def test_resumable_setup_step_is_preserved():

    profile = SimpleNamespace(

        onboarding_complete=False,

        current_step="setup_connections",

        has_entered_workspace_before=False,

        name="David",

        purpose="run_business",

    )

    assert resolve_post_login_step(profile) == "setup_connections"

def test_missing_profile_returns_auth():

    assert (

        resolve_post_login_step(None)

        == "auth"

    )
