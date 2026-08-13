
from core.conversations.conversation_store import (

    ConversationStore,

)

def test_conversation_survives_restart(tmp_path):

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

        "Hello AURA",

    )

    store.append_message(

        "user_a",

        conversation.id,

        "assistant",

        "Hello David",

    )

    restarted = ConversationStore(

        tmp_path / "conversations"

    )

    loaded = restarted.get(

        "user_a",

        conversation.id,

    )

    assert loaded is not None

    assert len(loaded.messages) == 2

    assert (

        loaded.messages[0]["content"]

        == "Hello AURA"

    )

    assert (

        loaded.messages[1]["content"]

        == "Hello David"

    )

def test_conversations_are_isolated_by_user(tmp_path):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    conversation = store.create(

        "user_a",

        "business_a",

    )

    assert (

        store.get(

            "user_b",

            conversation.id,

        )

        is None

    )

def test_conversations_are_isolated_by_business(tmp_path):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    store.create(

        "user_a",

        "business_a",

    )

    store.create(

        "user_a",

        "business_b",

    )

    business_a = store.list_for_user(

        "user_a",

        business_id="business_a",

    )

    business_b = store.list_for_user(

        "user_a",

        business_id="business_b",

    )

    assert len(business_a) == 1

    assert len(business_b) == 1

    assert (

        business_a[0].business_id

        == "business_a"

    )

    assert (

        business_b[0].business_id

        == "business_b"

    )

def test_interaction_id_survives_restart(tmp_path):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    conversation = store.create(

        "user_a",

        "business_a",

    )

    store.set_last_interaction_id(

        "user_a",

        conversation.id,

        "gemini_interaction_123",

    )

    restarted = ConversationStore(

        tmp_path / "conversations"

    )

    loaded = restarted.get(

        "user_a",

        conversation.id,

    )

    assert (

        loaded.last_interaction_id

        == "gemini_interaction_123"

    )

def test_delete_only_removes_requested_conversation(

    tmp_path,

):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    first = store.create(

        "user_a",

        "business_a",

    )

    second = store.create(

        "user_a",

        "business_a",

    )

    assert store.delete(

        "user_a",

        first.id,

    ) is True

    assert (

        store.get(

            "user_a",

            first.id,

        )

        is None

    )

    assert (

        store.get(

            "user_a",

            second.id,

        )

        is not None

    )

