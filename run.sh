#!/bin/bash
# VoiceType launcher for Linux/WSL

cd "$(dirname "$0")"

# Create venv if not exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    echo "Installing dependencies..."
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# Fix XAUTHORITY for desktop launcher (python-xlib needs hostname match)
XAUTH_SOURCE="${XAUTHORITY:-$(ls /tmp/xauth_* 2>/dev/null | head -1)}"
if [ -n "$XAUTH_SOURCE" ]; then
    COOKIE=$(xauth -f "$XAUTH_SOURCE" list 2>/dev/null | awk '{print $NF}' | head -1)
    if [ -n "$COOKIE" ]; then
        MYHOSTNAME=$(python3 -c "import socket; print(socket.gethostname())" 2>/dev/null)
        xauth -f ~/.Xauthority merge "$XAUTH_SOURCE" 2>/dev/null
        xauth -f ~/.Xauthority add "${MYHOSTNAME}/unix:0" MIT-MAGIC-COOKIE-1 "$COOKIE" 2>/dev/null
    fi
fi
export XAUTHORITY=~/.Xauthority

# Use cached model, skip network checks
export HF_HUB_OFFLINE=1

# Use AppIndicator backend for pystray (native KDE/GNOME tray support)
export PYSTRAY_BACKEND=appindicator

# Run VoiceType
echo "Starting VoiceType..."
python -m src.main
