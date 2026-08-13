
import pytest

from core.ai.chat.user_memory_tools import UserMemoryTools

from core.memory.user_memory import UserMemory

from core.memory.user_vector_memory import VectorUserMemory

from core.user.user_profile import AURAUserProfile

def build_tools(tmp_path, enabled=True, user_id="user_a"):

    profile = AURAUserProfile(

        user_id=user_id,

        name="David",

        purpose="start_business",

        personal_intelligence_enabled=enabled,

    )

    return UserMemoryTools(

        user_profile=profile,

        user_memory=UserMemory(

            storage_dir=tmp_path / "personal_memory"

        ),

        vector_user_memory=VectorUserMemory(

            persist_dir=str(

                tmp_path / "user_vectors"

            )

        ),

    )

def test_personal_memory_blocked_when_intelligence_disabled(tmp_path):

    tools = build_tools(

        tmp_path,

        enabled=False,

    )

    with pytest.raises(PermissionError):

        tools.store_user_memory(

            "I like cars."

        )

    with pytest.raises(PermissionError):

        tools.search_user_memory(

            "What do I like?"

        )

    with pytest.raises(PermissionError):

        tools.get_recent_user_memories()

    with pytest.raises(PermissionError):

        tools.update_user_memory(

            "I like cars.",

            "I love cars.",

        )

    with pytest.raises(PermissionError):

        tools.delete_user_memory(

            "I like cars."

        )

def test_personal_memory_blocked_without_profile(tmp_path):

    tools = UserMemoryTools(

        user_profile=None,

        user_memory=UserMemory(

            storage_dir=tmp_path / "personal_memory"

        ),

        vector_user_memory=VectorUserMemory(

            persist_dir=str(

                tmp_path / "user_vectors"

            )

        ),

    )

    with pytest.raises(PermissionError):

        tools.store_user_memory(

            "Sensitive personal context."

        )

def test_personal_memory_store_and_search(tmp_path):

    tools = build_tools(tmp_path)

    result = tools.store_user_memory(

        "I prefer concise explanations."

    )

    assert result["success"] is True

    search = tools.search_user_memory(

        "How should AURA explain things to me?"

    )

    assert (

        "I prefer concise explanations."

        in search["results"]

    )

def test_personal_memory_update(tmp_path):

    tools = build_tools(tmp_path)

    tools.store_user_memory(

        "I prefer detailed explanations."

    )

    result = tools.update_user_memory(

        "I prefer detailed explanations.",

        "I prefer concise explanations.",

    )

    assert result["success"] is True

    recent = tools.get_recent_user_memories()

    assert recent["results"] == [

        "I prefer concise explanations."

    ]

def test_personal_memory_delete(tmp_path):

    tools = build_tools(tmp_path)

    tools.store_user_memory(

        "I like cars."

    )

    result = tools.delete_user_memory(

        "I like cars."

    )

    assert result["success"] is True

    assert (

        tools.get_recent_user_memories()["results"]

        == []

    )

def test_users_cannot_access_each_others_memory(tmp_path):

    user_a = build_tools(

        tmp_path,

        user_id="user_a",

    )

    user_b = build_tools(

        tmp_path,

        user_id="user_b",

    )

    user_a.store_user_memory(

        "I own a red car."

    )

    assert (

        "I own a red car."

        in user_a.search_user_memory(

            "What car do I own?"

        )["results"]

    )

    assert (

        "I own a red car."

        not in user_b.search_user_memory(

            "What car do I own?"

        )["results"]

    )

