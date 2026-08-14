from types import SimpleNamespace

from core.research import GroundedMarketResearch


class FakeModels:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


def test_market_research_uses_google_search_and_returns_sources():
    web = SimpleNamespace(title="Source", uri="https://example.com/evidence")
    metadata = SimpleNamespace(grounding_chunks=[SimpleNamespace(web=web)])
    response = SimpleNamespace(
        text="Evidence-backed finding.",
        candidates=[SimpleNamespace(grounding_metadata=metadata)],
    )
    models = FakeModels(response)
    service = GroundedMarketResearch(client=SimpleNamespace(models=models), model="test-model")

    result = service.research("Is there demand?", "Mobile car wash")

    assert result["grounded"] is True
    assert result["sources"][0]["uri"] == "https://example.com/evidence"
    tool = models.calls[0]["config"].tools[0]
    assert tool.google_search is not None


def test_market_research_labels_unsourced_output_as_unverified():
    response = SimpleNamespace(text="Analysis only.", candidates=[])
    service = GroundedMarketResearch(
        client=SimpleNamespace(models=FakeModels(response)), model="test-model"
    )

    result = service.research("What is the market size?")

    assert result["grounded"] is False
    assert "not verified" in result["warning"]
