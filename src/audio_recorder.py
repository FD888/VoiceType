"""Audio recording from microphone."""

import logging
import threading
from typing import Optional

import numpy as np
import sounddevice as sd

from .config import config

logger = logging.getLogger(__name__)


class AudioRecorder:
    """Records audio from microphone."""

    def __init__(self):
        self._recording = False
        self._audio_data: list[np.ndarray] = []
        self._stream: Optional[sd.InputStream] = None
        self._lock = threading.Lock()

    def start_recording(self) -> None:
        """Start recording audio from microphone."""
        with self._lock:
            if self._recording:
                logger.warning("Already recording")
                return

            self._audio_data = []
            self._recording = True

            def callback(indata, frames, time, status):
                if status:
                    logger.warning(f"Audio status: {status}")
                if self._recording:
                    self._audio_data.append(indata.copy())

            self._stream = sd.InputStream(
                samplerate=config.SAMPLE_RATE,
                channels=config.CHANNELS,
                dtype=np.float32,
                callback=callback,
            )
            self._stream.start()
            logger.info("Recording started")

    def stop_recording(self) -> Optional[np.ndarray]:
        """
        Stop recording and return audio data.

        Returns:
            numpy array with audio data (float32, mono) or None if no data
        """
        with self._lock:
            if not self._recording:
                logger.warning("Not recording")
                return None

            self._recording = False

            if self._stream:
                self._stream.stop()
                self._stream.close()
                self._stream = None

            if not self._audio_data:
                logger.warning("No audio data recorded")
                return None

            # Concatenate all chunks
            audio = np.concatenate(self._audio_data, axis=0)
            # Flatten to 1D (mono)
            audio = audio.flatten()

            duration = len(audio) / config.SAMPLE_RATE
            logger.info(f"Recording stopped: {duration:.1f}s")

            return audio

    @property
    def is_recording(self) -> bool:
        """Check if currently recording."""
        return self._recording


# Global instance
audio_recorder = AudioRecorder()
