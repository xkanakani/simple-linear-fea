#!/bin/sh
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
export PYTHONPATH="$SCRIPT_DIR${PYTHONPATH:+:$PYTHONPATH}"

PYTHON_BIN="/usr/bin/python3"
if [ -x /opt/homebrew/bin/python3 ] && /opt/homebrew/bin/python3 -c 'import tkinter' >/dev/null 2>&1; then
    PYTHON_BIN="/opt/homebrew/bin/python3"
elif [ -x /usr/local/bin/python3 ] && /usr/local/bin/python3 -c 'import tkinter' >/dev/null 2>&1; then
    PYTHON_BIN="/usr/local/bin/python3"
fi

exec "$PYTHON_BIN" "$SCRIPT_DIR/simple_linear_fea_ui.py"
