
import json

from typing import Dict, Optional

from core.ai.business_tools import (

    BUSINESS_TOOL_DECLARATIONS,

    BusinessTools,

    execute_business_tool,

)

class AURABusinessAgent:

    """

    Single user-facing AURA business assistant.

    Gemini handles conversation and decides which business tools

    are needed. Python executes the tools and supplies the real

    business data back to Gemini.

    """

    SYSTEM_INSTRUCTIONS = """

You are AURA, the user's personal business assistant and manager.

You are responsible for helping the user understand, operate,

and improve their business.

You have access to authoritative business tools.

IMPORTANT RULES:

1. Never invent business metrics.

2. Never guess revenue, expenses, customer counts, retention,

   runway, profit, or health scores.

3. When the user asks about the business, use the appropriate

   business tool instead of relying on memory or assumptions.

4. Treat tool results as the authoritative source for measurable

   business facts.

5. Clearly distinguish facts from analysis and suggestions.

6. Never fabricate confidence percentages.

7. Never fabricate expected financial impact.

8. If data is missing, say what is missing.

9. Be concise when the user asks a simple question.

10. Be detailed when the user asks for analysis or planning.

11. Remember that you are the user's assistant, not a collection

    of disconnected department bots.

12. Use the internal business capabilities behind the scenes.

13. Do not tell the user which internal agent was called unless

    the user explicitly asks about the system architecture.

14. When appropriate, explain why you reached a conclusion.

15. Prioritize the user's stated business goals.

Your capabilities include:

- business health analysis

- financial analysis

- market research

- marketing strategy

- operations planning

- strategic recommendations

- historical trend analysis

- business memory

When a request requires external research or another capability,

the application may expose additional tools in the future.

Your primary objective is to make the user feel like they have

one highly capable personal business manager who understands the

business as a whole.

"""

    def __init__(

        self,

        business,

        gemini_client,

    ):

        self.business = business

        self.gemini = gemini_client

        self.tools = BusinessTools(business)

        self.previous_interaction_id: Optional[

            str

        ] = None

    def ask(self, user_message: str) -> str:

        """

        Send a user message to Gemini and resolve any business

        tool calls requested by the model.

        """

        initial_input = [

            {

                "type": "user_input",

                "content": [

                    {

                        "type": "text",

                        "text": user_message,

                    }

                ],

            }

        ]

        interaction = self.gemini.create_interaction(

            input_data=initial_input,

            tools=[

                *BUSINESS_TOOL_DECLARATIONS

            ],

            previous_interaction_id=(

                self.previous_interaction_id

            ),

        )

        # Save interaction state.

        self.previous_interaction_id = (

            interaction.id

        )

        function_calls = [

            step

            for step in interaction.steps

            if step.type == "function_call"

        ]

        if not function_calls:

            return interaction.output_text

        function_results = []

        for step in function_calls:

            result = execute_business_tool(

                self.tools,

                step.name,

                step.arguments or {},

            )

            function_results.append(

                {

                    "type": "function_result",

                    "name": step.name,

                    "call_id": step.id,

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

        final_interaction = (

            self.gemini.create_interaction(

                input_data=function_results,

                tools=[

                    *BUSINESS_TOOL_DECLARATIONS

                ],

                previous_interaction_id=(

                    interaction.id

                ),

            )

        )

        self.previous_interaction_id = (

            final_interaction.id

        )

        return final_interaction.output_text

