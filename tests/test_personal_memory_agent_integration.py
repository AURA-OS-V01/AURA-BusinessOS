
import pytest

from core.ai.chat.aura_chat_agent import AURAChatAgent

from core.ai.chat.aura_tool_registry import AURAToolRegistry

from core.ai.chat.user_memory_tools import UserMemoryTools

from core.business.business_entity import BusinessEntity

from core.memory.user_memory import UserMemory

from core.memory.user_vector_memory import VectorUserMemory

from core.user.user_profile import AURAUserProfile

def build_agent(profile):

    agent = AURAChatAgent.__new__(AURAChatAgent)

    agent.user_profile = profile

    agent.registry = AURAToolRegistry(

        BusinessEntity(

            id="integration_business",

            name="Integration Business",

            industry="Technology",

            location="Zimbabwe",

            stage="idea",

            memory_id="integration_memory",

        )

    )

    return agent

def tool_names(definitions):

    return {

        definition["name"]

        for definition in definitions

    }

def test_personal_memory_tools_exposed_when_enabled():

    profile = AURAUserProfile(

        user_id="integration_user",

        name="David",

        purpose="start_business",

        personal_intelligence_enabled=True,

    )

    agent = build_agent(profile)

    definitions = agent._build_tool_definitions()

    names = tool_names(definitions)

    assert "store_user_memory" in names

    assert "search_user_memory" in names

    assert "get_recent_user_memories" in names

    assert "update_user_memory" in names

    assert "delete_user_memory" in names

def test_personal_memory_tools_hidden_when_disabled():

    profile = AURAUserProfile(

        user_id="integration_user_disabled",

        name="David",

        purpose="start_business",

        personal_intelligence_enabled=False,

    )

    agent = build_agent(profile)

    definitions = agent._build_tool_definitions()

    names = tool_names(definitions)

    assert "store_user_memory" not in names

    assert "search_user_memory" not in names

    assert "get_recent_user_memories" not in names

    assert "update_user_memory" not in names

    assert "delete_user_memory" not in names

def test_business_memory_update_tool_is_exposed():

    profile = AURAUserProfile(

        user_id="integration_user",

        name="David",

        purpose="start_business",

        personal_intelligence_enabled=True,

    )

    agent = build_agent(profile)

    definitions = agent._build_tool_definitions()

    names = tool_names(definitions)

    assert "update_business_memory" in names

def test_runtime_blocks_personal_memory_when_disabled(tmp_path):

    profile = AURAUserProfile(

        user_id="integration_user_disabled",

        name="David",

        purpose="start_business",

        personal_intelligence_enabled=False,

    )

    tools = UserMemoryTools(

        user_profile=profile,

        user_memory=UserMemory(

            storage_dir=tmp_path / "user_memory"

        ),

        vector_user_memory=VectorUserMemory(

            persist_dir=str(

                tmp_path / "user_vectors"

            )

        ),

    )

    with pytest.raises(PermissionError):

        tools.store_user_memory(

            "I prefer concise answers."

        )

