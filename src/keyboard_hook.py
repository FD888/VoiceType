"""Global keyboard hook via X11 XGrabKey (no root required)."""

import logging
import threading
from typing import Callable, Optional

from Xlib import X, display as xdisplay
from Xlib.error import XError

logger = logging.getLogger(__name__)

# X11 keysym values for hotkey names.
# Lists allow locale fallbacks (e.g. num_decimal is KP_Separator on Russian keyboards).
_KEYSYM_MAP = {
    "num_decimal":  [0xffac, 0xffae, 0xff9f],  # KP_Separator, KP_Decimal, KP_Delete
    "num_insert":   [0xff9e, 0xff63],
    "num_0":        [0xffb0],
    "num_1":        [0xffb1],
    "num_2":        [0xffb2],
    "num_3":        [0xffb3],
    "num_4":        [0xffb4],
    "num_5":        [0xffb5],
    "num_6":        [0xffb6],
    "num_7":        [0xffb7],
    "num_8":        [0xffb8],
    "num_9":        [0xffb9],
    "num_divide":   [0xffaf],
    "num_multiply": [0xffaa],
    "num_subtract": [0xffad],
    "num_add":      [0xffab],
    "insert":       [0xff63],
    "pause":        [0xff13],
    "scroll_lock":  [0xff14],
    "f13":          [0xffca],
    "f14":          [0xffcb],
    "f15":          [0xffcc],
}


class KeyboardHook:
    """
    Global keyboard hook using X11 XGrabKey.
    Captures the hotkey globally and suppresses it from other applications.
    No root required — works on any X11 session.
    """

    def __init__(
        self,
        on_press_callback: Optional[Callable[[], None]] = None,
        on_release_callback: Optional[Callable[[], None]] = None,
        hotkey: str = "num_decimal",
    ):
        self._on_press = on_press_callback
        self._on_release = on_release_callback
        self._hotkey = hotkey
        self._is_pressed = False
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._display: Optional[xdisplay.Display] = None
        self._stop_event = threading.Event()

    def set_hotkey(self, hotkey: str) -> None:
        self._hotkey = hotkey
        logger.info(f"Hotkey set to: {hotkey}")

    def _get_keycodes(self) -> list:
        """Return list of X11 keycodes to grab for the configured hotkey."""
        hotkey = self._hotkey
        keysyms = []

        if hotkey in _KEYSYM_MAP:
            keysyms = _KEYSYM_MAP[hotkey]
        elif hotkey.startswith("scan_"):
            try:
                scan = int(hotkey.split("_")[1])
                return [scan + 8]  # X11 keycode = scan + 8
            except Exception:
                pass
        elif hotkey.startswith("vk_"):
            try:
                keysyms = [int(hotkey.split("_")[1])]
            except Exception:
                pass

        keycodes = []
        for sym in keysyms:
            kc = self._display.keysym_to_keycode(sym)
            if kc and kc not in keycodes:
                keycodes.append(kc)
        return keycodes

    def _event_loop(self) -> None:
        try:
            self._display = xdisplay.Display()
            root = self._display.screen().root

            keycodes = self._get_keycodes()
            if not keycodes:
                logger.error(f"No keycodes found for hotkey: {self._hotkey}")
                return

            logger.info(f"Grabbing key: {self._hotkey} -> keycodes {keycodes}")

            for keycode in keycodes:
                root.grab_key(keycode, X.AnyModifier, True,
                              X.GrabModeAsync, X.GrabModeAsync)

            root.change_attributes(event_mask=X.KeyPressMask | X.KeyReleaseMask)
            self._display.flush()

            # Disable auto-repeat synthetic KeyRelease events
            try:
                self._display.xkb_set_detectable_auto_repeat(True)
            except Exception:
                pass  # fallback: detect manually below

            while not self._stop_event.is_set():
                while self._display.pending_events():
                    event = self._display.next_event()
                    if event.type == X.KeyPress and event.detail in keycodes:
                        if not self._is_pressed:
                            self._is_pressed = True
                            logger.debug("Hotkey pressed")
                            if self._on_press:
                                threading.Thread(target=self._on_press, daemon=True).start()
                    elif event.type == X.KeyRelease and event.detail in keycodes:
                        # Check if next event is a KeyPress with same keycode+time = auto-repeat
                        if self._display.pending_events():
                            next_ev = self._display.next_event()
                            if (next_ev.type == X.KeyPress and
                                    next_ev.detail in keycodes and
                                    next_ev.time == event.time):
                                continue  # auto-repeat, skip both
                            else:
                                # Process the peeked event too
                                if next_ev.type == X.KeyPress and next_ev.detail in keycodes:
                                    if not self._is_pressed:
                                        self._is_pressed = True
                                        if self._on_press:
                                            threading.Thread(target=self._on_press, daemon=True).start()
                        if self._is_pressed:
                            self._is_pressed = False
                            logger.debug("Hotkey released")
                            if self._on_release:
                                threading.Thread(target=self._on_release, daemon=True).start()

                self._stop_event.wait(timeout=0.02)

        except XError as e:
            logger.error(f"X11 error in keyboard hook: {e}")
        except Exception as e:
            logger.error(f"Keyboard hook error: {e}", exc_info=True)
        finally:
            if self._display:
                try:
                    self._display.close()
                except Exception:
                    pass
            self._running = False

    def start(self) -> None:
        if self._running:
            return
        self._stop_event.clear()
        self._running = True
        self._thread = threading.Thread(target=self._event_loop, daemon=True)
        self._thread.start()
        logger.info(f"Keyboard hook started (hotkey: {self._hotkey})")

    def stop(self) -> None:
        if not self._running:
            return
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2.0)
        self._running = False
        self._is_pressed = False
        logger.info("Keyboard hook stopped")

    def restart(self) -> None:
        self.stop()
        self.start()

    @property
    def is_running(self) -> bool:
        return self._running
