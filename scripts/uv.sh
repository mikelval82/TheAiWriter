#!/bin/sh
# Run uv for the plugin even when the app was opened from the Dock or a menu and its PATH
# lacks the folder where uv lives (the usual case on macOS). Usage: sh scripts/uv.sh <uv args>
if command -v uv >/dev/null 2>&1; then
    exec uv "$@"
fi
for folder in "${UV_INSTALL_DIR:-}" "${XDG_BIN_HOME:-}" "$HOME/.local/bin" "$HOME/.cargo/bin" \
        /opt/homebrew/bin /usr/local/bin /home/linuxbrew/.linuxbrew/bin; do
    if [ -n "$folder" ] && [ -x "$folder/uv" ]; then
        exec "$folder/uv" "$@"
    fi
done
echo "TheAIWriter: no encuentro uv. Instálalo (https://docs.astral.sh/uv/) o, si ya lo tienes," \
    "comprueba en una terminal dónde está con «which uv» y vuelve a abrir la aplicación." >&2
exit 127
