"""History window - shows transcription history."""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from typing import Callable, Optional

import pyperclip

from ..storage import storage


class HistoryWindow:
    """Window showing transcription history."""

    def __init__(self, on_close: Optional[Callable] = None):
        self._on_close = on_close
        self._window: Optional[tk.Toplevel] = None
        self._tree: Optional[ttk.Treeview] = None

    def show(self, parent: Optional[tk.Tk] = None) -> None:
        """Show the history window."""
        if self._window and self._window.winfo_exists():
            self._window.lift()
            self._window.focus_force()
            return

        # Create window
        if parent:
            self._window = tk.Toplevel(parent)
        else:
            self._window = tk.Tk()

        self._window.title("VoiceType - История")
        self._window.geometry("700x500")
        self._window.minsize(500, 300)

        # Icon (if available)
        try:
            self._window.iconbitmap(default="")
        except:
            pass

        self._create_widgets()
        self._load_history()

        # Handle close
        self._window.protocol("WM_DELETE_WINDOW", self._close)

        # Center on screen
        self._window.update_idletasks()
        x = (self._window.winfo_screenwidth() - 700) // 2
        y = (self._window.winfo_screenheight() - 500) // 2
        self._window.geometry(f"+{x}+{y}")

    def _create_widgets(self) -> None:
        """Create window widgets."""
        # Main frame with padding
        main_frame = ttk.Frame(self._window, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        title_label = ttk.Label(
            main_frame,
            text="История транскрибаций",
            font=("Segoe UI", 14, "bold"),
        )
        title_label.pack(anchor=tk.W, pady=(0, 10))

        # Treeview with scrollbar
        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Treeview
        columns = ("time", "text", "duration")
        self._tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
            yscrollcommand=scrollbar.set,
        )

        # Column headings
        self._tree.heading("time", text="Время")
        self._tree.heading("text", text="Текст")
        self._tree.heading("duration", text="Длит.")

        # Column widths
        self._tree.column("time", width=120, minwidth=100)
        self._tree.column("text", width=450, minwidth=200)
        self._tree.column("duration", width=60, minwidth=50)

        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self._tree.yview)

        # Double-click to copy
        self._tree.bind("<Double-1>", self._on_double_click)

        # Buttons frame
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))

        # Copy button
        copy_btn = ttk.Button(
            btn_frame,
            text="📋 Копировать",
            command=self._copy_selected,
            width=15,
        )
        copy_btn.pack(side=tk.LEFT, padx=(0, 5))

        # Delete button
        delete_btn = ttk.Button(
            btn_frame,
            text="🗑️ Удалить",
            command=self._delete_selected,
            width=15,
        )
        delete_btn.pack(side=tk.LEFT, padx=(0, 5))

        # Clear all button
        clear_btn = ttk.Button(
            btn_frame,
            text="🧹 Очистить всё",
            command=self._clear_all,
            width=15,
        )
        clear_btn.pack(side=tk.LEFT)

        # Refresh button
        refresh_btn = ttk.Button(
            btn_frame,
            text="🔄 Обновить",
            command=self._load_history,
            width=12,
        )
        refresh_btn.pack(side=tk.RIGHT)

        # Status bar
        self._status_var = tk.StringVar(value="")
        status_label = ttk.Label(
            main_frame,
            textvariable=self._status_var,
            foreground="gray",
        )
        status_label.pack(anchor=tk.W, pady=(5, 0))

    def _load_history(self) -> None:
        """Load history into treeview."""
        # Clear existing
        for item in self._tree.get_children():
            self._tree.delete(item)

        # Load from storage
        history = storage.get_history()

        for entry in history:
            # Format timestamp
            try:
                dt = datetime.fromisoformat(entry["timestamp"])
                time_str = dt.strftime("%d.%m %H:%M:%S")
            except:
                time_str = entry.get("timestamp", "")[:16]

            # Truncate long text for display
            text = entry.get("text", "")
            display_text = text[:100] + "..." if len(text) > 100 else text

            # Duration
            duration = entry.get("duration", 0)
            duration_str = f"{duration}с" if duration else ""

            # Insert row (store full text and ID in tags)
            self._tree.insert(
                "",
                tk.END,
                values=(time_str, display_text, duration_str),
                tags=(str(entry.get("id", 0)), text),
            )

        # Update status
        count = len(history)
        self._status_var.set(f"Всего записей: {count}")

    def _get_selected_entry(self) -> tuple:
        """Get selected entry (id, full_text)."""
        selection = self._tree.selection()
        if not selection:
            return None, None

        item = selection[0]
        tags = self._tree.item(item, "tags")
        if len(tags) >= 2:
            entry_id = int(tags[0])
            full_text = tags[1]
            return entry_id, full_text
        return None, None

    def _on_double_click(self, event) -> None:
        """Handle double-click - copy text."""
        self._copy_selected()

    def _copy_selected(self) -> None:
        """Copy selected entry to clipboard."""
        entry_id, full_text = self._get_selected_entry()
        if full_text:
            pyperclip.copy(full_text)
            self._status_var.set("✓ Скопировано в буфер обмена")

    def _delete_selected(self) -> None:
        """Delete selected entry."""
        entry_id, _ = self._get_selected_entry()
        if entry_id:
            if storage.delete_from_history(entry_id):
                self._load_history()
                self._status_var.set("✓ Запись удалена")

    def _clear_all(self) -> None:
        """Clear all history."""
        if messagebox.askyesno(
            "Очистить историю",
            "Удалить всю историю транскрибаций?",
            parent=self._window,
        ):
            storage.clear_history()
            self._load_history()
            self._status_var.set("✓ История очищена")

    def _close(self) -> None:
        """Close the window."""
        if self._window:
            self._window.destroy()
            self._window = None
        if self._on_close:
            self._on_close()

    def refresh(self) -> None:
        """Refresh history (call from outside)."""
        if self._window and self._window.winfo_exists():
            self._load_history()
