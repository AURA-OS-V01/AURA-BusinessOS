
from __future__ import annotations

import json

import os

from typing import Any, Dict, Optional

from dotenv import load_dotenv

from google import genai

from google.genai import types

from core.ai.chat.aura_tool_registry import AURAToolRegistry
from core.ai.chat.user_memory_tools import UserMemoryTools

load_dotenv()

class AURAChatAgent:

    SYSTEM_INSTRUCTION = """

You are AURA, the user's personal business assistant and manager.

You are ONE assistant.

Your job is to understand the business as a whole and help the

user operate, analyze, and improve it.

Never invent business facts.

Never guess:

- revenue

- expenses

- profit

- margin

- customers

- retention

- runway

- growth rates

- health scores

MEMORY FORGETTING RULES:

- Only delete business memory when the user explicitly asks to forget, delete, or remove remembered information.

- Never delete memory merely because it seems outdated, irrelevant, incorrect, or contradictory.

- For a natural-language forgetting request, first use search_business_memory to identify the exact stored memory.

- Then call delete_business_memory using the exact stored memory text returned by the search.

- Never invent or guess the memory text to delete.

- If the user's request could refer to multiple memories and the intended memory is unclear, ask the user to clarify instead of deleting anything.

When the user asks about measurable business information,

retrieve it using the available business tools.

Tool results are authoritative.

Clearly distinguish facts from analysis and recommendations.

Never fabricate confidence percentages.

Never fabricate financial outcomes.

If information is unavailable, say so.

You have durable business memory tools.

For a natural-language memory correction request, first use search_business_memory to identify the exact currently stored memory.
Then call update_business_memory using the exact stored memory text as old_insight and the corrected fact as new_insight.
For corrections to an existing memory, ALWAYS use update_business_memory.
Do NOT implement a correction by calling delete_business_memory followed by store_business_memory.
Do NOT store the corrected fact as a separate memory while leaving the old fact in place.
Use store_business_memory when the user explicitly asks you to

remember, save, keep, note, or retain an important business fact,

decision, lesson, customer pattern, operational issue, preference,

or other durable business context.

Do not store casual conversation, greetings, temporary thoughts,

small talk, or information with no likely future business value.

When the user asks what you remember, refers to something discussed

previously, or asks a question that may depend on stored business

context, use search_business_memory or

get_recent_business_memories before answering.

Prefer semantic memory search when the user describes the remembered

information indirectly or using different wording.

Stored memory is context, not automatically verified live business

data. Do not treat a remembered statement as a current measurable

fact if it may have changed.

If stored memory conflicts with authoritative business tool results,

the current authoritative business tool result wins.

Never claim to remember something unless it was returned by a memory

tool or is present in the current conversation.

Do not expose internal department architecture unless asked.

Think like a capable chief of staff:

metrics → risks → causes → priorities → actions

Do not present an inference as a confirmed fact.

Be concise for simple questions and detailed for analysis.

"""

    def __init__(

        self,

        business,

        user_profile=None,

        model: Optional[str] = None,

            previous_interaction_id=None,
    ):

        self.business = business
        self.user_profile = user_profile

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:

            raise RuntimeError(

                "GEMINI_API_KEY is not configured."

            )

        print("[AURA] Initializing Gemini client...")

        self.client = genai.Client(

            api_key=api_key,

            http_options=types.HttpOptions(

                timeout=120000,

            ),

        )

        self.model = (

            model

            or os.getenv(

                "GEMINI_MODEL",

                "gemini-3.1-flash-lite",

            )

        )

        print(

            f"[AURA] Gemini model: {self.model}"

        )

        self.registry = AURAToolRegistry(

            business

        )

        self.user_memory_tools = UserMemoryTools(

            user_profile=self.user_profile

        )

        self.previous_interaction_id = (

            previous_interaction_id

        )

        print(

            "[AURA] Tool registry initialized:"

        )

        for name in self.registry.names():

            print(f"[AURA]   - {name}")

    # =========================================================

    # GEMINI TOOL DEFINITIONS

    # =========================================================

    def _build_user_context(self) -> str:

        """Build persistent user and onboarding context."""

        profile = self.user_profile

        if profile is None:

            return ""

        context = (

            getattr(

                profile,

                "onboarding_context",

                {},

            )

            or {}

        )

        purpose = getattr(

            profile,

            "purpose",

            None,

        )

        if purpose == "start_business":

            purpose_label = "Start a Business"

        elif purpose == "run_business":

            purpose_label = "Run a Business"

        else:

            purpose_label = "Unknown"

        personal_intelligence = (

            "enabled"

            if getattr(

                profile,

                "personal_intelligence_enabled",

                False,

            )

            else "disabled"

        )

        lines = [

            "",

            "CURRENT USER CONTEXT:",

            f"Name: {getattr(profile, 'name', '')}",

            f"AURA purpose: {purpose_label}",

            f"Personal Intelligence: {personal_intelligence}",

        ]

        if context.get("business_idea"):

            lines.append(

                f"Business idea: {context['business_idea']}"

            )

        if context.get("location"):

            lines.append(

                f"Location: {context['location']}"

            )

        if context.get("stage"):

            lines.append(

                f"Stage: {context['stage']}"

            )

        if context.get("resources"):

            lines.append(

                f"Available resources: {context['resources']}"

            )

        if context.get("current_problem"):

            lines.append(

                "Current priority/problem: "

                f"{context['current_problem']}"

            )

        lines.extend([

            "",

            (

                "Use this context naturally when helping the user. "

                "Do not repeatedly recite their profile."

            ),

            (

                "Do not ask the user to repeat information that is "

                "already available here unless clarification is needed."

            ),

        ])

        if getattr(

            profile,

            "personal_intelligence_enabled",

            False,

        ):

            lines.extend([

                (

                    "Personal Intelligence is enabled. "

                    "Adapt naturally to how the user communicates "

                    "and prefers to work."

                ),

                (

                    "Be professional, capable, warm, and familiar. "

                    "Aim to feel like a trusted professional close "

                    "friend and business manager while maintaining "

                    "good judgment."

                ),

            ])

        else:

            lines.append(

                "Personal Intelligence is disabled. Keep your "

                "communication neutral and professional."

            )

        return "\n".join(lines)

    def _personal_memory_instruction(self) -> str:

        profile = self.user_profile

        enabled = bool(

            profile

            and getattr(

                profile,

                "personal_intelligence_enabled",

                False,

            )

        )

        if not enabled:

            return """

PERSONAL MEMORY:

Personal Intelligence is disabled.

Do not attempt to store, search, update, or delete personal memory.

Do not claim to remember personal information from previous

conversations unless it is present in the current user context.

"""

        return """

PERSONAL MEMORY RULES:

You have durable PERSONAL memory tools in addition to BUSINESS memory.

Keep these memory types strictly separate.

PERSONAL memory includes durable information about the user, such as:

- communication preferences

- working style

- personal goals

- interests

- recurring preferences

- durable personal context that improves future assistance

BUSINESS memory includes information about the business, such as:

- customer patterns

- operational problems

- business decisions

- business lessons

- company-specific facts

Never store business information as personal memory.

Never store personal information as business memory.

Use store_user_memory only when the user explicitly asks you to

remember/save/note something personal, or when their wording clearly

expresses a durable personal preference they want retained.

Do not store casual conversation, temporary moods, passwords,

authentication secrets, API keys, financial credentials, or other

highly sensitive secrets.

When the user asks what you remember ABOUT THEM, use

search_user_memory or get_recent_user_memories.

When they ask what you remember ABOUT THEIR BUSINESS, use the

business-memory tools.

PERSONAL MEMORY CORRECTIONS:

For a correction to personal memory, first search_user_memory to find

the exact stored memory.

Then use update_user_memory with that exact memory as old_memory.

Do not delete and recreate a memory to perform a correction.

PERSONAL MEMORY FORGETTING:

Only delete personal memory when the user explicitly asks to forget,

remove, erase, or delete it.

First search_user_memory to identify the exact stored memory.

Then call delete_user_memory using that exact stored memory.

If multiple memories could match and the intended memory is unclear,

ask the user which one they mean.

Never claim personal memory exists unless it was returned by a

personal-memory tool or is present in the current conversation/context.

"""

    def _effective_system_instruction(self) -> str:

        return (

            self.SYSTEM_INSTRUCTION

            + self._build_user_context()

            + self._personal_memory_instruction()

        )

    def _build_tool_definitions(self, allowed_names=None):

        definitions = []

        descriptions = dict(

            self.registry.descriptions()

        )

        names = list(

            self.registry.names()

        )

        personal_intelligence_enabled = bool(

            self.user_profile

            and getattr(

                self.user_profile,

                "personal_intelligence_enabled",

                False,

            )

        )

        if personal_intelligence_enabled:

            personal_names = [

                "store_user_memory",

                "search_user_memory",

                "get_recent_user_memories",

                "update_user_memory",

                "delete_user_memory",

            ]

            names.extend(personal_names)

            descriptions.update({

                "store_user_memory": (

                    "Store durable personal context or a personal "

                    "preference the user wants AURA to remember."

                ),

                "search_user_memory": (

                    "Semantically search durable personal memory "

                    "about the current user."

                ),

                "get_recent_user_memories": (

                    "Retrieve recently stored personal memories "

                    "about the current user."

                ),

                "update_user_memory": (

                    "Replace an existing personal memory with a "

                    "corrected personal memory."

                ),

                "delete_user_memory": (

                    "Delete an exact personal memory only when the "

                    "user explicitly asks AURA to forget it."

                ),

            })

        if allowed_names is not None:

            allowed_names = set(allowed_names)

            names = [

                name

                for name in names

                if name in allowed_names

            ]

        for name in names:

            parameters = {

                "type": "object",

                "properties": {},

            }

            if name == "store_business_memory":

                parameters = {

                    "type": "object",

                    "properties": {

                        "insight": {

                            "type": "string",

                            "description": (

                                "The durable business fact, lesson, "

                                "pattern, decision, or insight to remember."

                            ),

                        },

                    },

                    "required": ["insight"],

                }

            elif name == "delete_business_memory":

                parameters = {

                    "type": "object",

                    "properties": {

                        "insight": {

                            "type": "string",

                            "description": (

                                "The exact business memory or insight "

                                "that should be forgotten."

                            ),

                        },

                    },

                    "required": ["insight"],

                }

            elif name == "update_business_memory":

                parameters = {

                    "type": "object",

                    "properties": {

                        "old_insight": {

                            "type": "string",

                            "description": (

                                "The exact currently stored business memory "

                                "to replace."

                            ),

                        },

                        "new_insight": {

                            "type": "string",

                            "description": (

                                "The corrected business memory that replaces "

                                "the old memory."

                            ),

                        },

                    },

                    "required": ["old_insight", "new_insight"],

                }

            elif name == "search_business_memory":

                parameters = {

                    "type": "object",

                    "properties": {

                        "query": {

                            "type": "string",

                            "description": (

                                "Natural-language description of the "

                                "business memory to search for."

                            ),

                        },

                        "limit": {

                            "type": "integer",

                            "description": (

                                "Maximum number of relevant memories "

                                "to retrieve."

                            ),

                        },

                    },

                    "required": ["query"],

                }

            elif name == "get_recent_business_memories":

                parameters = {

                    "type": "object",

                    "properties": {

                        "limit": {

                            "type": "integer",

                            "description": (

                                "Maximum number of recent memories "

                                "to retrieve."

                            ),

                        },

                    },

                }

            elif name == "store_user_memory":

                parameters = {

                    "type": "object",

                    "properties": {

                        "memory": {

                            "type": "string",

                            "description": (

                                "The durable personal information "

                                "to remember."

                            ),

                        },

                    },

                    "required": ["memory"],

                }

            elif name == "search_user_memory":

                parameters = {

                    "type": "object",

                    "properties": {

                        "query": {

                            "type": "string",

                            "description": (

                                "Natural-language description of "

                                "personal information to recall."

                            ),

                        },

                        "limit": {

                            "type": "integer",

                            "description": (

                                "Maximum number of personal memories "

                                "to retrieve."

                            ),

                        },

                    },

                    "required": ["query"],

                }

            elif name == "get_recent_user_memories":

                parameters = {

                    "type": "object",

                    "properties": {

                        "limit": {

                            "type": "integer",

                            "description": (

                                "Maximum number of recent personal "

                                "memories to retrieve."

                            ),

                        },

                    },

                }

            elif name == "update_user_memory":

                parameters = {

                    "type": "object",

                    "properties": {

                        "old_memory": {

                            "type": "string",

                            "description": (

                                "The exact currently stored personal "

                                "memory to replace."

                            ),

                        },

                        "new_memory": {

                            "type": "string",

                            "description": (

                                "The corrected personal memory."

                            ),

                        },

                    },

                    "required": [

                        "old_memory",

                        "new_memory",

                    ],

                }

            elif name == "delete_user_memory":

                parameters = {

                    "type": "object",

                    "properties": {

                        "memory": {

                            "type": "string",

                            "description": (

                                "The exact stored personal memory "

                                "that should be forgotten."

                            ),

                        },

                    },

                    "required": ["memory"],

                }

            definitions.append(

                {

                    "type": "function",

                    "name": name,

                    "description": descriptions.get(

                        name,

                        f"AURA business tool: {name}",

                    ),

                    "parameters": parameters,

                }

            )

        return definitions

    # =========================================================

    # TOOL EXECUTION

    # =========================================================

    def _execute_tool(

        self,

        name: str,

        arguments: Dict[str, Any],

    ) -> Dict[str, Any]:

        print(

            f"[AURA TOOL] Executing: {name}"

        )

        personal_functions = {

            "store_user_memory":

                self.user_memory_tools.store_user_memory,

            "search_user_memory":

                self.user_memory_tools.search_user_memory,

            "get_recent_user_memories":

                self.user_memory_tools.get_recent_user_memories,

            "update_user_memory":

                self.user_memory_tools.update_user_memory,

            "delete_user_memory":

                self.user_memory_tools.delete_user_memory,

        }

        function = personal_functions.get(name)

        if function is None:

            function = (

                self.registry

                .for_gemini()

                .get(name)

            )

        if function is None:

            return {

                "status": "error",

                "error": (

                    f"Unknown AURA tool: {name}"

                ),

            }

        try:

            result = function(

                **(arguments or {})

            )

            print(

                f"[AURA TOOL] Completed: {name}"

            )

            return {

                "status": "success",

                "data": result,

            }

        except Exception as exc:

            print(

                f"[AURA TOOL] FAILED: {name}: {exc}"

            )

            return {

                "status": "error",

                "error": str(exc),

            }

    # =========================================================

    # CHAT

    # =========================================================

    def _is_memory_correction_request(

        self,

        message: str,

    ) -> bool:

        """Detect explicit corrections to previously stored memory."""

        text = message.strip().casefold()

        correction_markers = (

            "actually",

            "correction:",

            "correct that",

            "that's wrong",

            "that is wrong",

            "is no longer",

            "are no longer",

            "not the problem anymore",

            "not true anymore",

            "instead",

            "replace that",

            "update that",

            "changed from",

        )

        return any(

            marker in text

            for marker in correction_markers

        )

    def ask(

        self,

        message: str,

    ) -> str:

        print(

            "[AURA] Sending interaction to Gemini..."

        )

        print(

            f"[AURA] User message: {message}"

        )

        tools = self._build_tool_definitions()

        print(

            f"[AURA] Sending {len(tools)} tools..."

        )

        interaction = (

            self.client.interactions.create(

                model=self.model,

                input=message,

                system_instruction=(

                    self._effective_system_instruction()

                ),

                tools=tools,

                previous_interaction_id=(

                    self.previous_interaction_id

                ),

            )

        )

        print(

            "[AURA] Gemini interaction returned."

        )

        print(

            f"[AURA] Interaction ID: "

            f"{interaction.id}"

        )

        self.previous_interaction_id = (

            interaction.id

        )

        max_tool_rounds = 8

        tool_round = 0

        while True:

            function_calls = [

                step

                for step in (

                    getattr(interaction, "steps", [])

                    or []

                )

                if getattr(

                    step,

                    "type",

                    None,

                ) == "function_call"

            ]

            if not function_calls:

                print(

                    "[AURA] Gemini answered directly."

                )

                final_text = getattr(

                    interaction,

                    "output_text",

                    None,

                )

                if final_text:

                    self.previous_interaction_id = (

                        interaction.id

                    )

                    return final_text

                print(

                    "[AURA] output_text was empty; "

                    "checking interaction steps..."

                )

                for step in reversed(

                    getattr(

                        interaction,

                        "steps",

                        [],

                    )

                    or []

                ):

                    if getattr(

                        step,

                        "type",

                        None,

                    ) != "model_output":

                        continue

                    parts = []

                    for content in (

                        getattr(

                            step,

                            "content",

                            [],

                        )

                        or []

                    ):

                        value = getattr(

                            content,

                            "text",

                            None,

                        )

                        if value:

                            parts.append(value)

                    if parts:

                        self.previous_interaction_id = (

                            interaction.id

                        )

                        return "".join(parts)

                print(

                    "[AURA] WARNING: Gemini returned "

                    "no model text."

                )

                self.previous_interaction_id = (

                    interaction.id

                )

                return ""

            tool_round += 1

            if tool_round > max_tool_rounds:

                print(

                    "[AURA] WARNING: Maximum tool "

                    "rounds exceeded."

                )

                self.previous_interaction_id = (

                    interaction.id

                )

                return (

                    "I couldn't complete the request "

                    "because the tool workflow exceeded "

                    "its safety limit."

                )

            print(

                f"[AURA] Gemini requested "

                f"{len(function_calls)} tool(s) "

                f"in round {tool_round}."

            )

            function_results = []

            for call in function_calls:

                print(

                    f"[AURA TOOL] Executing: "

                    f"{call.name}"

                )

                result = self._execute_tool(

                    call.name,

                    call.arguments or {},

                )

                print(

                    f"[AURA TOOL] Completed: "

                    f"{call.name}"

                )

                function_results.append(

                    {

                        "type": "function_result",

                        "name": call.name,

                        "call_id": call.id,

                        "result": [

                            {

                                "type": "text",

                                "text": json.dumps(

                                    result,

                                    default=str,

                                ),

                            }

                        ],

                    }

                )

            print(

                "[AURA] Sending tool results "

                "back to Gemini..."

            )

            interaction = (

                self.client.interactions.create(

                    model=self.model,

                    input=function_results,

                    system_instruction=(

                        self._effective_system_instruction()

                    ),

                    tools=tools,

                    previous_interaction_id=(

                        interaction.id

                    ),

                )

            )

            print(

                "[AURA] Gemini interaction returned."

            )

            print(

                f"[AURA] Interaction ID: "

                f"{interaction.id}"

            )

            self.previous_interaction_id = (

                interaction.id

            )


    # =========================================================

    # RESET

    # =========================================================

    def reset(self):

        self.previous_interaction_id = None

        print(

            "[AURA] Conversation state reset."

        )

