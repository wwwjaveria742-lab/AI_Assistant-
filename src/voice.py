"""
voice.py
========
This file handles SPEECH-TO-TEXT: converting recorded voice audio into
text, so the user can speak to the assistant instead of typing.

WHY THIS FILE EXISTS:
Just like llm.py isolates "how we talk to the LLM" and tools.py isolates
"what tools exist", this file isolates "how we convert voice to text".
The rest of the app doesn't need to know HOW transcription works - it
just calls transcribe_audio() and gets text back, which then flows into
our EXISTING ask_agent() function from agent.py. No changes needed
anywhere else in the pipeline!

HOW IT WORKS:
We use Groq's Whisper API (whisper-large-v3) for transcription. Since
we already have a Groq account and API key (from Step 6), there's no
new service to sign up for - we're just using a different endpoint of
the same Groq API we already use for the LLM.
"""

import logging
from groq import Groq

from src.config import GROQ_API_KEY

logger = logging.getLogger(__name__)

# WHY a module-level client instead of creating one per call:
# Creating a new Groq client on every transcription is wasteful (extra
# setup overhead each time). We create ONE client when this module is
# first imported, and reuse it for every transcription request.
_groq_client = Groq(api_key=GROQ_API_KEY)


def transcribe_audio(audio_bytes: bytes, filename: str = "recording.wav") -> str:
    """
    Converts recorded audio into text using Groq's Whisper model.

    Args:
        audio_bytes: The raw audio data (from Streamlit's audio recorder).
        filename: A filename to associate with the audio data. Groq's API
                  requires this even though we're not saving a real file -
                  it uses the extension to understand the audio format.

    Returns:
        The transcribed text as a string. Returns an empty string if
        transcription fails, so calling code can handle that gracefully
        (e.g., show "Sorry, I couldn't understand that" instead of crashing).

    Example:
        >>> with open("test.wav", "rb") as f:
        ...     text = transcribe_audio(f.read())
        >>> print(text)
        "What's the weather like today?"
    """
    try:
        logger.info("Transcribing audio...")

        # WHY we pass a tuple (filename, bytes) instead of just bytes:
        # Groq's API (like most audio APIs) needs a filename with the
        # correct extension to know HOW to decode the audio format
        # (wav, mp3, etc.) - it can't just guess from raw bytes alone.
        transcription = _groq_client.audio.transcriptions.create(
            file=(filename, audio_bytes),
            model="whisper-large-v3",
            response_format="text",
        )

        # WHY we handle both string and object responses:
        # Depending on response_format, the Groq SDK may return a plain
        # string OR an object with a .text attribute. This makes our
        # function work reliably either way.
        text = transcription if isinstance(transcription, str) else transcription.text

        text = text.strip()
        logger.info(f"Transcription result: {text}")
        return text

    except Exception as e:
        logger.error(f"Audio transcription failed: {e}")
        return ""


# ---------------------------------------------------------
# Quick manual test
# ---------------------------------------------------------
# WHY this test needs a real audio file:
# Unlike our other modules, we can't easily "fake" audio input for a
# quick test. To test this file directly, place a short .wav file named
# "test_audio.wav" in the project root and run: python -m src.voice
if __name__ == "__main__":
    import os

    logging.basicConfig(level=logging.INFO)

    test_file = "test_audio.wav"
    if os.path.exists(test_file):
        with open(test_file, "rb") as f:
            audio_data = f.read()
        result = transcribe_audio(audio_data, filename=test_file)
        print(f"Transcribed text: {result}")
    else:
        print(
            f"No '{test_file}' found in the project root. "
            "This module will be properly tested through the Streamlit UI instead."
        )