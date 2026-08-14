from core.automation import (
    AutomationApprovalManager,
    AutomationChangeRequestStore,
    AutomationStore,
)


def manager(tmp_path):
    return AutomationApprovalManager(
        AutomationStore(tmp_path / "automations"),
        AutomationChangeRequestStore(tmp_path / "requests"),
    )


def create_payload():
    return {
        "name": "Daily review",
        "action_type": "reminder",
        "instructions": "Review the owner priorities.",
        "frequency": "daily",
        "time_of_day": "09:00",
    }


def test_proposal_is_deduplicated_and_does_not_mutate(tmp_path):
    approvals = manager(tmp_path)
    first = approvals.propose(
        business_id="b1", change_type="create", payload=create_payload(), reason="Owner request"
    )
    second = approvals.propose(
        business_id="b1", change_type="create", payload=create_payload(), reason="Owner request"
    )

    assert approvals.automation_store.list("b1") == []
    assert second["id"] == first["id"]
    assert second["deduplicated"] is True


def test_only_explicit_owner_resolution_applies_or_rejects_request(tmp_path):
    approvals = manager(tmp_path)
    rejected = approvals.propose(
        business_id="b1", change_type="create", payload=create_payload(), reason="Test"
    )
    assert approvals.reject("b1", rejected["id"], "owner-1")["rejected"] is True
    assert approvals.automation_store.list("b1") == []

    pending = approvals.propose(
        business_id="b1", change_type="create", payload=create_payload(), reason="Try again"
    )
    approved = approvals.approve("b1", pending["id"], "owner-1")

    assert approved["approved"] is True
    record = approvals.automation_store.list("b1")[0]
    assert record["approved_by"] == "owner-1"
    assert record["approval_request_id"] == pending["id"]
