
from __future__ import annotations

import json

import os

from typing import Any, Dict, Optional

from dotenv import load_dotenv

from google import genai

from google.genai import types

from core.ai.chat.aura_tool_registry import AURAToolRegistry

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

When the user asks about measurable business information,

retrieve it using the available business tools.

Tool results are authoritative.

Clearly distinguish facts from analysis and recommendations.

Never fabricate confidence percentages.

Never fabricate financial outcomes.

If information is unavailable, say so.

You have durable business memory tools.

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

        model: Optional[str] = None,

    ):

        self.business = business

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:

            raise RuntimeError(

                "GEMINI_API_KEY is not configured."

            )

        print("[AURA] Initializing Gemini client...")

        self.client = genai.Client(

            api_key=api_key,

            http_options=types.HttpOptions(

                timeout=30000,

            ),

        )

        self.model = (

            model

            or os.getenv(

                "GEMINI_MODEL",

                "gemini-3.6-flash",

            )

        )

        print(

            f"[AURA] Gemini model: {self.model}"

        )

        self.registry = AURAToolRegistry(

            business

        )

        self.previous_interaction_id = None

        print(

            "[AURA] Tool registry initialized:"

        )

        for name in self.registry.names():

            print(f"[AURA]   - {name}")

    # =========================================================

    # GEMINI TOOL DEFINITIONS

    # =========================================================

    def _build_tool_definitions(self):

        definitions = []

        descriptions = (

            self.registry.descriptions()

        )

        for name in self.registry.names():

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

                    self.SYSTEM_INSTRUCTION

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

        function_calls = [

            step

            for step in interaction.steps

            if step.type == "function_call"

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

                return final_text

            print(

                "[AURA] output_text was empty; "

                "checking interaction steps..."

            )

            for step in reversed(

                getattr(interaction, "steps", []) or []

            ):

                if getattr(

                    step,

                    "type",

                    None,

                ) != "model_output":

                    continue

                parts = []

                for content in (

                    getattr(step, "content", []) or []

                ):

                    value = getattr(

                        content,

                        "text",

                        None,

                    )

                    if value:

                        parts.append(value)

                if parts:

                    final_text = "".join(parts)

                    print(

                        "[AURA] Final response recovered "

                        "from model_output step."

                    )

                    return final_text

            print(

                "[AURA] WARNING: Gemini returned "

                "no model text."

            )

            return ""

        function_results = []

        for call in function_calls:

            result = self._execute_tool(

                call.name,

                call.arguments or {},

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

        final_interaction = (

            self.client.interactions.create(

                model=self.model,

                input=function_results,

                previous_interaction_id=(

                    interaction.id

                ),

                tools=tools,

            )

        )

        print(

            "[AURA] Final Gemini response received."

        )

        self.previous_interaction_id = (

            final_interaction.id

        )

        return final_interaction.output_text

    # =========================================================

    # RESET

    # =========================================================

    def reset(self):

        self.previous_interaction_id = None

        print(

            "[AURA] Conversation state reset."

        )

