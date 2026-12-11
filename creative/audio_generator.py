"""Audio voice-over generator using free, realistic Edge-TTS."""
import asyncio
import re
import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
import edge_tts
from config.settings import settings

def sanitize_speech_text(text: str) -> str:
    """Strips timestamps (0-3s), stage directions, markdown, and brackets from spoken audio."""
    # 1. Remove bracketed or parenthesized timestamps e.g. (0-3s), [3-12s], (15-22s), [0:00-0:03]
    cleaned = re.sub(r'[\(\[]\s*\d+(?::\d+)?\s*[-–—]\s*\d+(?::\d+)?\s*[a-zA-Z]*\s*[\)\]]', '', text)
    # 2. Remove bracketed stage directions like [Hook], [Cut to screen], [CTA]
    cleaned = re.sub(r'\[.*?\]', '', cleaned)
    # 3. Remove common parenthetical stage cues (pause, smiling, laughing, etc.)
    cleaned = re.sub(
        r'\((?:pause|smiling|laughs|laughing|chuckles|giggles|sighs|camera|cut|zoom|music|beat|laughter|screen)\)',
        '',
        cleaned,
        flags=re.IGNORECASE
    )
    # 4. Remove pipes and markdown symbols
    cleaned = cleaned.replace('|', ',').replace('*', '').replace('~', '')
    # 5. Clean punctuation spacing and multiple whitespaces
    cleaned = re.sub(r'\s+([,\.!\?])', r'\1', cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

class AudioGenerator:
    @staticmethod
    async def _synthesize_async(text: str, voice: str, out_path: Path) -> List[Dict[str, Any]]:
        """Asynchronously synthesizes speech and collects word boundary timestamps."""
        communicate = edge_tts.Communicate(text, voice, rate=settings.VOICE_RATE, pitch=settings.VOICE_PITCH)
        word_boundaries = []
        with open(out_path, "wb") as f:
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    word_boundaries.append({
                        "text": chunk["text"],
                        "offset_ms": chunk["offset"] / 10000,
                        "duration_ms": chunk["duration"] / 10000
                    })
        return word_boundaries

    @classmethod
    def generate_speech(
        cls,
        script_text: str,
        voice: Optional[str] = None,
        output_filename: Optional[str] = None
    ) -> Dict[str, Any]:
        """Synchronous wrapper to generate studio-grade MP3 voiceover from sanitized text."""
        clean_text = sanitize_speech_text(script_text)
        chosen_voice = voice or settings.DEFAULT_VOICE
        filename = output_filename or f"voice_{uuid.uuid4().hex[:8]}.mp3"
        out_path = settings.OUTPUT_DIR / "audio" / filename

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        boundaries: List[Dict[str, Any]] = []
        try:
            boundaries = loop.run_until_complete(cls._synthesize_async(clean_text, chosen_voice, out_path))
        except Exception as e:
            print(f"[AudioGenerator] Edge-TTS failed ({e}). Falling back to offline Windows Speech...")
            cls._synthesize_windows_offline(clean_text, out_path)
            chosen_voice = "windows-offline-tts"
        finally:
            loop.close()

        return {
            "file_path": str(out_path),
            "voice": chosen_voice,
            "cleaned_text": clean_text,
            "word_timestamps": boundaries
        }

    @staticmethod
    def _synthesize_windows_offline(text: str, out_mp3_path: Path) -> None:
        """Offline fallback using Windows System.Speech.Synthesis -> FFmpeg MP3."""
        import subprocess
        from creative.video_editor import video_editor
        wav_path = out_mp3_path.with_suffix(".wav")
        safe_txt = text.replace("'", "''")
        ps_cmd = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.SetOutputToWaveFile('{str(wav_path)}'); "
            f"$s.Speak('{safe_txt}'); "
            "$s.Dispose()"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ff = video_editor.get_ffmpeg_binary()
        subprocess.run([ff, "-y", "-i", str(wav_path), "-c:a", "libmp3lame", "-b:a", "128k", str(out_mp3_path)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        wav_path.unlink(missing_ok=True)

audio_generator = AudioGenerator()
