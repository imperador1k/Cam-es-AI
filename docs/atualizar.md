# Atualizar o Camões no Acer

[Início](../README.md) / [Diagnóstico do Acer](acer.md)

## Instalar o atalho uma vez

Para a instalação existente em `~adega-kiosk/.local/share/camoes/projeto`, executa na conta SSH pessoal. O atalho usa sudo apenas para passar à conta do quiosque. Se já existir um ficheiro chamado `~/camoes`, escolhe outro nome.

```bash
test ! -e ~/camoes && curl -fsSL https://raw.githubusercontent.com/imperador1k/Cam-es-AI/main/scripts/acer.sh -o ~/camoes && chmod 700 ~/camoes && ~/camoes
```

| Comando | Resultado |
|---|---|
| `~/camoes` | Instala o painel da versão mais recente de main |
| `~/camoes ver` | Compara a revisão instalada, a reserva e o GitHub |
| `~/camoes voltar` | Repõe o último executável guardado, mesmo sem Internet |
| `~/camoes testar` | Testa o Whisper instalado com áudio sintético, sem captação nem reprodução |
| `~/camoes jogos` | Lista os títulos encontrados na conta do quiosque |

O atualizador verifica a origem Git e exige uma atualização em linha direta e uma cópia de trabalho limpa. Prepara o painel numa pasta temporária, testa o arranque sem janela, a importação da interface e um pedido de ajuda. Guarda uma cópia do executável existente antes da substituição atómica. Se a atualização falhar, lê a mensagem antes de repetir. Não apagues alterações locais para forçar a operação.

Fecha e reabre o painel para carregar a nova versão. O atalho não reinicia o ADEGA nem altera o seu catálogo. A reposição afeta apenas `camoes-sala`. A cópia Git, os testes e o atualizador continuam na versão mais recente. O comando de jogos requer um painel da Alpha 12 ou posterior. As instalações opcionais de [Piper](piper.md), Whisper e Vosk são independentes. As preferências e os modelos ficam fora da substituição. Não há atualização automática nem instalação de pacotes do sistema.

## Biblioteca local

O painel pessoal apresenta três títulos de cada vez e permite avançar e recuar com os botões. Experimenta «Lista os jogos instalados» ou «Que jogos tenho para jogar com dois amigos?». O segundo pedido conta contigo e com os dois amigos. O modo partilhado continua em simulação. O inventário não lança jogos.

- Steam procura manifestos com o indicador de instalação e pasta presente, incluindo bibliotecas adicionais do ficheiro VDF.
- Lutris consulta os registos instalados em `pga.db` em modo de leitura.
- RetroArch consulta listas JSON em `playlists` e confirma a existência do ficheiro ou arquivo local.
- PS2 procura candidatos ISO, CHD e CSO em `/srv/adega/games/ps2/games` ou no diretório `games` de `ADEGA_PS2_ROOT`. Usa os campos `title` e `players` do JSON correspondente. A validação completa das imagens cabe ao ADEGA.

As listas podem incluir ferramentas Steam, entradas antigas ou duplicados entre plataformas. A pesquisa limita a quantidade de ficheiros e ignora metadados ilegíveis. Não garante que o jogo arranque. Uma biblioteca da conta pessoal poderá não estar acessível ao quiosque.

Para registar os lugares locais, usa `~/.config/camoes/jogadores.json` na conta do quiosque. Substitui estes exemplos pelos nomes exatos do inventário. Um inteiro representa o máximo a partir de um jogador. Um intervalo define os dois limites. Sem dados, o título aparece na lista geral e fica fora das recomendações por grupo.

```json
{
  "Steam/Exemplo": 4,
  "PS2/Exemplo": "2-4"
}
```
