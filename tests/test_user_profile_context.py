
from core.ai.chat.aura_chat_agent import AURAChatAgent

from core.user.user_profile import AURAUserProfile

from core.user.user_profile_store import AURAUserProfileStore

def build_agent_without_gemini(profile=None):

    agent = AURAChatAgent.__new__(AURAChatAgent)

    agent.user_profile = profile

    return agent

def test_user_context_contains_saved_profile_information():

    profile = AURAUserProfile(

        user_id="profile_context_test",

        name="David",

        purpose="start_business",

        personal_intelligence_enabled=True,

        onboarding_complete=True,

        onboarding_context={

            "business_idea": "AI automation company",

            "location": "Zimbabwe",

            "stage": "idea",

            "resources": "Laptop and internet",

            "current_problem": "Finding the first paying customer",

        },

    )

    agent = build_agent_without_gemini(profile)

    context = agent._build_user_context()

    assert "Name: David" in context

    assert "AURA purpose: Start a Business" in context

    assert "Business idea: AI automation company" in context

    assert "Location: Zimbabwe" in context

    assert "Stage: idea" in context

    assert "Available resources: Laptop and internet" in context

    assert "Finding the first paying customer" in context

    assert "Personal Intelligence: enabled" in context

def test_personal_intelligence_disabled_uses_neutral_behavior():

    profile = AURAUserProfile(

        user_id="profile_pi_disabled",

        name="David",

        purpose="run_business",

        personal_intelligence_enabled=False,

    )

    agent = build_agent_without_gemini(profile)

    context = agent._build_user_context()

    assert "AURA purpose: Run a Business" in context

    assert "Personal Intelligence: disabled" in context

    assert "neutral and professional" in context

    assert "trusted professional close friend" not in context

def test_no_profile_returns_no_user_context():

    agent = build_agent_without_gemini(None)

    assert agent._build_user_context() == ""

def test_user_context_contains_saved_startup_tool_outputs():

    profile = AURAUserProfile(

        user_id="startup_tool_context",

        name="David",

        purpose="start_business",

        onboarding_context={

            "startup_workspace": {

                "idea_validation": {

                    "result": {

                        "score": 72,

                        "band": "Promising",

                    }

                },

                "offer": {

                    "statement": "We help shops reduce stock-outs."

                },

                "pricing": {

                    "currency": "USD",

                    "result": {

                        "contribution_per_sale": 30,

                        "gross_margin_percent": 60,

                        "break_even_units": 10,

                    },

                },

                "launch_plan": {

                    "goal": "Win the first three customers",

                    "total_planned_outreach": 60,

                },

            }

        },

    )

    context = build_agent_without_gemini(profile)._build_user_context()

    assert "Saved validation: 72/100, Promising" in context

    assert "Saved offer: We help shops reduce stock-outs." in context

    assert "contribution USD 30 per sale" in context

    assert "Saved launch plan: Win the first three customers" in context

def test_user_profile_survives_restart(tmp_path):

    store = AURAUserProfileStore(

        storage_dir=str(tmp_path / "users")

    )

    original = AURAUserProfile(

        user_id="persistent_profile_test",

        name="David",

        purpose="start_business",

        personal_intelligence_enabled=True,

        onboarding_complete=True,

        onboarding_context={

            "business_idea": "AI automation company",

            "location": "Zimbabwe",

            "current_problem": "Get first customer",

        },

        current_step="complete",

        workspace_visits=3,

        has_entered_workspace_before=True,

    )

    store.save(original)

    # Simulate a fresh process/store instance.

    restarted_store = AURAUserProfileStore(

        storage_dir=str(tmp_path / "users")

    )

    loaded = restarted_store.load(

        "persistent_profile_test"

    )

    assert loaded is not None

    assert loaded.user_id == original.user_id

    assert loaded.name == "David"

    assert loaded.purpose == "start_business"

    assert loaded.personal_intelligence_enabled is True

    assert loaded.onboarding_complete is True

    assert loaded.onboarding_context == original.onboarding_context

    assert loaded.current_step == "complete"

    assert loaded.workspace_visits == 3

    assert loaded.has_entered_workspace_before is True
