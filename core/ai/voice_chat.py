"""Gemini speech transcription and unobtrusive browser speech helpers."""

from __future__ import annotations

import os
import base64

from google import genai
from google.genai import types


class GeminiVoiceTranscriber:
    def __init__(self, client=None, model=None):
        api_key = os.getenv("GEMINI_API_KEY")
        if client is None and not api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured.")
        self.client = client or genai.Client(api_key=api_key)
        self.model = model or os.getenv("GEMINI_VOICE_MODEL", os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"))

    def transcribe(self, audio_bytes: bytes, mime_type="audio/wav") -> str:
        if not audio_bytes:
            raise ValueError("Audio is empty.")
        response = self.client.models.generate_content(
            model=self.model,
            contents=[
                "Transcribe this business voice message exactly. Return only the transcript.",
                types.Part.from_bytes(data=audio_bytes, mime_type=mime_type or "audio/wav"),
            ],
        )
        text = (getattr(response, "text", "") or "").strip()
        if not text:
            raise RuntimeError("No speech transcript was returned.")
        return text


def speech_autoplay_html(text: str) -> str:
    """Return hidden speech-synthesis markup with no visible playback control."""

    encoded = base64.b64encode(str(text).encode("utf-8")).decode("ascii")
    return f"""
    <script>
      function speakAura() {{
        window.speechSynthesis.cancel();
        const value = decodeURIComponent(escape(window.atob('{encoded}')));
        window.speechSynthesis.speak(new SpeechSynthesisUtterance(value));
      }}
      setTimeout(speakAura, 250);
    </script>
    """
