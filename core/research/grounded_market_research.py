"""Live market research backed by Gemini Google Search grounding."""

from __future__ import annotations

import os

from google import genai
from google.genai import types


class GroundedMarketResearch:
    def __init__(self, client=None, model=None):
        api_key = os.getenv("GEMINI_API_KEY")
        if client is None and not api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured.")
        self.client = client or genai.Client(api_key=api_key)
        self.model = model or os.getenv(
            "GEMINI_RESEARCH_MODEL",
            os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"),
        )

    def research(self, query: str, business_context: str = "") -> dict:
        query = " ".join(str(query or "").strip().split())
        if not query:
            raise ValueError("A market research question is required.")
        prompt = (
            "Research this business question using current Google Search evidence. "
            "Separate sourced findings from analysis, state material uncertainty, "
            "and do not invent market size, competitor, pricing, or demand facts.\n\n"
            f"BUSINESS CONTEXT:\n{business_context or 'Not provided'}\n\n"
            f"RESEARCH QUESTION:\n{query}"
        )
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
            ),
        )
        text = str(getattr(response, "text", "") or "").strip()
        if not text:
            raise RuntimeError("No market research response was returned.")

        sources = []
        candidates = list(getattr(response, "candidates", None) or [])
        if candidates:
            metadata = getattr(candidates[0], "grounding_metadata", None)
            for chunk in list(getattr(metadata, "grounding_chunks", None) or []):
                web = getattr(chunk, "web", None)
                uri = str(getattr(web, "uri", "") or "").strip()
                title = str(getattr(web, "title", "") or "").strip()
                if uri and not any(item["uri"] == uri for item in sources):
                    sources.append({"title": title or uri, "uri": uri})
        return {
            "query": query,
            "findings": text,
            "sources": sources,
            "grounded": bool(sources),
            "warning": None if sources else (
                "No grounding sources were returned. Treat this output as analysis, "
                "not verified current market research."
            ),
        }
