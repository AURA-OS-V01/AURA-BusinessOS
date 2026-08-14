from core.operations import OperationsHub


class FakeConnector:
    def __init__(self, channel): self.channel = channel
    def status(self): return {"channel": self.channel, "configured": True, "missing": []}
    def send_text(self, recipient, message): return {"id": "wa-1"}
    def send_email(self, recipient, subject, message): return {"id": "mail-1"}


def hub(tmp_path):
    return OperationsHub(tmp_path, FakeConnector("whatsapp"), FakeConnector("gmail"))


def test_lead_routing_and_dashboard(tmp_path):
    result = hub(tmp_path).route_lead("b1", "Tari", "+263", "Website", 5, 4, "WhatsApp")
    assert result["priority"] == "hot"
    assert result["route"] == "immediate_owner_review"


def test_message_requires_approval_and_scheduled_send(tmp_path):
    operations = hub(tmp_path)
    action = operations.queue_message("b1", "gmail", "a@example.com", "Hello")
    assert action["approval_status"] == "pending"
    assert operations.run_due_approved_actions("b1")["count"] == 0
    assert operations.approve_action("b1", action["id"])["approved"]
    result = operations.run_due_approved_actions("b1")
    assert result["results"][0]["sent"]


def test_owner_can_reject_external_action(tmp_path):
    operations = hub(tmp_path)
    action = operations.queue_message("b1", "gmail", "a@example.com", "Hello")

    rejected = operations.reject_action("b1", action["id"], "owner-1")

    assert rejected["rejected"] is True
    assert rejected["action"]["delivery_status"] == "cancelled"
    assert rejected["action"]["rejected_by"] == "owner-1"
    assert operations.dashboard("b1")["pending_approvals"] == []


def test_assets_ads_extraction_onboarding_and_alerts(tmp_path):
    operations = hub(tmp_path)
    assert operations.save_asset("b1", "proposal", "Deal", "Draft")["status"] == "draft"
    assert operations.optimise_ad(1000, 5, 20, 0)["ctr_percent"] == 0.5
    assert operations.extract_data("name,value\nA,2\n", "csv")["row_count"] == 1
    assert len(operations.onboard_customer("b1", "Client", "x@y.com", "Plan", "Owner")["checklist"]) == 4
    assert operations.create_alert("b1", "Low leads", "leads < 2", "gmail", "x@y.com")["approval_required"]


def test_real_metrics_feed_dashboard(tmp_path):
    operations = hub(tmp_path)
    metric = operations.record_metrics("b1", "August 2026", "usd", 1500, 450, 8, 20, 4)
    dashboard = operations.dashboard("b1")
    assert metric["net_profit"] == 1050
    assert metric["conversion_rate"] == 20
    assert dashboard["metrics"][-1]["currency"] == "USD"
    assert dashboard["recent_activity"][0]["kind"] == "metric"


def test_department_updates_and_growth_use_recorded_business_data(tmp_path):
    operations = hub(tmp_path)
    update = operations.record_department_update(
        "b1", "marketing", "August 2026", {"qualified_leads": 18, "spend": 220}
    )
    operations.record_metrics("b1", "August 2026", "USD", 400, 900, 3, 20, 1)

    dashboard = operations.dashboard("b1")
    recommendations = operations.growth_recommendations("b1")

    assert update["verified_input"] is True
    assert dashboard["latest_department_updates"]["marketing"]["metrics"]["qualified_leads"] == 18
    assert any(item["priority"] == "critical" for item in recommendations["recommendations"])


def test_proactive_alerts_are_deduplicated(tmp_path):
    operations = hub(tmp_path)
    operations.record_metrics("b1", "August 2026", "USD", 400, 900, 3, 20, 1)

    first = operations.evaluate_proactive_alerts("b1")
    second = operations.evaluate_proactive_alerts("b1")

    assert len(first["created"]) == 2
    assert len(second["created"]) == 0
    assert len(second["deduplicated"]) == 2


def test_bundle_and_innovation_analysis(tmp_path):
    operations = hub(tmp_path)
    bundles = operations.analyse_bundle_opportunities(
        "b1",
        "order_id,item\n1,Wash\n1,Wax\n2,Wash\n2,Wax\n3,Wash\n",
        "csv",
    )
    innovation = operations.analyse_innovation_opportunity(
        "b1", "Fleet plan", "Fleets need predictable cleaning", "Three owner interviews", 5, 4, 4
    )

    assert bundles["bundle_candidates"][0]["items"] == ["Wash", "Wax"]
    assert bundles["bundle_candidates"][0]["orders_together"] == 2
    assert innovation["decision_band"] == "test"
