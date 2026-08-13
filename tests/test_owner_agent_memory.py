
from core.ai.chat.aura_tool_registry import AURAToolRegistry

class TestBusiness:

    id = "test_owner_agent_memory"

def test_store_business_memory():

    registry = AURAToolRegistry(TestBusiness())

    result = registry.store_business_memory(

        "Customers complain about slow service on Friday evenings."

    )

    assert result["stored"] is True

    assert "Friday evenings" in result["memory"]

def test_semantic_business_memory_search():

    registry = AURAToolRegistry(TestBusiness())

    registry.store_business_memory(

        "Customers complain about slow service on Friday evenings."

    )

    result = registry.search_business_memory(

        "What customer service problems happen near the weekend?"

    )

    assert result["count"] >= 1

    assert any(

        "slow service" in memory.lower()

        for memory in result["memories"]

    )

def test_recent_business_memory():

    registry = AURAToolRegistry(TestBusiness())

    registry.store_business_memory(

        "Saturday mornings are our busiest period."

    )

    result = registry.get_recent_business_memories(limit=5)

    assert result["count"] >= 1

    assert any(

        "Saturday mornings" in memory

        for memory in result["memories"]

    )

