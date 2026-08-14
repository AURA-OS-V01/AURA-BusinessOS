from types import SimpleNamespace

from core.ai.chat.aura_chat_agent import AURAChatAgent
from core.ai.chat.aura_tool_registry import AURAToolRegistry
from core.automation import AutomationStore
from core.business.command_center import BusinessCommandCenter
from core.user.user_profile import AURAUserProfile
from core.user.user_profile_store import AURAUserProfileStore


def build_registry(tmp_path):
    profile_store = AURAUserProfileStore(tmp_path / "users")
    profile = AURAUserProfile(
        user_id="chat_startup_user",
        name="David",
        purpose="start_business",
        onboarding_complete=True,
        onboarding_context={
            "business_idea": "AI automation agency",
            "stage": "Just exploring",
        },
    )
    profile_store.save(profile)
    business = SimpleNamespace(id="chat_startup_user_business_01")
    registry = AURAToolRegistry(
        business,
        user_profile=profile,
        profile_store=profile_store,
        automation_store=AutomationStore(tmp_path / "automations"),
        command_center=BusinessCommandCenter(tmp_path / "command_center"),
    )
    return registry, profile_store, profile


def test_chat_tools_do_startup_work_and_persist_results(tmp_path):
    registry, profile_store, profile = build_registry(tmp_path)

    validation = registry.validate_startup_idea(
        business_idea="AI automation agency",
        target_customer="small retailers",
        problem_clarity=4,
        customer_clarity=4,
        urgency=3,
        willingness_to_pay=3,
        customer_access=4,
    )
    offer = registry.build_startup_offer(
        target_customer="small retailers",
        problem="manual stock tracking",
        solution="a mobile inventory service",
        outcome="reduce stock-outs",
    )
    pricing = registry.calculate_startup_pricing(
        currency="USD",
        selling_price=50,
        variable_cost=20,
        monthly_fixed_cost=300,
        expected_monthly_sales=20,
    )

    assert validation["result"]["score"] == 72
    assert offer["statement"].startswith("We help small retailers")
    assert pricing["result"]["break_even_units"] == 10

    loaded = profile_store.load(profile.user_id)
    workspace = loaded.onboarding_context["startup_workspace"]
    assert set(workspace) >= {"idea_validation", "offer", "pricing"}


def test_chat_can_only_propose_automation_until_owner_approves(tmp_path):
    registry, _, _ = build_registry(tmp_path)
    proposed = registry.propose_business_automation_change(
        change_type="create",
        reason="The owner wants a daily priority review.",
        name="Daily reminder",
        action_type="reminder",
        instructions="Review today's most important startup task.",
        frequency="daily",
        time_of_day="09:00",
    )

    assert proposed["owner_approval_required"] is True
    assert proposed["automation_changed"] is False
    assert registry.list_business_automations()["count"] == 0

    request_id = proposed["change_request"]["id"]
    approved = registry.automation_approval_manager.approve(
        registry.business.id,
        request_id,
        owner_id="chat_startup_user",
    )
    assert approved["approved"] is True
    assert registry.list_business_automations()["count"] == 1


def test_gemini_definitions_include_chat_native_tools(tmp_path):
    registry, _, profile = build_registry(tmp_path)
    agent = AURAChatAgent.__new__(AURAChatAgent)
    agent.registry = registry
    agent.user_profile = profile
    definitions = agent._build_tool_definitions()
    names = {item["name"] for item in definitions}

    assert "validate_startup_idea" in names
    assert "calculate_startup_pricing" in names
    assert "propose_business_automation_change" in names
    assert "list_automation_change_requests" in names
    assert "create_business_automation" not in names
    assert "pause_business_automation" not in names
    assert "resume_business_automation" not in names
    assert "run_business_automation" not in names
    assert "route_incoming_lead" in names
    assert "record_business_metrics" in names
    assert "get_aura_capabilities" in names
    assert "get_connection_requirements" in names
    assert "get_daily_executive_briefing" in names
    assert "create_business_goal" in names
    assert "record_inventory_level" in names
    assert "forecast_business_sales" in names
    assert "approve_external_action" not in names


def test_chat_command_center_tools_use_isolated_local_records(tmp_path):
    registry, _, _ = build_registry(tmp_path)
    goal = registry.create_business_goal("Reach first $1,000", "revenue", 1000, 100)
    task = registry.create_business_task("Contact five leads", "David", "high")
    risk = registry.create_business_risk(
        "No repeat customers", 4, 4, "Introduce a follow-up offer", "David"
    )
    briefing = registry.get_daily_executive_briefing()

    assert goal["progress_percent"] == 10
    assert task["status"] == "open"
    assert risk["score"] == 16
    assert any("high-priority" in item for item in briefing["priorities"])
    assert registry.get_connection_requirements("gmail")["connection"]["active"] is False
