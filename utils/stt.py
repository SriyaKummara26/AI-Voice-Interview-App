import os
from groq import Groq

def _get_groq_client():
    """
    Safely initialize Groq client inside functions.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("❌ GROQ_API_KEY missing. Add it to your .env file.")
    return Groq(api_key=api_key)


def transcribe_audio_groq(audio_path):
    """
    Transcribe audio using Groq Whisper with error handling.
    """
    try:
        client = _get_groq_client()

        with open(audio_path, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                file=("audio.wav", audio_file.read(), "audio/wav"),
                model="whisper-large-v3-turbo",
                response_format="text",
                language="en",
                temperature=0.0
            )

        transcript = transcription.strip()

        # Filter invalid responses
        if len(transcript) < 3:
            return ""

        return transcript

    except Exception as e:
        print(f"[Transcription Error] {e}")
        return ""


def detect_silence_duration(audio_path):
    """
    Detect if audio contains meaningful speech.
    Returns True if speech detected, False if silence.
    """
    try:
        import wave
        import numpy as np

        with wave.open(audio_path, 'rb') as wf:
            frames = wf.readframes(wf.getnframes())

            duration = wf.getnframes() / wf.getframerate()
            if duration < 0.5:
                return False  # Too short

            audio_data = np.frombuffer(frames, dtype=np.int16)
            max_amp = np.max(np.abs(audio_data))

            return max_amp > 500  # Threshold for speech

    except Exception as e:
        print(f"[Silence Detection Error] {e}")
        return True  # Assume speech if detection fails


def analyze_voice_command(text):
    """
    Detect special voice commands (repeat/skip/stop/confirm).
    """
    if not text:
        return None

    t = text.lower().strip()

    if any(x in t for x in ["repeat", "say again", "didn't hear", "come again"]):
        return "repeat"

    if any(x in t for x in ["skip", "next question", "pass"]):
        return "skip"

    if any(x in t for x in ["stop", "end interview", "finish", "quit"]):
        return "stop"

    if any(x in t for x in ["yes", "i'm here", "continue", "go ahead"]):
        return "confirm"

    return None
