"""Whisper transcription service."""

import logging
from pathlib import Path
from typing import Optional

from faster_whisper import WhisperModel

from .config import config

logger = logging.getLogger(__name__)


class WhisperService:
    """Service for audio transcription using faster-whisper."""

    def __init__(self):
        self.model: Optional[WhisperModel] = None
        self._loaded = False
        self._current_model = None
        self._current_device = None

    def load_model(self) -> None:
        """Load the Whisper model. Call this once at startup."""
        model_name = config.WHISPER_MODEL
        device = config.WHISPER_DEVICE

        # Skip if already loaded with same config
        if self._loaded and self._current_model == model_name and self._current_device == device:
            return

        logger.info(f"Loading Whisper model '{model_name}' on {device}...")

        # Determine compute type based on device
        compute_type = "int8" if device == "cpu" else "float16"

        self.model = WhisperModel(
            model_name,
            device=device,
            compute_type=compute_type,
        )

        self._loaded = True
        self._current_model = model_name
        self._current_device = device
        logger.info("Whisper model loaded successfully")

    def transcribe(self, audio_path: Path | str) -> str:
        """
        Transcribe audio file to text.

        Args:
            audio_path: Path to audio file (WAV format, 16kHz mono)

        Returns:
            Transcribed text
        """
        if self.model is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")

        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        logger.debug(f"Transcribing {audio_path}...")

        segments, info = self.model.transcribe(
            str(audio_path),
            language=config.WHISPER_LANGUAGE,
            beam_size=5,
            vad_filter=True,
        )

        text_parts = [segment.text.strip() for segment in segments]
        result = " ".join(text_parts)

        logger.debug(f"Transcription: {result[:50]}...")
        return result

    def transcribe_array(self, audio_array) -> str:
        """
        Transcribe numpy audio array directly.

        Args:
            audio_array: numpy array with audio data (float32, 16kHz)

        Returns:
            Transcribed text
        """
        if self.model is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")

        logger.debug("Transcribing audio array...")

        segments, info = self.model.transcribe(
            audio_array,
            language=config.WHISPER_LANGUAGE,
            beam_size=5,
            vad_filter=True,
        )

        text_parts = [segment.text.strip() for segment in segments]
        result = " ".join(text_parts)

        logger.debug(f"Transcription: {result[:50] if result else '(empty)'}...")
        return result

    @property
    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._loaded


# Global instance
whisper_service = WhisperService()
