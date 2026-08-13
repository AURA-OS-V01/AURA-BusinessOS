
import os

from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

from google import genai

load_dotenv()

class GeminiClient:

    """

    Thin wrapper around Google's Gemini GenAI SDK.

    The client is intentionally small. Business logic belongs in

    AURA tools, not inside this class.

    """

    def __init__(

        self,

        model: Optional[str] = None,

    ):

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:

            raise RuntimeError(

                "GEMINI_API_KEY is not configured."

            )

        self.client = genai.Client(

            api_key=api_key

        )

        self.model = (

            model

            or os.getenv(

                "GEMINI_MODEL",

                "gemini-3.1-flash-lite",

            )

        )

    def create_interaction(

        self,

        input_data: Any,

        tools: Optional[List[Dict]] = None,

        previous_interaction_id: Optional[str] = None,

    ):

        kwargs = {

            "model": self.model,

            "input": input_data,

        }

        if tools:

            kwargs["tools"] = tools

        if previous_interaction_id:

            kwargs["previous_interaction_id"] = (

                previous_interaction_id

            )

        return self.client.interactions.create(

            **kwargs

        )

