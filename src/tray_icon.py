"""System tray icon with menu."""

import logging
import threading
from enum import Enum
from typing import Callable, Optional

from PIL import Image, ImageDraw
import pystray

logger = logging.getLogger(__name__)


class TrayState(Enum):
    """Tray icon states."""
    READY = "ready"           # Green - waiting
    RECORDING = "recording"   # Red - recording audio
    PROCESSING = "processing" # Yellow - transcribing
    ERROR = "error"           # Red with X


class TrayIcon:
    """System tray icon for VoiceType."""

    ICON_SIZE = 64

    def __init__(
        self,
        on_quit: Optional[Callable[[], None]] = None,
        on_settings: Optional[Callable[[], None]] = None,
        on_history: Optional[Callable[[], None]] = None,
    ):
        self._on_quit = on_quit
        self._on_settings = on_settings
        self._on_history = on_history
        self._icon: Optional[pystray.Icon] = None
        self._state = TrayState.READY
        self._thread: Optional[threading.Thread] = None

    def _create_icon_image(self, state: TrayState) -> Image.Image:
        """Create icon image for given state."""
        img = Image.new("RGBA", (self.ICON_SIZE, self.ICON_SIZE), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Colors for different states
        colors = {
            TrayState.READY: "#22c55e",      # Green
            TrayState.RECORDING: "#ef4444",  # Red
            TrayState.PROCESSING: "#eab308", # Yellow
            TrayState.ERROR: "#dc2626",      # Dark red
        }

        color = colors.get(state, "#22c55e")

        # Draw filled circle
        padding = 4
        draw.ellipse(
            [padding, padding, self.ICON_SIZE - padding, self.ICON_SIZE - padding],
            fill=color,
            outline="#ffffff",
            width=2,
        )

        # Draw microphone icon in center
        center = self.ICON_SIZE // 2
        mic_color = "#ffffff"

        # Microphone body (rounded rectangle)
        mic_width = 12
        mic_height = 20
        draw.rounded_rectangle(
            [
                center - mic_width // 2,
                center - mic_height // 2 - 4,
                center + mic_width // 2,
                center + mic_height // 2 - 4,
            ],
            radius=6,
            fill=mic_color,
        )

        # Microphone stand arc
        draw.arc(
            [
                center - mic_width - 2,
                center - 4,
                center + mic_width + 2,
                center + mic_height - 4,
            ],
            start=0,
            end=180,
            fill=mic_color,
            width=3,
        )

        # Microphone base
        draw.line(
            [center, center + mic_height - 2, center, center + mic_height + 8],
            fill=mic_color,
            width=3,
        )
        draw.line(
            [center - 8, center + mic_height + 8, center + 8, center + mic_height + 8],
            fill=mic_color,
            width=3,
        )

        return img

    def _create_menu(self) -> pystray.Menu:
        """Create tray menu."""
        return pystray.Menu(
            pystray.MenuItem(
                "VoiceType",
                None,
                enabled=False,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "📜 История",
                self._history_clicked,
            ),
            pystray.MenuItem(
                "⚙️ Настройки",
                self._settings_clicked,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "❌ Выход",
                self._quit_clicked,
            ),
        )

    def _history_clicked(self, icon, item):
        """Handle history menu click."""
        logger.debug("History clicked")
        if self._on_history:
            # Run in separate thread to not block tray
            threading.Thread(target=self._on_history, daemon=True).start()

    def _settings_clicked(self, icon, item):
        """Handle settings menu click."""
        logger.debug("Settings clicked")
        if self._on_settings:
            threading.Thread(target=self._on_settings, daemon=True).start()

    def _quit_clicked(self, icon, item):
        """Handle quit menu click."""
        logger.info("Quit requested from tray")
        if self._on_quit:
            self._on_quit()
        self.stop()

    def set_state(self, state: TrayState) -> None:
        """Update tray icon state."""
        self._state = state
        if self._icon:
            self._icon.icon = self._create_icon_image(state)

            # Update tooltip
            tooltips = {
                TrayState.READY: "VoiceType - Готов (зажмите клавишу для записи)",
                TrayState.RECORDING: "VoiceType - Запись...",
                TrayState.PROCESSING: "VoiceType - Обработка...",
                TrayState.ERROR: "VoiceType - Ошибка",
            }
            self._icon.title = tooltips.get(state, "VoiceType")

        logger.debug(f"Tray state: {state.value}")

    def start(self) -> None:
        """Start tray icon in background thread."""
        if self._icon:
            return

        self._icon = pystray.Icon(
            name="VoiceType",
            icon=self._create_icon_image(TrayState.READY),
            title="VoiceType - Готов",
            menu=self._create_menu(),
        )

        self._thread = threading.Thread(target=self._icon.run, daemon=True)
        self._thread.start()
        logger.info("Tray icon started")

    def stop(self) -> None:
        """Stop tray icon."""
        if self._icon:
            self._icon.stop()
            self._icon = None
        logger.info("Tray icon stopped")

    @property
    def state(self) -> TrayState:
        """Get current state."""
        return self._state
