
from uuid import uuid4

from core.memory.business_memory import BusinessMemory

from core.memory.vector_memory import VectorBusinessMemory

def test_business_memory_delete(tmp_path):

    memory = BusinessMemory(storage_dir=tmp_path)

    business_id = "delete_json_" + uuid4().hex

    target = "Customers complain about slow service."

    keep = "Saturday mornings are very busy."

    memory.store(business_id, target)

    memory.store(business_id, keep)

    deleted = memory.delete(

        business_id,

        "  CUSTOMERS COMPLAIN ABOUT SLOW SERVICE.  ",

    )

    assert deleted is True

    remaining = memory.retrieve_all(business_id)

    assert target not in remaining

    assert keep in remaining

    # Deleting something already gone must be safe.

    assert memory.delete(business_id, target) is False

def test_vector_memory_delete(tmp_path):

    memory = VectorBusinessMemory(

        persist_dir=str(tmp_path / "vector_store")

    )

    business_id = "delete_vector_" + uuid4().hex

    target = "Customers complain about slow service."

    keep = "Saturday mornings are very busy."

    memory.store(business_id, target)

    memory.store(business_id, keep)

    deleted = memory.delete(

        business_id,

        "  CUSTOMERS COMPLAIN ABOUT SLOW SERVICE.  ",

    )

    assert deleted is True

    remaining = memory.retrieve_all(business_id)

    assert target not in remaining

    assert keep in remaining

    # Deleting something already gone must be safe.

    assert memory.delete(business_id, target) is False


def test_registry_delete_removes_memory_from_both_stores(tmp_path):

    from core.ai.chat.aura_tool_registry import AURAToolRegistry

    class Business:

        id = "registry_delete_" + uuid4().hex

    registry = AURAToolRegistry(Business())

    # Isolate this test from normal runtime storage.

    registry.business_memory = BusinessMemory(

        storage_dir=tmp_path / "json_memory"

    )

    registry.vector_memory = VectorBusinessMemory(

        persist_dir=str(tmp_path / "vector_memory")

    )

    target = "Friday evenings have slow service."

    stored = registry.store_business_memory(target)

    assert stored["stored"] is True

    result = registry.delete_business_memory(

        "  FRIDAY EVENINGS HAVE SLOW SERVICE.  "

    )

    assert result["deleted"] is True

    assert result["file_deleted"] is True

    assert result["vector_deleted"] is True

    assert target not in registry.business_memory.retrieve_all(

        Business.id

    )

    assert target not in registry.vector_memory.retrieve_all(

        Business.id

    )

