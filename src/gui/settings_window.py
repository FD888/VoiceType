"""Settings window for VoiceType."""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional
import threading

import keyboard as kb

from ..storage import storage, AVAILABLE_HOTKEYS


class SettingsWindow:
    """Settings configuration window."""

    def __init__(
        self,
        on_close: Optional[Callable] = None,
        on_save: Optional[Callable[[dict], None]] = None,
    ):
        self._on_close = on_close
        self._on_save = on_save
        self._window: Optional[tk.Toplevel] = None
        self._vars: dict = {}
        self._capturing_key = False
        self._capture_hook = None

    def show(self, parent: Optional[tk.Tk] = None) -> None:
        """Show the settings window."""
        if self._window and self._window.winfo_exists():
            self._window.lift()
            self._window.focus_force()
            return

        if parent:
            self._window = tk.Toplevel(parent)
        else:
            self._window = tk.Tk()

        self._window.title("VoiceType - Настройки")
        self._window.geometry("500x600")
        self._window.resizable(False, False)

        self._create_widgets()
        self._load_settings()

        self._window.protocol("WM_DELETE_WINDOW", self._close)

        self._window.update_idletasks()
        x = (self._window.winfo_screenwidth() - 500) // 2
        y = (self._window.winfo_screenheight() - 600) // 2
        self._window.geometry(f"+{x}+{y}")

    def _create_widgets(self) -> None:
        """Create window widgets."""
        main_frame = ttk.Frame(self._window, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        title_label = ttk.Label(
            main_frame,
            text="Настройки",
            font=("Segoe UI", 14, "bold"),
        )
        title_label.pack(anchor=tk.W, pady=(0, 15))

        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True)

        # === Tab 1: General ===
        general_frame = ttk.Frame(notebook, padding=10)
        notebook.add(general_frame, text="Основные")

        # Hotkey selection
        hotkey_frame = ttk.LabelFrame(general_frame, text="Клавиша записи", padding=10)
        hotkey_frame.pack(fill=tk.X, pady=(0, 10))

        self._vars["hotkey"] = tk.StringVar()
        self._vars["hotkey_raw"] = tk.StringVar()

        hotkey_display_frame = ttk.Frame(hotkey_frame)
        hotkey_display_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(hotkey_display_frame, text="Текущая:").pack(side=tk.LEFT)
        self._hotkey_label = ttk.Label(
            hotkey_display_frame,
            textvariable=self._vars["hotkey"],
            font=("Consolas", 11, "bold"),
            foreground="#0066cc",
        )
        self._hotkey_label.pack(side=tk.LEFT, padx=(10, 0))

        # Capture button
        self._capture_btn = ttk.Button(
            hotkey_frame,
            text="🎯 Нажмите для захвата клавиши",
            command=self._start_key_capture,
            width=35,
        )
        self._capture_btn.pack(pady=(0, 5))

        self._capture_status = ttk.Label(
            hotkey_frame,
            text="Клавиша будет подавлена во время записи",
            foreground="gray",
        )
        self._capture_status.pack()

        # Quick select
        preset_frame = ttk.Frame(hotkey_frame)
        preset_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Label(preset_frame, text="Быстрый выбор:").pack(anchor=tk.W)
        preset_btns_frame = ttk.Frame(preset_frame)
        preset_btns_frame.pack(fill=tk.X, pady=(5, 0))

        presets = [
            ("Numpad .", "num_decimal"),
            ("Scroll Lock", "scroll_lock"),
            ("Pause", "pause"),
            ("Insert", "insert"),
        ]
        for i, (name, key) in enumerate(presets):
            btn = ttk.Button(
                preset_btns_frame,
                text=name,
                command=lambda k=key, n=name: self._set_hotkey(k, n),
                width=12,
            )
            btn.grid(row=i // 2, column=i % 2, padx=2, pady=2)

        # Behavior
        behavior_frame = ttk.LabelFrame(general_frame, text="Поведение", padding=10)
        behavior_frame.pack(fill=tk.X, pady=(0, 10))

        self._vars["auto_paste"] = tk.BooleanVar()
        ttk.Checkbutton(
            behavior_frame,
            text="Автоматически вставлять текст (Ctrl+V)",
            variable=self._vars["auto_paste"],
        ).pack(anchor=tk.W)

        self._vars["auto_copy"] = tk.BooleanVar()
        ttk.Checkbutton(
            behavior_frame,
            text="Копировать в буфер обмена",
            variable=self._vars["auto_copy"],
        ).pack(anchor=tk.W)

        self._vars["show_overlay"] = tk.BooleanVar()
        ttk.Checkbutton(
            behavior_frame,
            text="Показывать индикатор на экране",
            variable=self._vars["show_overlay"],
        ).pack(anchor=tk.W)

        # === Tab 2: Whisper ===
        whisper_frame = ttk.Frame(notebook, padding=10)
        notebook.add(whisper_frame, text="Whisper")

        model_frame = ttk.LabelFrame(whisper_frame, text="Модель", padding=10)
        model_frame.pack(fill=tk.X, pady=(0, 10))

        self._vars["whisper_model"] = tk.StringVar()
        models = [
            ("tiny", "Tiny - быстрая, низкое качество"),
            ("base", "Base - быстрая, среднее качество"),
            ("small", "Small - баланс (рекомендуется)"),
            ("medium", "Medium - медленная, высокое качество"),
        ]

        for model_id, description in models:
            ttk.Radiobutton(
                model_frame,
                text=description,
                variable=self._vars["whisper_model"],
                value=model_id,
            ).pack(anchor=tk.W, pady=2)

        lang_frame = ttk.LabelFrame(whisper_frame, text="Язык", padding=10)
        lang_frame.pack(fill=tk.X, pady=(0, 10))

        self._vars["whisper_language"] = tk.StringVar()
        languages = [
            ("ru", "Русский"),
            ("en", "English"),
            ("uk", "Українська"),
            ("de", "Deutsch"),
            ("auto", "Авто"),
        ]

        lang_combo_frame = ttk.Frame(lang_frame)
        lang_combo_frame.pack(anchor=tk.W)

        ttk.Label(lang_combo_frame, text="Язык:").pack(side=tk.LEFT)
        lang_values = [f"{name} ({code})" for code, name in languages]
        self._lang_map = {f"{name} ({code})": code for code, name in languages}
        self._lang_reverse = {code: f"{name} ({code})" for code, name in languages}

        lang_combo = ttk.Combobox(
            lang_combo_frame,
            textvariable=self._vars["whisper_language"],
            values=lang_values,
            state="readonly",
            width=20,
        )
        lang_combo.pack(side=tk.LEFT, padx=(10, 0))

        device_frame = ttk.LabelFrame(whisper_frame, text="Устройство", padding=10)
        device_frame.pack(fill=tk.X)

        self._vars["whisper_device"] = tk.StringVar()
        ttk.Radiobutton(
            device_frame,
            text="CPU",
            variable=self._vars["whisper_device"],
            value="cpu",
        ).pack(anchor=tk.W)
        ttk.Radiobutton(
            device_frame,
            text="CUDA (NVIDIA GPU)",
            variable=self._vars["whisper_device"],
            value="cuda",
        ).pack(anchor=tk.W)

        # === Tab 3: History ===
        history_frame = ttk.Frame(notebook, padding=10)
        notebook.add(history_frame, text="История")

        hist_frame = ttk.LabelFrame(history_frame, text="Настройки", padding=10)
        hist_frame.pack(fill=tk.X)

        max_frame = ttk.Frame(hist_frame)
        max_frame.pack(anchor=tk.W)

        ttk.Label(max_frame, text="Максимум записей:").pack(side=tk.LEFT)
        self._vars["max_history"] = tk.StringVar()
        ttk.Spinbox(
            max_frame,
            textvariable=self._vars["max_history"],
            from_=10,
            to=1000,
            width=10,
        ).pack(side=tk.LEFT, padx=(10, 0))

        # Buttons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(15, 0))

        ttk.Button(
            btn_frame,
            text="Сохранить",
            command=self._save,
            width=15,
        ).pack(side=tk.RIGHT, padx=(5, 0))

        ttk.Button(
            btn_frame,
            text="Отмена",
            command=self._close,
            width=15,
        ).pack(side=tk.RIGHT)

    def _set_hotkey(self, key_code: str, display_name: str) -> None:
        """Set hotkey from preset."""
        self._vars["hotkey"].set(display_name)
        self._vars["hotkey_raw"].set(key_code)
        self._capture_status.config(text=f"✓ Установлено: {display_name}", foreground="green")

    def _start_key_capture(self) -> None:
        """Start capturing key press."""
        if self._capturing_key:
            return

        self._capturing_key = True
        self._capture_btn.config(text="⏳ Нажмите любую клавишу...")
        self._capture_status.config(text="Ожидание...", foreground="orange")

        def on_key(event):
            if event.event_type != "down":
                return

            # Get key info
            scan_code = event.scan_code
            name = event.name or f"Key {scan_code}"

            # Create display name and raw code
            display_name = name.title()

            # Map scan codes to our format
            scan_to_code = {
                83: "num_decimal",   # Numpad .
                82: "num_insert",    # Numpad 0 / Insert
                79: "num_1",
                80: "num_2",
                81: "num_3",
                75: "num_4",
                76: "num_5",
                77: "num_6",
                71: "num_7",
                72: "num_8",
                73: "num_9",
                53: "num_divide",
                55: "num_multiply",
                74: "num_subtract",
                78: "num_add",
                69: "pause",
                70: "scroll_lock",
            }

            if scan_code in scan_to_code:
                key_code = scan_to_code[scan_code]
            else:
                key_code = f"scan_{scan_code}"

            # Better display names
            display_names = {
                "num_decimal": "Numpad .",
                "num_insert": "Numpad 0/Ins",
                "num_1": "Numpad 1",
                "num_2": "Numpad 2",
                "num_3": "Numpad 3",
                "num_4": "Numpad 4",
                "num_5": "Numpad 5",
                "num_6": "Numpad 6",
                "num_7": "Numpad 7",
                "num_8": "Numpad 8",
                "num_9": "Numpad 9",
                "pause": "Pause",
                "scroll_lock": "Scroll Lock",
            }

            if key_code in display_names:
                display_name = display_names[key_code]
            else:
                display_name = f"{name} (scan:{scan_code})"

            # Update UI in main thread
            self._window.after(0, lambda: self._finish_capture(display_name, key_code))

            # Stop capturing
            kb.unhook(self._capture_hook)
            self._capture_hook = None
            return False

        self._capture_hook = kb.hook(on_key, suppress=True)

    def _finish_capture(self, display_name: str, key_code: str) -> None:
        """Finish key capture."""
        self._capturing_key = False
        self._capture_btn.config(text="🎯 Нажмите для захвата клавиши")
        self._vars["hotkey"].set(display_name)
        self._vars["hotkey_raw"].set(key_code)
        self._capture_status.config(text=f"✓ Захвачено: {display_name}", foreground="green")

    def _load_settings(self) -> None:
        """Load current settings into form."""
        settings = storage.get_all_settings()

        hotkey = settings.get("hotkey", "num_decimal")
        hotkey_display = AVAILABLE_HOTKEYS.get(hotkey, hotkey)
        self._vars["hotkey"].set(hotkey_display)
        self._vars["hotkey_raw"].set(hotkey)

        self._vars["auto_paste"].set(settings.get("auto_paste", True))
        self._vars["auto_copy"].set(settings.get("auto_copy", True))
        self._vars["show_overlay"].set(settings.get("show_overlay", True))

        self._vars["whisper_model"].set(settings.get("whisper_model", "small"))
        self._vars["whisper_device"].set(settings.get("whisper_device", "cpu"))

        lang_code = settings.get("whisper_language", "ru")
        lang_display = self._lang_reverse.get(lang_code, "Русский (ru)")
        self._vars["whisper_language"].set(lang_display)

        self._vars["max_history"].set(str(settings.get("max_history", 100)))

    def _save(self) -> None:
        """Save settings."""
        hotkey = self._vars["hotkey_raw"].get() or "num_decimal"

        lang_display = self._vars["whisper_language"].get()
        lang_code = self._lang_map.get(lang_display, "ru")

        settings = {
            "hotkey": hotkey,
            "auto_paste": self._vars["auto_paste"].get(),
            "auto_copy": self._vars["auto_copy"].get(),
            "show_overlay": self._vars["show_overlay"].get(),
            "whisper_model": self._vars["whisper_model"].get(),
            "whisper_device": self._vars["whisper_device"].get(),
            "whisper_language": lang_code,
            "max_history": int(self._vars["max_history"].get()),
        }

        storage.update_settings(settings)

        if self._on_save:
            self._on_save(settings)

        messagebox.showinfo(
            "Настройки",
            "Настройки сохранены!\n\nИзменения клавиши применены сразу.\nИзменения модели — после перезапуска.",
            parent=self._window,
        )

        self._close()

    def _close(self) -> None:
        """Close the window."""
        if self._capture_hook:
            try:
                kb.unhook(self._capture_hook)
            except:
                pass
        if self._window:
            self._window.destroy()
            self._window = None
        if self._on_close:
            self._on_close()
