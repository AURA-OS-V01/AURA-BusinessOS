
from core.memory.user_memory import UserMemory

from core.memory.user_vector_memory import VectorUserMemory

def test_user_memory_is_persistent_and_isolated(tmp_path):

    store = UserMemory(

        storage_dir=tmp_path / "personal_memory"

    )

    assert store.store(

        "user_a",

        "I prefer concise answers.",

    ) is True

    assert store.store(

        "user_b",

        "I prefer detailed answers.",

    ) is True

    restarted = UserMemory(

        storage_dir=tmp_path / "personal_memory"

    )

    assert restarted.retrieve_all("user_a") == [

        "I prefer concise answers."

    ]

    assert restarted.retrieve_all("user_b") == [

        "I prefer detailed answers."

    ]

def test_user_memory_rejects_duplicates(tmp_path):

    store = UserMemory(

        storage_dir=tmp_path / "personal_memory"

    )

    assert store.store(

        "user_a",

        "I like cars.",

    ) is True

    assert store.store(

        "user_a",

        "  i LIKE cars.  ",

    ) is False

    assert store.retrieve_all("user_a") == [

        "I like cars."

    ]

def test_user_memory_update_and_delete(tmp_path):

    store = UserMemory(

        storage_dir=tmp_path / "personal_memory"

    )

    store.store(

        "user_a",

        "I prefer long explanations.",

    )

    assert store.update(

        "user_a",

        "I prefer long explanations.",

        "I prefer concise explanations.",

    ) is True

    assert store.retrieve_all("user_a") == [

        "I prefer concise explanations."

    ]

    assert store.delete(

        "user_a",

        "I prefer concise explanations.",

    ) is True

    assert store.retrieve_all("user_a") == []

def test_vector_user_memory_semantic_search_isolated(tmp_path):

    memory = VectorUserMemory(

        persist_dir=str(

            tmp_path / "user_vectors"

        )

    )

    assert memory.store(

        "user_a",

        "I enjoy working on cars.",

    ) is True

    assert memory.store(

        "user_b",

        "I enjoy cooking.",

    ) is True

    results_a = memory.semantic_search(

        "user_a",

        "What hobbies do I have?",

    )

    results_b = memory.semantic_search(

        "user_b",

        "What hobbies do I have?",

    )

    assert "I enjoy working on cars." in results_a

    assert "I enjoy cooking." not in results_a

    assert "I enjoy cooking." in results_b

    assert "I enjoy working on cars." not in results_b

