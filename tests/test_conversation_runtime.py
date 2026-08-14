
from core.conversations.conversation_runtime import (

    append_internal_turn,

    append_turn,

    conversation_messages_as_chat,

    ensure_conversation,

    save_interaction_id,

)

from core.conversations.conversation_store import (

    ConversationStore,

)

def test_ensure_conversation_returns_existing_one(

    tmp_path,

):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    created = store.create(

        user_id="user_a",

        business_id="business_a",

        title="Existing",

    )

    result = ensure_conversation(

        store=store,

        user_id="user_a",

        business_id="business_a",

        conversation_id=created.id,

    )

    assert result.id == created.id

def test_ensure_conversation_creates_new_when_missing(

    tmp_path,

):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    result = ensure_conversation(

        store=store,

        user_id="user_a",

        business_id="business_a",

        conversation_id="does_not_exist",

    )

    assert result.user_id == "user_a"

    assert result.business_id == "business_a"

def test_conversation_messages_as_chat(tmp_path):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    conversation = store.create(

        user_id="user_a",

        business_id="business_a",

    )

    store.append_message(

        "user_a",

        conversation.id,

        "user",

        "Hello",

    )

    store.append_message(

        "user_a",

        conversation.id,

        "assistant",

        "Hi there",

    )

    loaded = store.get(

        "user_a",

        conversation.id,

    )

    messages = conversation_messages_as_chat(

        loaded

    )

    assert messages == [

        {"role": "user", "content": "Hello"},

        {"role": "assistant", "content": "Hi there"},

    ]

def test_append_turn_persists_both_messages(tmp_path):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    conversation = store.create(

        user_id="user_a",

        business_id="business_a",

    )

    append_turn(

        store=store,

        user_id="user_a",

        conversation_id=conversation.id,

        user_message="What is AURA?",

        assistant_message="AURA is your AI operating system.",

    )

    loaded = store.get(

        "user_a",

        conversation.id,

    )

    assert len(loaded.messages) == 2

    assert loaded.messages[0]["role"] == "user"

    assert loaded.messages[1]["role"] == "assistant"

def test_internal_tool_prompt_is_persisted_but_hidden_from_chat(tmp_path):

    store = ConversationStore(tmp_path / "conversations")

    conversation = store.create(

        user_id="user_a",

        business_id="business_a",

    )

    append_internal_turn(

        store=store,

        user_id="user_a",

        conversation_id=conversation.id,

        internal_prompt="[AURA GUIDED ACTION: OFFER] Build the offer.",

        assistant_message="Let’s start with your target customer.",

    )

    loaded = store.get("user_a", conversation.id)

    assert loaded.messages[0]["hidden"] is True

    assert conversation_messages_as_chat(loaded) == [

        {

            "role": "assistant",

            "content": "Let’s start with your target customer.",

        }

    ]

def test_save_interaction_id_persists(tmp_path):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    conversation = store.create(

        user_id="user_a",

        business_id="business_a",

    )

    save_interaction_id(

        store=store,

        user_id="user_a",

        conversation_id=conversation.id,

        interaction_id="interaction_456",

    )

    loaded = store.get(

        "user_a",

        conversation.id,

    )

    assert loaded.last_interaction_id == "interaction_456"
