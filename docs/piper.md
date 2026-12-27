# Voz portuguesa no Acer

[Início](../README.md) / [Sala](sala.md) / Voz portuguesa

A Alpha 11 lê as respostas em português europeu com a voz [Tugão Medium](https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_PT/tug%C3%A3o/medium). O Piper transforma texto em áudio. O Whisper trata a entrada do microfone. Podes testar as duas partes separadamente.

## Instalar e testar em silêncio

Na conta do quiosque, na raiz do Camões, com Python 3.10+ e suporte para ambientes virtuais, executa estes comandos.

```bash
python3 -I -B scripts/piper_pt.py --install
python3 -I -B scripts/piper_pt.py --profile calma
python3 -I -B scripts/install.py
```

O primeiro comando requer Internet. Instala `piper-tts==1.9.2` num ambiente virtual dedicado em `~/.local/share/camoes/piper/venv` e verifica o SHA-256 do modelo e da configuração. A pasta completa ocupou cerca de 397 MiB no ensaio, além da cache do instalador. Se o modelo já existir com conteúdo diferente, a verificação interrompe a instalação. O último comando atualiza o executável pessoal e preserva o modelo Whisper instalado.

Sem `--play`, o ensaio gera áudio em memória e mostra a duração. Não abre o microfone, o ecrã nem as colunas. Para repetir offline, omite `--install`. Para testar a entrada separadamente, usa o [autoteste do Whisper](acer.md#4-isolar-falhas-de-voz).

## Ouvir e escolher

Na sessão de áudio do ADEGA, experimenta uma opção de cada vez. A reprodução usa `paplay` quando disponível ou `aplay` em alternativa.

```bash
python3 -I -B scripts/piper_pt.py --profile normal --play
python3 -I -B scripts/piper_pt.py --profile calma --play
```

| Opção no painel | Leitura |
|---|---|
| Sem opções de leitura | Desligada |
| `--speak` ou `--reader espeak` | eSpeak NG |
| `--reader normal` | Piper com duração normal |
| `--reader calma` | Piper com fator de duração 1,12 e menos variação |

Na sessão gráfica, abre o painel partilhado com a leitura escolhida. O modo partilhado mantém o microfone e a memória pessoal desligados.

```bash
~/.local/bin/camoes-sala --shared --reader calma
```

O perfil vale apenas para esta execução. O cartão do ADEGA continua silencioso por defeito. No painel pessoal, o botão Falar interrompe a leitura antes de iniciar a captação. A chamada por voz espera pelo fim da reprodução. Cada resposta inicia um processo local do Piper, pelo que a latência inclui o carregamento do modelo. Se a leitura falhar, o painel continua a apresentar o texto.
