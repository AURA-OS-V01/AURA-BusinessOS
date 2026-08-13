
from core.business.business_entity import BusinessEntity

from core.ai.chat.aura_tool_registry import AURAToolRegistry

def make_business():

    return BusinessEntity(

        id="b_memory_update_test",

        name="Memory Update Test Business",

        industry="Testing",

        location="Harare",

        stage="startup",

        memory_id="mem_update_test",

    )

def test_update_business_memory_updates_both_stores():

    business = make_business()

    tools = AURAToolRegistry(business)

    old = "Customers complain about slow service on Friday evenings."

    new = "Customers complain about slow service on Saturday afternoons."

    tools.delete_business_memory(old)

    tools.delete_business_memory(new)

    stored = tools.store_business_memory(old)

    assert stored["stored"] is True

    result = tools.update_business_memory(old, new)

    assert result["updated"] is True

    assert result["file_updated"] is True

    assert result["vector_updated"] is True

    file_memories = tools.business_memory.retrieve_all(business.id)

    collection = tools.vector_memory._get_collection(business.id)

    data = collection.get(include=["documents"])

    vector_memories = data.get("documents", []) or []

    assert old not in file_memories

    assert old not in vector_memories

    assert new in file_memories

    assert new in vector_memories

def test_update_missing_memory_returns_false():

    business = make_business()

    tools = AURAToolRegistry(business)

    old = "This memory should not exist."

    new = "Replacement memory."

    tools.delete_business_memory(old)

    tools.delete_business_memory(new)

    result = tools.update_business_memory(old, new)

    assert result["updated"] is False

    assert result["file_updated"] is False

    assert result["vector_updated"] is False

