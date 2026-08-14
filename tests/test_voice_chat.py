from types import SimpleNamespace

from core.ai.voice_chat import GeminiVoiceTranscriber, speech_autoplay_html


class Models:
    def generate_content(self, **kwargs):
        assert kwargs["contents"][1].inline_data.data == b"audio"
        return SimpleNamespace(text="  create a proposal  ")


def test_voice_transcription_with_injected_client():
    client = SimpleNamespace(models=Models())
    assert GeminiVoiceTranscriber(client=client).transcribe(b"audio") == "create a proposal"


def test_speech_autoplay_has_no_visible_playback_control():
    html = speech_autoplay_html("It's ready")
    assert "<button" not in html
    assert "Play AURA response" not in html
    assert "speechSynthesis" in html
    assert "It's ready" not in html
