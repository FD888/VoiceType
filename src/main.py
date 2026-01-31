"""VoiceType - Voice input via keyboard hotkey.

Hold hotkey to record, release to transcribe and paste.
"""

import logging
import signal
import sys
import threading
import time
import queue

from .audio_recorder import audio_recorder
from .keyboard_hook import KeyboardHook
from .storage import storage
from .text_inserter import insert_text
from .tray_icon import TrayIcon, TrayState
from .whisper_service import whisper_service

import pyperclip

# Setup logging
log_level = logging.DEBUG if "--debug" in sys.argv else logging.INFO
logging.basicConfig(
    level=log_level,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


class VoiceType:
    """Main application class."""

    def __init__(self):
        self._running = False
        self._shutdown_event = threading.Event()
        self._recording_start_time = 0

        # Queue for GUI commands (thread-safe)
        self._gui_queue = queue.Queue()

        # Tkinter root and windows (created in main thread)
        self._tk_root = None
        self._history_window = None
        self._settings_window = None
        self._overlay = None

        # Components
        self._tray = TrayIcon(
            on_quit=self.stop,
            on_settings=lambda: self._gui_queue.put("settings"),
            on_history=lambda: self._gui_queue.put("history"),
        )

        # Get hotkey from settings
        hotkey = storage.get("hotkey", "num_decimal")
        self._keyboard_hook = KeyboardHook(
            on_press_callback=self._on_hotkey_press,
            on_release_callback=self._on_hotkey_release,
            hotkey=hotkey,
        )

    def _init_tk(self) -> None:
        """Initialize tkinter in main thread."""
        if self._tk_root is not None:
            return

        import tkinter as tk
        self._tk_root = tk.Tk()
        self._tk_root.withdraw()  # Hide main window

        # Import GUI components
        from .gui.history_window import HistoryWindow
        from .gui.settings_window import SettingsWindow

        self._history_window = HistoryWindow()
        self._settings_window = SettingsWindow(on_save=self._on_settings_saved)

        # Initialize overlay if enabled
        if storage.get("show_overlay", True):
            from .overlay import OverlayIndicator
            self._overlay = OverlayIndicator()

    def _process_gui_queue(self) -> None:
        """Process GUI commands from queue (called in main thread)."""
        try:
            while True:
                cmd = self._gui_queue.get_nowait()
                if cmd == "settings":
                    self._settings_window.show(self._tk_root)
                elif cmd == "history":
                    self._history_window.show(self._tk_root)
                elif cmd == "refresh_history":
                    if self._history_window:
                        self._history_window.refresh()
        except queue.Empty:
            pass

    def _show_history(self) -> None:
        """Show history window."""
        self._gui_queue.put("history")

    def _show_settings(self) -> None:
        """Show settings window."""
        self._gui_queue.put("settings")

    def _on_settings_saved(self, settings: dict) -> None:
        """Called when settings are saved."""
        # Update hotkey if changed
        new_hotkey = settings.get("hotkey")
        if new_hotkey:
            self._keyboard_hook.set_hotkey(new_hotkey)
            self._keyboard_hook.restart()

        logger.info("Settings updated")

    def _set_state(self, state: TrayState) -> None:
        """Set state for tray and overlay."""
        self._tray.set_state(state)
        if self._overlay:
            from .overlay import OverlayState
            state_map = {
                TrayState.READY: OverlayState.READY,
                TrayState.RECORDING: OverlayState.RECORDING,
                TrayState.PROCESSING: OverlayState.PROCESSING,
                TrayState.ERROR: OverlayState.ERROR,
            }
            self._overlay.set_state(state_map.get(state, OverlayState.READY))

    def _on_hotkey_press(self) -> None:
        """Called when hotkey is pressed - start recording."""
        logger.info("Starting recording...")
        self._recording_start_time = time.time()
        self._set_state(TrayState.RECORDING)
        audio_recorder.start_recording()

    def _on_hotkey_release(self) -> None:
        """Called when hotkey is released - stop recording and transcribe."""
        logger.info("Stopping recording...")

        # Calculate duration
        duration = time.time() - self._recording_start_time

        # Get recorded audio
        audio = audio_recorder.stop_recording()

        if audio is None or len(audio) < 16000 * 0.3:  # Less than 0.3 seconds
            logger.warning("Recording too short, ignoring")
            self._set_state(TrayState.READY)
            return

        # Transcribe
        self._set_state(TrayState.PROCESSING)
        try:
            text = whisper_service.transcribe_array(audio)

            if text and text.strip():
                text = text.strip()

                # Save to history
                storage.add_to_history(text, duration)
                self._gui_queue.put("refresh_history")

                # Copy to clipboard if enabled
                if storage.get("auto_copy", True):
                    pyperclip.copy(text)
                    logger.info("Copied to clipboard")

                # Auto-paste if enabled
                if storage.get("auto_paste", True):
                    insert_text(text)
                    logger.info(f"Inserted: {text[:50]}...")
                else:
                    logger.info(f"Transcribed: {text[:50]}...")

            else:
                logger.warning("Empty transcription")

        except Exception as e:
            logger.error(f"Transcription error: {e}")
            self._set_state(TrayState.ERROR)
            time.sleep(1)

        self._set_state(TrayState.READY)

    def start(self) -> None:
        """Start the application."""
        # Load settings
        model = storage.get("whisper_model", "small")
        device = storage.get("whisper_device", "cpu")
        language = storage.get("whisper_language", "ru")
        hotkey = storage.get("hotkey", "num_decimal")

        logger.info("=" * 50)
        logger.info("VoiceType starting...")
        logger.info(f"Whisper model: {model}")
        logger.info(f"Device: {device}")
        logger.info(f"Language: {language}")
        logger.info(f"Hotkey: {hotkey}")
        logger.info("=" * 50)

        # Configure whisper from settings
        from .config import config
        config.WHISPER_MODEL = model
        config.WHISPER_DEVICE = device
        config.WHISPER_LANGUAGE = language

        # Load Whisper model
        logger.info("Loading Whisper model (this may take a moment)...")
        whisper_service.load_model()
        logger.info("Whisper model ready!")

        # Initialize tkinter and GUI
        self._init_tk()

        # Start overlay if enabled
        if self._overlay:
            self._overlay.start()

        # Start components
        self._tray.start()
        self._keyboard_hook.start()

        self._running = True
        logger.info("")
        logger.info("VoiceType is ready!")
        logger.info("Hold hotkey to record, release to transcribe.")
        logger.info("Right-click tray icon for menu.")
        logger.info("")

    def stop(self) -> None:
        """Stop the application."""
        if not self._running:
            return

        logger.info("Stopping VoiceType...")
        self._running = False
        self._shutdown_event.set()

        self._keyboard_hook.stop()
        self._tray.stop()

        if self._overlay:
            self._overlay.stop()

        if self._tk_root:
            try:
                self._tk_root.quit()
                self._tk_root.destroy()
            except:
                pass

        logger.info("VoiceType stopped")

    def run(self) -> None:
        """Run the application (blocking)."""
        self.start()

        # Setup signal handlers
        def signal_handler(sig, frame):
            logger.info("Received shutdown signal")
            self.stop()

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        # Main loop - process tkinter events
        try:
            while self._running:
                # Process GUI commands
                self._process_gui_queue()

                # Update tkinter
                if self._tk_root:
                    try:
                        self._tk_root.update()
                    except Exception:
                        pass

                # Small sleep to prevent CPU spinning
                time.sleep(0.05)

        except KeyboardInterrupt:
            pass
        finally:
            self.stop()


def main():
    """Entry point."""
    app = VoiceType()
    app.run()


if __name__ == "__main__":
    main()
