# VoiceType

Голосовой ввод через клавиатуру. Зажми клавишу - говори - отпусти - текст вставляется.

## Как работает

1. Зажми **numpad Del** (точка на нумпаде)
2. Говори
3. Отпусти клавишу
4. Текст транскрибируется через Whisper и вставляется в активное поле

## Компоненты

| Модуль | Назначение |
|--------|------------|
| `keyboard_hook.py` | Глобальный перехват клавиши через pynput |
| `audio_recorder.py` | Запись с микрофона через sounddevice |
| `whisper_service.py` | Транскрипция через faster-whisper |
| `text_inserter.py` | Вставка через clipboard + Ctrl+V |
| `tray_icon.py` | Иконка в трее с индикацией состояния |
| `main.py` | Точка входа, связывает компоненты |

## Запуск

### Windows
```cmd
run.bat
```

### Linux
```bash
chmod +x run.sh
./run.sh
```

## Конфигурация (.env)

```env
WHISPER_MODEL=small      # tiny/base/small/medium
WHISPER_DEVICE=cpu       # cpu/cuda
WHISPER_LANGUAGE=ru      # Язык распознавания
```

## Индикация в трее

| Цвет | Состояние |
|------|-----------|
| Серый | Готов к работе |
| Красный | Идёт запись |
| Оранжевый | Транскрибируется |

## Зависимости

- Python 3.10+
- pynput (keyboard hooks)
- sounddevice + numpy (audio recording)
- faster-whisper (transcription)
- pyperclip (clipboard)
- pystray + Pillow (tray icon)
