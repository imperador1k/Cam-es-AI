#!/usr/bin/env bash
# Executar com uma cópia local de confiança do ADEGA-OS.
set -eu
project=$(cd "$(dirname "$0")/.." && pwd)
cd "${1:?Indica a raiz do ADEGA-OS}"
test -f launcher.py
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export HOME="$work" XDG_RUNTIME_DIR="$work" XDG_CACHE_HOME="$work/cache" XDG_CONFIG_HOME="$work/config"
export GDK_BACKEND=x11 NO_AT_BRIDGE=1 PYTHONDONTWRITEBYTECODE=1
unset XAUTHORITY DBUS_SESSION_BUS_ADDRESS
python3 "$project/scripts/install.py"
xvfb-run -a -s "-screen 0 ${SIZE:-1280x720}x24 -nolisten tcp" dbus-run-session -- bash -ec '
xfwm4 --compositor=off &
wm=$!
trap "kill $wm 2>/dev/null || true" EXIT
for i in {1..50}; do
    if wmctrl -m >/dev/null 2>&1 && wmctrl -l >/dev/null 2>&1; then break; fi
    sleep 0.1
done
wmctrl -m
ADEGA_TEST_XVFB=1 /usr/bin/python3 "$1"
' test "$project/integrations/gtk_trial.py"
