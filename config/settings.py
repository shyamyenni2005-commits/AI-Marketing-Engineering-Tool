import os
from pathlib import Path
from pydantic import BaseModel, Field

class Settings(BaseModel):
    # Base paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    OUTPUT_DIR: Path = BASE_DIR / "output"
    DB_PATH: Path = DATA_DIR / "marketing_warehouse.duckdb"

    # Ollama Host & Configuration
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://61.2.142.91:8885")
    DEFAULT_TEXT_MODEL: str = os.getenv("DEFAULT_TEXT_MODEL", "llama3.2:3b")
    FAST_TEXT_MODEL: str = os.getenv("FAST_TEXT_MODEL", "llama3.2:3b")
    VISION_MODEL: str = os.getenv("VISION_MODEL", "llama3.2-vision:11b")
    OLLAMA_TIMEOUT: int = int(os.getenv("OLLAMA_TIMEOUT", "120"))

    # Free Audio & Voice (Edge-TTS)
    DEFAULT_VOICE: str = os.getenv("DEFAULT_VOICE", "en-US-AndrewMultilingualNeural")
    VOICE_RATE: str = os.getenv("VOICE_RATE", "+0%")
    VOICE_PITCH: str = os.getenv("VOICE_PITCH", "+0Hz")

    # Image Generation (Free Pollinations API or optional Fal/OpenAI)
    IMAGE_PROVIDER: str = os.getenv("IMAGE_PROVIDER", "pollinations")  # pollinations, fal, openai
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    FAL_KEY: str = os.getenv("FAL_KEY", "")

    # Ad Platforms (Write-Only)
    META_ACCESS_TOKEN: str = os.getenv("META_ACCESS_TOKEN", "")
    META_AD_ACCOUNT_ID: str = os.getenv("META_AD_ACCOUNT_ID", "")
    GOOGLE_ADS_CUSTOMER_ID: str = os.getenv("GOOGLE_ADS_CUSTOMER_ID", "")

    # Web Dashboard & Admin Role Access
    WEB_HOST: str = os.getenv("WEB_HOST", "127.0.0.1")
    WEB_PORT: int = int(os.getenv("WEB_PORT", "8080"))
    ADMIN_PASSCODE: str = os.getenv("ADMIN_PASSCODE", "admin123")

    def ensure_directories(self) -> None:
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        (self.OUTPUT_DIR / "images").mkdir(parents=True, exist_ok=True)
        (self.OUTPUT_DIR / "audio").mkdir(parents=True, exist_ok=True)
        (self.OUTPUT_DIR / "video").mkdir(parents=True, exist_ok=True)

settings = Settings()
settings.ensure_directories()
