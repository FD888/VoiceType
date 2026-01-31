"""Configuration for VoiceType."""

import os
from pathlib import Path


class Config:
    """Application configuration - can be modified at runtime."""

    # Whisper settings (loaded from storage)
    WHISPER_MODEL: str = "small"
    WHISPER_DEVICE: str = "cpu"
    WHISPER_COMPUTE_TYPE: str = "int8"
    WHISPER_LANGUAGE: str = "ru"

    # Audio settings
    SAMPLE_RATE: int = 16000
    CHANNELS: int = 1  # Mono for Whisper

    # Paths
    TEMP_DIR: Path = Path(os.getenv("TEMP", "/tmp")) / "voicetype"


config = Config()
