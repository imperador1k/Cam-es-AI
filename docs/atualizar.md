# Atualizar o Camões no Acer

[Início](../README.md) / [Diagnóstico do Acer](acer.md)

## Instalar o atalho uma vez

Para a instalação existente em `~adega-kiosk/.local/share/camoes/projeto`, executa na conta SSH pessoal. O atalho usa sudo apenas para passar à conta do quiosque. O instalador reconhece o atalho original da Alpha 12 e recusa substituir ficheiros diferentes. Se já tens esse atalho e só queres atualizar o painel, basta executar `~/camoes`. Para acrescentar os novos comandos SSH, instala o atalho desta versão uma vez.

```bash
ficheiro=$(mktemp) &&
curl -fsSL https://raw.githubusercontent.com/imperador1k/Cam-es-AI/main/scripts/acer.sh -o "$ficheiro" &&
bash "$ficheiro" instalar
```

| Comando | Resultado |
|---|---|
| `~/camoes` | Instala o painel da versão mais recente de main |
| `~/camoes ver` | Compara a revisão instalada, a reserva e o GitHub |
| `~/camoes voltar` | Repõe o último executável guardado, mesmo sem Internet |
| `~/camoes testar` | Consulta o estado e testa o Whisper instalado com áudio sintético, sem captação nem reprodução |
| `~/camoes estado` | Consulta o estado sem abrir janelas nem captar áudio |
| `~/camoes guia` | Mostra exemplos na televisão durante dez segundos |
| `~/camoes microfone` | Abre o microfone por sete segundos para o ensaio de voz na sala |
| `~/camoes jogos` | Lista os títulos encontrados na conta do quiosque |

O atualizador verifica a origem Git e exige uma atualização em linha direta e uma cópia de trabalho limpa. Prepara o painel numa pasta temporária, testa o arranque sem janela, a importação da interface e um pedido de ajuda. Guarda uma cópia do executável existente antes da substituição atómica. Se a atualização falhar, lê a mensagem antes de repetir. Não apagues alterações locais para forçar a operação.

Fecha e reabre o painel para carregar a nova versão. O atalho não reinicia o ADEGA nem altera o seu catálogo. A reposição afeta apenas `camoes-sala`. A cópia Git, os testes e o atualizador continuam na versão mais recente. O comando de jogos requer um painel da Alpha 12 ou posterior. As instalações opcionais de [Piper](piper.md), Whisper e Vosk são independentes. As preferências e os modelos ficam fora da substituição. Não há atualização automática nem instalação de pacotes do sistema.

## Cartão da Alpha 14

Executa `~/camoes` e depois `~/camoes testar`. O diagnóstico lê os ficheiros da versão ativa sem iniciar o lançador.

- **Compatível, ainda sem cartão** indica que o menu continua na versão Cinematic de referência. Podes usar `~/camoes guia` enquanto aguardas a atualização do ADEGA.
- **Cartão CAMÕES integrado em Ouvir** indica que o catálogo e o ícone coincidem com a integração. Se o painel estiver indisponível, confirma a instalação na conta do quiosque.
- **Versão por confirmar** indica ficheiros diferentes ou inacessíveis. O autoteste do Whisper continua independente. Não alteres a pasta da versão ativa.

## Consultas da Alpha 13

No painel pessoal, escolhe **Estado** ou diz «Comandos de estado». Podes perguntar «O que está a tocar no Spotify?», «Qual é o volume atual?», «Quanta bateria tenho?» ou «Mostra o uso do processador». Na página Sistema também podes consultar RAM, temperatura e disco. O painel partilhado e os pedidos compostos ficam em simulação. O IP não é consultado.

O relatório SSH omite título e artista. O painel pessoal pode apresentar e ler esses dados, se o Spotify os publicar por MPRIS. Para a consulta não iniciar o leitor, o Camões usa `busctl --auto-start=no`. Se apenas conseguir confirmar a instalação por Flatpak ou pelo executável, deixa a reprodução por confirmar. A leitura de volume usa a saída predefinida do WirePlumber. A RAM é a disponível em Linux, o espaço livre corresponde ao sistema de ficheiros da conta, o uso do processador é uma amostra breve e a temperatura é o valor mais alto entre os sensores de CPU reconhecidos.

Os atalhos `guia` e `microfone` usam o gestor systemd da conta do quiosque. Requerem a sessão gráfica ativa e o respetivo ambiente X11 no gestor. Usa `microfone` só quando estiveres na sala. Ao aparecer «Fala agora», diz «Lista de comandos». Se o guia surgir por falha de interpretação, a mensagem distingue essa situação de um pedido reconhecido. [Como interpretar as leituras](acer.md#4-isolar-falhas-de-voz).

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
