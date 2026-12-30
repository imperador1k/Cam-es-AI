<div align="center">

# CAMÕES AI

**Um assistente local que interpreta pedidos em português europeu.**

![Python](https://img.shields.io/badge/Python-3.10%2B-326891?logo=python&logoColor=white)
![Idioma](https://img.shields.io/badge/idioma-pt--PT-19735c)
![Versão](https://img.shields.io/badge/0.8.0-alpha_27-c48227)
![Modo](https://img.shields.io/badge/TV-confirmação_manual-6553a3)

[Sala e voz](docs/sala.md) · [Começar](#começar) · [Ensinar](docs/learning.md) · [Exemplos](#exemplos) · [Arquitetura](docs/architecture.md) · [Experiências](training/README.md) · [Resultados](docs/evaluation.md)

</div>

> **«Ó Camões, abre o Spotify e depois baixa o volume em três pontos.»**

O CAMÕES divide o pedido em duas operações, identifica a aplicação e valida a variação do volume. Se uma das operações falhar a validação, rejeita o plano inteiro. Este pedido composto fica em simulação. O comando pessoal da TV permite abrir uma aplicação de cada vez com confirmação explícita.

O projeto nasceu para o [ADEGA OS](https://github.com/imperador1k/ADEGA-OS), um centro multimédia sobre Arch Linux. O equipamento de destino tem um Intel Core i3-6006U e 4 GB de RAM. A interpretação por regras funciona offline com a biblioteca padrão de Python. O laboratório de aprendizagem automática instala-se em separado.

## Alpha 27 · Testar o microfone pelo telemóvel

Dentro de `~/camoes assistente`, escreve `/testevoz` e diz **«Camões, lista de comandos»** junto ao Acer. O [diagnóstico de voz](docs/assistente.md#testar-a-voz) mede o sinal e verifica se o Whisper reconheceu o nome e o pedido. O áudio fica apenas em memória. O teste nunca executa pedidos.

## Alpha 26 · Chamar pelo nome

Abre `~/camoes assistente`, escreve `/escuta` e diz **«Camões, lista de comandos»** numa só frase. A escuta é local, experimental e desligada por defeito. [Usar o microfone e parar a escuta](docs/assistente.md#voz)

## Alpha 25 · «Abre esse»

Depois de escolheres um jogo ou receberes uma sugestão, diz **«abre esse»**. O lançamento individual de jogos Steam exige as extensões de servidor e TV em teste. Com o ADEGA atual podes pedir **«abre o lançador»** e escolher o jogo manualmente. [Requisitos e confirmação](docs/assistente.md#abrir-o-jogo-escolhido)

## Alpha 24 · Perguntar por um jogo

Diz **«Temos o BombSquad?»** e depois **«Dá para dois?»**. Também podes perguntar **«E o segundo?»** ao consultar uma página de jogos. O assistente usa os dados da biblioteca local e avisa quando falta informação. [Ver exemplos](docs/assistente.md#perguntar-por-um-jogo)

## Alpha 23 · Conversar sobre os jogos do Acer

Experimenta **«Quantos jogos temos disponíveis?»**, **«Quais são?»** e **«Mais»**. O assistente consulta a biblioteca local, conta as entradas por plataforma e guarda a posição na lista durante a conversa. [Explorar os jogos](docs/assistente.md#explorar-os-jogos)

## Alpha 22 · Escolher em português

Diz **«Camões, apetece-me ver um vídeo»** e escolhe **«a segunda»** para propor a RTP Play. Também podes dizer **«quero ouvir música»** ou **«bora jogar»**. O menu funciona sem o modelo de conversa. [Experimentar no assistente](docs/assistente.md)

## Alpha 21 · Ligação segura ao ADEGA

Se o Acer indicar uma falha TLS, [atualiza o atalho](docs/atualizar.md) e executa `~/camoes diagnostico && ~/camoes assistente`. A versão 21 reconhece certificados antigos do ADEGA e indica o código de verificação em caso de falha. [Guia de ligação](docs/televisao.md)

## Alpha 20 · O que aconteceu na TV?

[Atualiza o atalho](docs/atualizar.md) e executa `~/camoes diagnostico` por SSH. Podes verificar a ligação ao ADEGA, a sessão gráfica, o Firefox e o volume sem abrir aplicações. Ao confirmares **«Abre o YouTube»**, o Camões indica se apareceu uma nova janela do Firefox. [Como interpretar o resultado](docs/televisao.md)

## Alpha 19 · Conversa e preferências da sessão

Experimenta **«Olá»**, **«Não quero música»** e **«O que posso fazer agora?»**. O Camões deixa a música fora das sugestões de atividades até limpares a conversa com `/limpar` ou saíres. Os comandos explícitos continuam disponíveis. [Guia do assistente](docs/assistente.md)

## Alpha 17 · Conversar e controlar o ADEGA

**[Instala o novo atalho SSH](docs/atualizar.md)**, executa `~/camoes inteligencia` e entra em [`~/camoes assistente`](docs/assistente.md).

> **Tu** — Apetece-me ver uns vídeos de gatos.
>
> **Camões** — Posso sugerir o YouTube para veres vídeos. A pesquisa fica por tua conta.

Escreve **youtube** para confirmar ou prime Enter para cancelar. A conversa continua depois do pedido. Podes também perguntar pela RAM, pedir uma sugestão de jogo ou usar `/voz` para falar junto do Acer. A confirmação de ações fica no telemóvel.

## Alpha 16 · O que posso fazer agora?

Pergunta **«Consegues dizer-me o que posso fazer agora?»**. Escolhe vídeo, música, jogos ou uma consulta do Acer. Podes responder «jogar» ou escolher um número.

| No terminal SSH | Para quê |
|---|---|
| [`~/camoes tv`](docs/televisao.md) | Escreve «abre o YouTube», entra no ADEGA e confirma a abertura na televisão |
| [`~/camoes conversar`](docs/atualizar.md) | Consulta o computador e explora sugestões sem instalar um modelo de chat |
| [`~/camoes chat`](docs/chat.md) | Experimenta conversa livre com o Qwen3 local e memória curta |

**[Instala o novo atalho uma vez](docs/atualizar.md)** para teres os três modos. A voz, o painel e o chat não enviam ações. O controlo real é manual e exige uma conta ADEGA autorizada.

## Alpha 15 · Conversa pelo telemóvel

[Instala o atalho SSH](docs/atualizar.md) e usa **`~/camoes conversar`** para escrever ou **`~/camoes falar`** para ouvir respostas nas colunas do Acer. Cada pressão em Enter com a linha vazia no modo falado inicia uma captação curta no Acer.

| Pede | O que acontece |
|---|---|
| «Abre o spotifi» | O guia sugere a frase correta. Escolhe «1» para simular. |
| «Sugere um jogo para dois» → «Outro» → «E para três?» | Filtra a biblioteca por número de jogadores e evita repetir jogos do mesmo grupo. |
| «Mostra a RAM» | Consulta a memória disponível no computador. |
| «Define o habitual» | Pergunta a aplicação e o volume. A gravação exige confirmação manual. |

O modo pessoal usa regras e sugestões locais. O classificador experimental do Kaggle continua separado. O microfone do telemóvel não é utilizado.

## Alpha 14 · Camões na televisão

Em **Ouvir → CAMÕES**, usa as setas e OK para explorar os comandos. O botão **← ADEGA** devolve o foco ao cartão. Este [painel partilhado](docs/adega-painel.png) simula os pedidos e mantém o microfone desligado.

![Menu Ouvir com o cartão Camões selecionado em Xvfb](docs/adega-camoes.png)

A imagem mostra uma sessão virtual. A [integração da TV](https://github.com/imperador1k/ADEGA-OS/tree/feature/camoes-alpha14) aguarda distribuição pelo ADEGA. [Atualizar o painel por SSH](docs/atualizar.md) é independente dessa distribuição.

## Alpha 13 · Estado do Acer e do Spotify

No painel pessoal, diz «Comandos de estado» para consultar a bateria, o uso do processador, a RAM, o volume e o Spotify. O relatório SSH omite o título e o artista. [Atualizar e testar à distância](docs/atualizar.md) · [Guia de comandos](docs/comandos.html)

## Alpha 12 · Atualizar por SSH e consultar jogos

Depois de [instalar o atalho](docs/atualizar.md), usa `~/camoes` para atualizar, `~/camoes voltar` para repor o painel anterior e `~/camoes jogos` para consultar a biblioteca da conta do quiosque. O painel pessoal responde a «Que jogos tenho para jogar com dois amigos?» quando existem dados para três jogadores.

## Alpha 11 · O Camões lê as respostas

Escolhe a voz portuguesa do Piper com ritmo normal ou mais calmo. [Instalação e teste silencioso](docs/piper.md) · [Diagnóstico do microfone](docs/acer.md#4-isolar-falhas-de-voz)

## Alpha 10 · Primeiro ensaio no Acer

[Autoteste de voz sem microfone](docs/acer.md#4-isolar-falhas-de-voz) · Verifica o modelo Whisper e a interpretação de «Lista de comandos» à distância.

[Diagnóstico por SSH e guia na televisão](docs/acer.md) · O guia mostra três exemplos durante dez segundos. O arranque com a sessão ADEGA é opcional e o microfone fica desligado no guia.

## Alpha 9 · Confirmar o que importa

**«Põe o volume nos vinte e tal.»** O CAMÕES pede a percentagem exata. Podes responder «vinte e sete» ou escolher uma das sugestões.

No painel pessoal ligado a uma sessão autorizada do ADEGA, os pedidos de som e reprodução podem mostrar botões manuais durante 15 segundos. O painel autónomo continua em simulação. [Condições de integração](docs/architecture.md#botões-manuais-do-adega).

![Botões manuais de volume no painel com uma sessão de teste](docs/controlos.png)

No ensaio de sala com 32 frases sintéticas, o classificador local acertou 26 e o do Kaggle acertou 24. Ambos continuam experimentais. [Comparação](docs/evaluation.md#alpha-9--kaggle-rápido) · [Notebook rápido](notebooks/CAMOES_KAGGLE_RAPIDO.ipynb) · [Verificar o ZIP](training/README.md#verificar-o-zip-rápido)

## Pedidos em português corrente

| Tu | O CAMÕES simula |
|---|---|
| Somos quatro, o que podemos jogar? | Listar jogos para quatro jogadores |
| E para duas pessoas? | Repetir a pesquisa para duas pessoas |
| Põe o volume a metade | Definir o volume para 50% |
| Baixa mais dois | Reduzir dois pontos |
| Afinal nos vinte e cinco | Definir o volume para 25% |

O contexto de jogos ou volume vale para a resposta seguinte durante 60 segundos. Outro assunto ou «cancela» interrompe a sequência. «Mais dois» aumenta o volume em dois pontos. Para o reduzir outra vez, diz «baixa mais dois».

Nos testes históricos, a gramática passou de 66 para 155 pedidos simulados com a etiqueta correta em 250. As 100 frases negativas continuaram a ser recusadas. [Consultar os testes de texto e as limitações](docs/evaluation.md#alpha-8--português-de-sala).

## Preparar a sala

Na raiz do projeto, em Linux com Python 3.10+ e Tk, instala o painel na tua conta e abre-o.

```bash
python3 scripts/install.py
~/.local/bin/camoes-sala
```

Em **Testar voz**, o painel apresenta cinco frases e mede os pedidos entendidos e o tempo de resposta. A voz exige a [configuração de áudio](docs/sala.md#instalar-e-testar-no-acer). As alterações para o Android e o lançador ficam em [integrações](integrations/README.md).

[![Ensaio guiado no painel da televisão](docs/teste-voz.png)](docs/sala.md#instalar-e-testar-no-acer)

### Chamar sem botão

Com a [escuta opcional](docs/sala.md#chamar-sem-botão) ativa, diz **«Ó Camões»**, espera por **Fala agora** e pede **«Lista de comandos»**. O reconhecimento ocorre no computador. Podes pausar a escuta no painel. O modo autónomo continua em simulação.

### Usar na televisão

**«Camões, dá-me a lista de comandos.»** O painel mostra oito categorias. Se o pedido falhar, apresenta sugestões que podes escolher com o comando. Para ensinar uma expressão usa **Corrigir**. Para guardar uma aplicação e um volume escolhe **Define o habitual**.

[![Painel de simulação do CAMÕES na televisão](docs/escuta.png)](docs/sala.md)

Depois da instalação, abre o painel com `camoes --tv`. O modo de voz por botão é opcional e experimental. No ensaio sintético, **«Ajuda»** foi o pedido mais fiável nos dois modelos. O painel também funciona só com as setas e OK.

[Configurar a sala e o microfone](docs/sala.md) · [Guia HTML para o telemóvel](docs/comandos.html) · [Medições de voz](docs/evaluation.md#voz-na-alpha-7)

## Começar

Com Python 3.10 ou superior, na raiz do projeto, em Linux ou macOS, basta executar o seguinte comando.

```bash
PYTHONPATH=src python3 -m camoes "Abre o Spotify e depois baixa o volume em três pontos"
```

<details open>
<summary><strong>Plano devolvido em simulação</strong></summary>

```json
{
  "status": "simulated",
  "steps": [
    {"action": "app.launch", "args": {"id": "spotify"}},
    {"action": "audio.volume", "args": {"delta": -3}}
  ]
}
```

</details>

Para instalar a interface de linha de comandos num ambiente isolado e manter uma conversa entre pedidos, usa o modo interativo.

```bash
git clone https://github.com/imperador1k/Cam-es-AI.git
cd Cam-es-AI
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
camoes
```

Em Windows, ativa o ambiente com `.venv\Scripts\Activate.ps1`. Uma linha vazia termina a sessão.

## Conversar no terminal

Executa `camoes --chat` depois da instalação ou `PYTHONPATH=src python3 -m camoes --chat` na raiz do projeto. Sem esta opção, a interface mantém as respostas JSON.

```text
› Camões, apetece-me ouvir música.
Preferes Spotify, YouTube ou rádio?
› Spotify.
Queres que abra o Spotify?
› Sim, e mete o volume nos quarenta.
Simulação — abrir Spotify e depois definir o volume para 40%.
```

Antes de confirmar podes mudar a escolha com «Afinal mete no YouTube» ou dizer «cancela». Cada pergunta vale para a resposta seguinte durante 60 segundos. A simulação de abertura não inicia a reprodução de música.

## Ensinar expressões pessoais

No modo `camoes --chat`, escreve «Põe a minha seleção favorita» e usa `/corrigir` para ensinar «abre o Spotify». Confirma a gravação, escolhe **t** em `/rever` e usa `/treinar` para comparar e ativar a versão local. Na próxima vez o assistente pede confirmação antes de simular a abertura.

Os exemplos ficam numa base SQLite local. Não são enviados ao laboratório nem incluídos no notebook. Usa `/listar`, `/apagar`, `/limpar` ou `/repor` para gerir os dados e as versões.

[Guia de aprendizagem pessoal e privacidade](docs/learning.md)

## Exemplos

| Pedido | Resultado esperado |
|---|---|
| «Epá, isto está demasiado alto.» | Pergunta se deve baixar o volume |
| «Silencia e repõe o som.» | Recusa as instruções incompatíveis |
| «Mete o volume nos trinta e sete por cento.» | Volume absoluto de 37% |
| «Mostra-me os jogos para duas pessoas.» | Consulta com dois jogadores |
| «Põe isto sem som.» | Silenciar |
| «Sai do silêncio.» | Repor som |
| «Abre o Kodi» → «Fecha isso» | Pedir confirmação para fechar o Kodi |
| «Abre o terminal.» | Encaminhamento para manutenção, sem acesso ao terminal |
| «Abre a Steam e mete o volume a -5%.» | Rejeição integral |

## Como funciona

```mermaid
flowchart LR
    A["Pedido em pt-PT"] --> B["Normalização"]
    B --> C["Intenções e argumentos"]
    C --> D["Validação do plano"]
    D --> E["Simulação"]
    D --> F["Recusa ou esclarecimento"]
    G["Dados sintéticos"] --> H["TF-IDF · MiniLM"]
    H --> I["Métricas de classificação"]
```

A sessão conserva uma referência durante o turno seguinte, até 60 segundos. Uma aplicação mencionada pode estar fechada. O assistente pede esclarecimento antes de assumir o alvo.

## Resultados da Alpha 4

Num ensaio local com dez pedidos e seis comentários sintéticos, o índice pessoal reconheceu quatro pedidos depois dos primeiros três exemplos e sete depois de seis exemplos. Não sugeriu ações para os seis comentários. O ensaio inclui variantes muito próximas e não mede a eficácia na fala espontânea.

O laboratório comparou também quatro tipos de enunciado em 48 frases de temas reservados.

| Método | Acertos totais | Ordens reconhecidas | Outras frases confundidas com ordens |
|---|---:|---:|---:|
| TF-IDF | 34/48 | 8/12 | 2/36 |
| MiniLM quantizado | 34/48 | 5/12 | 1/36 |

Os classificadores públicos continuam em avaliação. A conversa combina regras e sugestões pessoais sujeitas a confirmação. [Ver métodos, resultados e limitações](docs/evaluation.md).

## Explorar o projeto

| Diretório | Conteúdo |
|---|---|
| [src/camoes](src/camoes) | Gramática, sessões, terminal, painel e voz |
| [tests](tests) | Testes de regressão e casos críticos |
| [datasets](datasets/README.md) | Proveniência, etiquetas e divisões |
| [training](training/README.md) | Treino, exportação e verificação local |
| [notebooks](notebooks/CAMOES_KAGGLE.ipynb) | Experiência autónoma para o Kaggle |
| [benchmarks](benchmarks) | Latência da simulação e reprodução da 0.7 |
| [docs](docs/README.md) | Decisões técnicas, integração e resultados |

## Desenvolvimento

```bash
python -m unittest discover -s tests -v
python benchmarks/simulation.py
python benchmarks/personal.py
```

A próxima etapa é recolher pedidos espontâneos com consentimento e avaliar a rejeição de frases ambíguas. A voz ainda requer validação no Acer. O controlo real do ADEGA OS permanece em investigação.

[Estado e roteiro](docs/README.md) · [Segurança](SECURITY.md) · [Alterações](CHANGELOG.md)
