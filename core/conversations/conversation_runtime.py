
from __future__ import annotations

from typing import List, Optional

from core.conversations.conversation_store import (

    Conversation,

    ConversationStore,

)

def ensure_conversation(

    store: ConversationStore,

    user_id: str,

    business_id: str,

    conversation_id: Optional[str] = None,

    title: str = "New conversation",

) -> Conversation:

    """

    Return the requested conversation if it exists and belongs

    to the user/business. Otherwise create a new one.

    """

    if conversation_id:

        existing = store.get(

            user_id,

            conversation_id,

        )

        if (

            existing is not None

            and existing.business_id == business_id

        ):

            return existing

    return store.create(

        user_id=user_id,

        business_id=business_id,

        title=title,

    )

def conversation_messages_as_chat(

    conversation: Conversation,

) -> List[dict]:

    """

    Normalize stored conversation messages into the chat format

    expected by Streamlit session state.

    """

    return [

        {

            "role": message["role"],

            "content": message["content"],

        }

        for message in conversation.messages

        if (

            isinstance(message, dict)

            and "role" in message

            and "content" in message

            and message.get("role") in {"user", "assistant"}

            and not message.get("hidden", False)

        )

    ]

def append_turn(

    store: ConversationStore,

    user_id: str,

    conversation_id: str,

    user_message: str,

    assistant_message: str,

) -> None:

    store.append_message(

        user_id,

        conversation_id,

        "user",

        user_message,

    )

    store.append_message(

        user_id,

        conversation_id,

        "assistant",

        assistant_message,

    )

def append_internal_turn(

    store: ConversationStore,

    user_id: str,

    conversation_id: str,

    internal_prompt: str,

    assistant_message: str,

) -> None:

    """Persist an interface-triggered instruction without exposing it in chat."""

    store.append_message(

        user_id,

        conversation_id,

        "system",

        internal_prompt,

        hidden=True,

    )

    store.append_message(

        user_id,

        conversation_id,

        "assistant",

        assistant_message,

    )

def save_interaction_id(

    store: ConversationStore,

    user_id: str,

    conversation_id: str,

    interaction_id: Optional[str],

) -> None:

    store.set_last_interaction_id(

        user_id,

        conversation_id,

        interaction_id,

    )
