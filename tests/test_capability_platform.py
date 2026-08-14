from core.integrations import GmailConnector, WhatsAppConnector
from core.platform import IntegrationRegistry, capability_catalog, capability_summary


def test_capability_catalog_is_large_unique_and_truthful():
    records = capability_catalog()
    summary = capability_summary()

    assert summary["total"] >= 140
    assert len({item["id"] for item in records}) == len(records)
    assert summary["by_status"]["local_ready"] >= 70
    assert summary["by_status"]["connection_required"] >= 45
    assert set(summary["by_mode"]) == {"Build", "Run", "Manage", "Grow"}
    assert all(item["status"] in {"local_ready", "foundation_ready", "connection_required"} for item in records)


def test_every_external_connection_is_inactive_by_default(monkeypatch, tmp_path):
    token_file = tmp_path / "token.json"
    token_file.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("GOOGLE_OAUTH_TOKEN_FILE", str(token_file))
    monkeypatch.setenv("WHATSAPP_ACCESS_TOKEN", "present")
    monkeypatch.setenv("WHATSAPP_PHONE_NUMBER_ID", "present")
    monkeypatch.setenv("WHATSAPP_GRAPH_API_VERSION", "v99")
    monkeypatch.setenv("AURA_EXTERNAL_CONNECTIONS_ENABLED", "true")

    statuses = IntegrationRegistry().statuses()

    assert len(statuses) >= 30
    assert not any(item["active"] or item["configured"] for item in statuses)
    assert all(item["activation_locked"] for item in statuses)
    assert GmailConnector().status()["configured"] is False
    assert WhatsAppConnector().status()["configured"] is False


def test_connection_lookup_accepts_provider_name():
    connection = IntegrationRegistry().status("Gmail / Google Workspace")
    assert connection["provider"] == "gmail"
    assert connection["status"] == "not_connected"
