#!/usr/bin/env bash
# Atalho SSH. Executar na conta pessoal do Acer.
set -euo pipefail
conta=adega-kiosk
casa=$(getent passwd "$conta" | cut -d: -f6)
projeto="$casa/.local/share/camoes/projeto"
if (( $# > 1 )); then echo 'Usa apenas uma opção.' >&2; exit 2; fi
case "${1:-atualizar}" in
    atualizar|ver|voltar)
        exec sudo -Hu "$conta" python3 -I -B "$projeto/scripts/update.py" "${1:-atualizar}" ;;
    testar)
        exec sudo -Hu "$conta" env XDG_RUNTIME_DIR="/run/user/$(id -u "$conta")" python3 -I -B "$projeto/scripts/cinematic.py" --self-test ;;
    jogos)
        exec sudo -Hu "$conta" "$casa/.local/bin/camoes-sala" --games ;;
    *) echo 'Opções disponíveis — atualizar, ver, voltar, testar, jogos' >&2; exit 2 ;;
esac
