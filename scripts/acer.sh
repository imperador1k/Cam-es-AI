#!/usr/bin/env bash
# Atalho SSH. Executar na conta pessoal do Acer.
set -euo pipefail
if [[ ${1:-} == instalar && $# == 1 ]]; then
    destino="$HOME/camoes"
    if [[ -L "$destino" || ( -e "$destino" && ! -f "$destino" ) ]]; then
        echo 'Destino ocupado. Mantive o ficheiro atual.' >&2
        exit 1
    fi
    if [[ -f "$destino" ]] && ! cmp -s "$0" "$destino"; then
        anterior=$(sha256sum < "$destino" | cut -d" " -f1)
        if [[ "$anterior" != 2551ee116184f6c4451d222303ae2c04c18ea8ac097a7762eff51db12abc944b && "$anterior" != bfc919c6b47104bed917501bdf982a61ca99bb194ce3b096859e8272c184a89a && "$anterior" != ff5acd15c116827f4515f7a98f5ee7a5b1ac85cd1dabbd00551125445cfd502b && "$anterior" != 68f0151478c95fa5d5e4cf4ceaf33405bef0f87008311bd1a78868aaac9ff32a && "$anterior" != bc61dd829f357b93219832109782df1aec46915b046ea3dc5d4b77f867f97e53 && "$anterior" != 7100945e9dd6144c790da555bf6f5d6f5365f5231c5fe86f6aed72d3d7f33da9 && "$anterior" != 2657d2a7bfbe6c6d241f822801b4964be17ccd09d8e642f952ccbe3793252785 && "$anterior" != c2af74706d29eb34af7b206e15f73d366049925558ba606edd4f4f4a68824847 && "$anterior" != 72f942ef6c46aa2114fb0537f2eb0fce5581f6ce68cb854fdfb537ff978967b3 ]]; then
            echo 'Já existe um ficheiro diferente em ~/camoes. Não foi substituído.' >&2
            exit 1
        fi
    fi
    temporario=$(mktemp "$HOME/.camoes.XXXXXXXX")
    install -m 700 "$0" "$temporario"
    mv -T "$temporario" "$destino"
    exec "$destino" atualizar
fi
conta=adega-kiosk
casa=$(getent passwd "$conta" | cut -d: -f6)
projeto="$casa/.local/share/camoes/projeto"
if (( $# > 1 )); then echo 'Usa apenas uma opção.' >&2; exit 2; fi
case "${1:-atualizar}" in
    atualizar|ver|voltar)
        exec sudo -Hu "$conta" bash -c '
            set -euo pipefail
            pasta="$HOME/.local/share/camoes/projeto"
            if [[ "$1" == atualizar && ! -e "$pasta" && ! -L "$pasta" ]]; then
                umask 077
                git clone --quiet --single-branch --branch main https://github.com/imperador1k/Cam-es-AI.git "$pasta"
            fi
            cd "$pasta"
            if [[ -f scripts/update.py ]]; then
                exec python3 -I -B scripts/update.py "$1"
            fi
            # Primeira migração das versões antigas com checkout destacado.
            [[ "$1" != voltar ]] || { echo "Ainda não existe uma reserva."; exit 1; }
            [[ $(git remote get-url origin) == https://github.com/imperador1k/Cam-es-AI.git ]] || exit 1
            git fetch --quiet --no-tags origin refs/heads/main
            git show 32273d33c9fa1ef17ec238111801434abd8d367f:scripts/update.py | python3 -I -B - "$1"
        ' camoes "${1:-atualizar}" ;;
    modelo)
        exec sudo -Hu "$conta" python3 -I -B "$projeto/scripts/install.py" --model-only ;;
    testar)
        exec sudo -Hu "$conta" env XDG_RUNTIME_DIR="/run/user/$(id -u "$conta")" python3 -I -B "$projeto/scripts/cinematic.py" --self-test ;;
    tv|assistente|diagnostico)
        # O cliente que lê a senha corre na conta pessoal. Verificar antes de executar.
        cliente=$(mktemp "$HOME/.camoes-tv.XXXXXXXX")
        trap 'rm -f -- "$cliente"' EXIT
        sudo -Hu "$conta" git -C "$projeto" show cf94632f9eff866985539972fd6f95133656dcfb:scripts/tv_remote.py > "$cliente"
        digest=$(sha256sum < "$cliente" | cut -d" " -f1)
        if [[ "$digest" != 476279742747266a5a2c89885b332577d306fd7d1898e6d4703f201c5ddf0f61 ]]; then
            echo "Cliente de TV não verificado. Atualiza o Camões." >&2
            exit 1
        fi
        opcoes=()
        if [[ "$1" == diagnostico ]]; then opcoes=(--diagnostico); fi
        if [[ "$1" == assistente ]]; then opcoes=(--assistente); fi
        python3 -I -B "$cliente" "${opcoes[@]}" ;;
    inteligencia)
        exec sudo -Hu "$conta" python3 -I -B "$projeto/scripts/chat_model.py" ;;
    conversar|falar|chat)
        modo=--conversa
        if [[ "$1" == chat ]]; then modo=--chat; fi
        if [[ "$1" == falar ]]; then modo=--falar; fi
        uid=$(id -u "$conta")
        codigo=0
        sudo -Hu "$conta" env XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" "$casa/.local/bin/camoes-sala" "$modo" || codigo=$?
        if [[ "$codigo" == 42 ]]; then exec bash "$0" tv; fi
        exit "$codigo" ;;
    estado)
        uid=$(id -u "$conta")
        exec sudo -Hu "$conta" env XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" "$casa/.local/bin/camoes-sala" --status ;;
    microfone|acer|sala|guia)
        uid=$(id -u "$conta")
        if [[ "$1" == acer ]]; then
            tarefa=(python3 -I -B "$projeto/scripts/cinematic.py" --voice-test --device acer)
        elif [[ "$1" == sala ]]; then
            tarefa=("$casa/.local/bin/camoes-sala" --device acer)
        elif [[ "$1" == microfone ]]; then
            tarefa=(python3 -I -B "$projeto/scripts/cinematic.py" --voice-test)
        else
            tarefa=("$casa/.local/bin/camoes-sala" --overlay)
        fi
        exec sudo -Hu "$conta" env XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" systemd-run --user --quiet --collect --wait --pipe "${tarefa[@]}" ;;
    jogos)
        exec sudo -Hu "$conta" "$casa/.local/bin/camoes-sala" --games ;;
    *) echo 'Opções disponíveis — atualizar, ver, voltar, testar, estado, jogos, guia, microfone, acer, sala, conversar, falar, modelo, tv, inteligencia, chat, assistente, diagnostico' >&2; exit 2 ;;
esac
