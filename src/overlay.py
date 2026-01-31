"""Overlay indicator window - always on top."""

import threading
import tkinter as tk
from enum import Enum
from typing import Optional
import queue


class OverlayState(Enum):
    """Overlay states with colors."""
    READY = "#22c55e"      # Green - ready to record
    RECORDING = "#ef4444"  # Red - recording
    PROCESSING = "#eab308" # Yellow - processing
    ERROR = "#dc2626"      # Dark red - error


class OverlayIndicator:
    """
    Small overlay window in corner of screen.
    Shows recording state with colored circle.
    """

    SIZE = 24  # Circle diameter (small)
    PADDING = 15  # Distance from screen edge
    ALPHA = 0.7  # Transparency (0.0 - 1.0)

    def __init__(self):
        self._root: Optional[tk.Toplevel] = None
        self._canvas: Optional[tk.Canvas] = None
        self._circle_id: Optional[int] = None
        self._state = OverlayState.READY
        self._state_queue = queue.Queue()
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def _create_window(self) -> None:
        """Create the overlay window in its own Tk instance."""
        self._root = tk.Tk()
        self._root.title("")

        # Remove window decorations
        self._root.overrideredirect(True)

        # Always on top
        self._root.attributes("-topmost", True)

        # Transparency
        self._root.attributes("-alpha", self.ALPHA)

        # Size and background
        window_size = self.SIZE + 6
        self._root.geometry(f"{window_size}x{window_size}")
        self._root.configure(bg="#000000")

        # Position in bottom-right corner
        screen_w = self._root.winfo_screenwidth()
        screen_h = self._root.winfo_screenheight()
        x = screen_w - window_size - self.PADDING
        y = screen_h - window_size - self.PADDING - 45  # Above taskbar

        self._root.geometry(f"+{x}+{y}")

        # Canvas for drawing
        self._canvas = tk.Canvas(
            self._root,
            width=window_size,
            height=window_size,
            bg="#000000",
            highlightthickness=0,
        )
        self._canvas.pack()

        # Draw circle
        padding = 3
        self._circle_id = self._canvas.create_oval(
            padding, padding,
            self.SIZE + padding, self.SIZE + padding,
            fill=self._state.value,
            outline="#ffffff",
            width=1,
        )

        # Allow dragging
        self._canvas.bind("<Button-1>", self._start_drag)
        self._canvas.bind("<B1-Motion>", self._drag)

        # Schedule state check
        self._root.after(50, self._check_state_queue)

    def _start_drag(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _drag(self, event):
        x = self._root.winfo_x() + event.x - self._drag_x
        y = self._root.winfo_y() + event.y - self._drag_y
        self._root.geometry(f"+{x}+{y}")

    def _check_state_queue(self) -> None:
        """Check for state updates from queue."""
        if not self._running:
            return

        try:
            while True:
                new_state = self._state_queue.get_nowait()
                self._state = new_state
                if self._canvas and self._circle_id:
                    self._canvas.itemconfig(self._circle_id, fill=new_state.value)
        except queue.Empty:
            pass

        if self._root and self._running:
            self._root.after(50, self._check_state_queue)

    def set_state(self, state: OverlayState) -> None:
        """Update overlay state (thread-safe)."""
        self._state_queue.put(state)

    def _run(self) -> None:
        """Run overlay mainloop in separate thread."""
        self._create_window()
        self._running = True
        self._root.mainloop()

    def start(self) -> None:
        """Start overlay in background thread."""
        if self._thread and self._thread.is_alive():
            return

        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop and close overlay."""
        self._running = False
        if self._root:
            try:
                self._root.after(0, self._root.destroy)
            except:
                pass
        self._root = None
