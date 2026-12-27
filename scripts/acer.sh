#!/usr/bin/env bash
# Atalho SSH. Executar na conta pessoal do Acer.
set -euo pipefail
conta=adega-kiosk
casa=$(getent passwd "$conta" | cut -d: -f6)
projeto="$casa/.local/share/camoes/projeto"
if (( $# > 1 )); then echo 'Usa apenas uma opção.' >&2; exit 2; fi
case "${1:-atualizar}" in
    atualizar|ver|voltar)
        exec sudo -Hu "$conta" bash -c '
            set -euo pipefail
            cd "$HOME/.local/share/camoes/projeto"
            if [[ -f scripts/update.py ]]; then
                exec python3 -I -B scripts/update.py "$1"
            fi
            # Primeira migração das versões antigas com checkout destacado.
            [[ "$1" != voltar ]] || { echo "Ainda não existe uma reserva."; exit 1; }
            [[ $(git remote get-url origin) == https://github.com/imperador1k/Cam-es-AI.git ]] || exit 1
            git fetch --quiet --no-tags origin refs/heads/main
            git show 32273d33c9fa1ef17ec238111801434abd8d367f:scripts/update.py | python3 -I -B - "$1"
        ' camoes "${1:-atualizar}" ;;
    testar)
        exec sudo -Hu "$conta" env XDG_RUNTIME_DIR="/run/user/$(id -u "$conta")" python3 -I -B "$projeto/scripts/cinematic.py" --self-test ;;
    jogos)
        exec sudo -Hu "$conta" "$casa/.local/bin/camoes-sala" --games ;;
    *) echo 'Opções disponíveis — atualizar, ver, voltar, testar, jogos' >&2; exit 2 ;;
esac
