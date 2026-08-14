import pytest

from core.ai.chat.aura_tool_registry import AURAToolRegistry
from core.business.command_center import BusinessCommandCenter
from core.operations import OperationsHub


def test_command_center_records_operating_context_and_audit(tmp_path):
    center = BusinessCommandCenter(tmp_path)
    center.create_goal("b1", "Reach monthly revenue", "revenue", 5000, 1250, "2026-12-31")
    center.create_task("b1", "Call hot leads", "David", "high")
    center.add_knowledge("b1", "Friday demand", "Customers prefer evening service", "owner")
    center.create_risk("b1", "Single supplier", 4, 5, "Qualify a backup supplier", "David")
    center.record_inventory("b1", "Car shampoo", 2, 3, "bottles")
    center.create_support_ticket("b1", "Tari", "Late arrival", "high", "David")

    dashboard = center.dashboard("b1")

    assert dashboard["goals"][0]["progress_percent"] == 25
    assert dashboard["high_risks"][0]["score"] == 20
    assert dashboard["low_stock"][0]["stock_status"] == "reorder"
    assert len(dashboard["recent_audit"]) == 6
    assert center.search_knowledge("b1", "evening customers")["count"] == 1


def test_command_center_math_is_deterministic():
    assert BusinessCommandCenter.cash_runway(600, 100, 300)["runway_months"] == 3
    assert BusinessCommandCenter.customer_lifetime_value(20, 12, 2, 50)["contribution_ltv"] == 240
    assert BusinessCommandCenter.campaign_profitability(1000, 200, 100)["profit"] == 700
    forecast = BusinessCommandCenter.forecast_sales([100, 120, 150], 2)
    assert forecast["forecast"] == [175.0, 200.0]
    with pytest.raises(ValueError):
        BusinessCommandCenter.forecast_sales([100], 2)


def test_executive_briefing_only_uses_recorded_exceptions(tmp_path):
    center = BusinessCommandCenter(tmp_path)
    center.create_task("b1", "Resolve complaint", "David", "critical")
    briefing = center.executive_briefing(
        "b1",
        {"pending_approvals": [{"id": "a1"}], "lead_pipeline": {"hot": 2}, "metrics": []},
    )

    assert any("external action" in item for item in briefing["priorities"])
    assert any("hot lead" in item for item in briefing["priorities"])
    assert any("verified reporting period" in item for item in briefing["priorities"])
    assert briefing["data_basis"] == "Recorded AURA business data only."


def test_command_center_records_owner_updates_without_losing_history(tmp_path):
    center = BusinessCommandCenter(tmp_path)
    goal = center.create_goal("b1", "Reach monthly revenue", "revenue", 5000, 1000)
    task = center.create_task("b1", "Call hot leads", "David", "high")
    risk = center.create_risk("b1", "Single supplier", 4, 5, "Find a backup", "David")
    stock = center.record_inventory("b1", "Car shampoo", 2, 3, "bottles")
    ticket = center.create_support_ticket("b1", "Tari", "Late arrival", "high", "David")
    experiment = center.create_experiment(
        "b1", "Fleet offer", "Fleets prefer a subscription", "qualified calls", 50, 14, "Stop at 0 replies"
    )

    assert center.update_goal_progress("b1", goal["id"], 5000)["status"] == "achieved"
    assert center.complete_task("b1", task["id"])["status"] == "completed"
    assert center.resolve_risk("b1", risk["id"], "Backup supplier qualified")["status"] == "resolved"
    assert center.adjust_inventory("b1", stock["id"], 8)["stock_status"] == "sufficient"
    assert center.close_support_ticket("b1", ticket["id"], "Customer contacted")["status"] == "closed"
    assert center.update_experiment_status("b1", experiment["id"], "running")["status"] == "running"

    dashboard = center.dashboard("b1")
    snapshot = center.export_snapshot("b1")
    assert dashboard["open_tasks"] == []
    assert dashboard["high_risks"] == []
    assert dashboard["low_stock"] == []
    assert len(snapshot["collections"]["audit_events"]) == 12


def test_owner_agent_can_apply_explicit_command_center_updates(tmp_path):
    class Business:
        id = "b1"

    center = BusinessCommandCenter(tmp_path / "command")
    registry = AURAToolRegistry(
        Business(),
        command_center=center,
        operations_hub=OperationsHub(tmp_path / "operations"),
    )
    goal = registry.create_business_goal("Reach revenue", "revenue", 1000, 250)
    task = registry.create_business_task("Call lead", "David", "high")

    assert registry.update_business_goal(goal["id"], 1000)["status"] == "achieved"
    assert registry.complete_business_task(task["id"])["status"] == "completed"
    assert "update_business_goal" in registry.names()
    assert "complete_business_task" in registry.for_gemini()
    assert registry.schemas()["complete_business_task"]["required"] == ["task_id"]
