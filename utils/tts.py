import edge_tts
import asyncio
import tempfile
import os

async def _generate_speech_async(text: str, voice: str = "en-US-AriaNeural", rate: str = "+5%"):
    """
    Generate speech from text asynchronously
    
    Available voices:
    - en-US-AriaNeural (Female, Professional)
    - en-US-GuyNeural (Male, Professional)
    - en-GB-SoniaNeural (British Female)
    - en-AU-NatashaNeural (Australian Female)
    """
    try:
        # Create communicator
        communicate = edge_tts.Communicate(
            text,
            voice=voice,
            rate=rate,
            pitch="+0Hz"
        )
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
            tmp_path = tmp_file.name
        
        await communicate.save(tmp_path)
        
        # Read the audio bytes
        with open(tmp_path, "rb") as f:
            audio_bytes = f.read()
        
        # Cleanup
        try:
            os.unlink(tmp_path)
        except:
            pass
        
        return audio_bytes
    
    except Exception as e:
        print(f"TTS Error: {e}")
        return b""

def speak_question_async(text: str, voice: str = "en-US-AriaNeural"):
    """
    Synchronous wrapper for async TTS
    Returns audio bytes ready for playback
    """
    try:
        return asyncio.run(_generate_speech_async(text, voice))
    except Exception as e:
        print(f"TTS Wrapper Error: {e}")
        return b""

def get_available_voices():
    """Return list of available professional voices"""
    return {
        "Aria (Female, US)": "en-US-AriaNeural",
        "Guy (Male, US)": "en-US-GuyNeural",
        "Sonia (Female, UK)": "en-GB-SoniaNeural",
        "Natasha (Female, AU)": "en-AU-NatashaNeural"
    }