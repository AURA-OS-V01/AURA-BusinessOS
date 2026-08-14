from datetime import datetime, timezone

from core.automation import AutomationStore


def test_daily_automation_is_persistent_and_due(tmp_path):
    store = AutomationStore(tmp_path / "automations")
    now = datetime(2026, 8, 14, 10, 0, tzinfo=timezone.utc)
    created = store.create(
        business_id="business_01",
        name="Daily progress review",
        action_type="startup_progress_review",
        instructions="Review the startup roadmap and identify the next task.",
        frequency="daily",
        time_of_day="11:30",
        now=now,
    )

    restarted = AutomationStore(tmp_path / "automations")
    assert restarted.get("business_01", created["id"])["name"] == created["name"]
    assert restarted.due(
        "business_01",
        datetime(2026, 8, 14, 11, 29, tzinfo=timezone.utc),
    ) == []
    assert len(
        restarted.due(
            "business_01",
            datetime(2026, 8, 14, 11, 30, tzinfo=timezone.utc),
        )
    ) == 1


def test_weekly_automation_pause_resume_and_mark_run(tmp_path):
    store = AutomationStore(tmp_path / "automations")
    now = datetime(2026, 8, 14, 10, 0, tzinfo=timezone.utc)  # Friday
    created = store.create(
        business_id="business_01",
        name="Monday review",
        action_type="business_health_review",
        instructions="Review business health every Monday.",
        frequency="weekly",
        time_of_day="09:00",
        day_of_week="monday",
        now=now,
    )
    assert created["next_run_at"].startswith("2026-08-17T09:00:00")
    assert store.set_status("business_01", created["id"], "paused") is True
    assert store.due(
        "business_01",
        datetime(2026, 8, 17, 10, 0, tzinfo=timezone.utc),
    ) == []
    assert store.set_status("business_01", created["id"], "active") is True
    updated = store.mark_run(
        "business_01",
        created["id"],
        datetime(2026, 8, 17, 10, 0, tzinfo=timezone.utc),
        result={"status": "completed"},
    )
    assert updated["last_run_at"].startswith("2026-08-17T10:00:00")
    assert updated["next_run_at"].startswith("2026-08-24T09:00:00")
    assert updated["last_run_result"] == {"status": "completed"}


def test_unsafe_automation_action_is_rejected(tmp_path):
    store = AutomationStore(tmp_path / "automations")
    try:
        store.create(
            business_id="business_01",
            name="Send money",
            action_type="send_payment",
            instructions="Send a payment automatically.",
            frequency="daily",
        )
    except ValueError as exc:
        assert "unsafe" in str(exc).lower()
    else:
        raise AssertionError("Unsafe automation action was accepted.")
