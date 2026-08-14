
from core.conversations.conversation_store import ConversationStore

def test_user_can_have_multiple_conversations(tmp_path):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    first = store.create(

        "user_a",

        "business_a",

        title="First chat",

    )

    second = store.create(

        "user_a",

        "business_a",

        title="Second chat",

    )

    conversations = store.list_for_user(

        "user_a",

        business_id="business_a",

    )

    ids = {conversation.id for conversation in conversations}

    assert first.id in ids

    assert second.id in ids

    assert len(conversations) == 2

def test_conversation_can_be_renamed(tmp_path):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    conversation = store.create(

        "user_a",

        "business_a",

        title="New conversation",

    )

    renamed = store.rename(

        "user_a",

        conversation.id,

        "Marketing plan",

    )

    assert renamed.title == "Marketing plan"

    loaded = store.get(

        "user_a",

        conversation.id,

    )

    assert loaded.title == "Marketing plan"

def test_rename_cannot_cross_user_boundary(tmp_path):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    conversation = store.create(

        "user_a",

        "business_a",

    )

    try:

        store.rename(

            "user_b",

            conversation.id,

            "Should fail",

        )

    except KeyError:

        pass

    else:

        raise AssertionError(

            "Another user was able to rename the conversation."

        )

def test_delete_does_not_remove_other_chats(tmp_path):

    store = ConversationStore(

        tmp_path / "conversations"

    )

    first = store.create(

        "user_a",

        "business_a",

        title="First",

    )

    second = store.create(

        "user_a",

        "business_a",

        title="Second",

    )

    assert store.delete(

        "user_a",

        first.id,

    ) is True

    remaining = store.list_for_user(

        "user_a",

        business_id="business_a",

    )

    assert len(remaining) == 1

    assert remaining[0].id == second.id

