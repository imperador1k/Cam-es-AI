# Assistente local · Alpha 27

[Atualizar o atalho](atualizar.md) · [Configurar o ADEGA](televisao.md) · [Chat livre](chat.md)

## Testar a voz

Se já usas o assistente da Alpha 25 ou 26, fecha a sessão anterior e executa `~/camoes && ~/camoes assistente`. Escreve `/testevoz`, carrega em Enter e diz logo **«Camões, lista de comandos»** perto do Acer. Os atalhos antigos aceitam o teste mesmo sem o anunciarem. A captura demora até sete segundos e a transcrição pode levar mais alguns segundos.

| Resultado | Como proceder |
|---|---|
| Entrada silenciada ou indisponível | Confirma a entrada analógica e o mute da conta adega-kiosk. |
| Silêncio digital ou nível baixo | Repete mais perto e compara com a tampa aberta. |
| Sinal contínuo ou pico no limite | Baixa o som da TV e testa novamente. |
| Modelo em falta | Confirma que tens whisper-cli e executa `~/camoes modelo` fora da conversa. |
| Nome ausente | Usa `/voz` e diz apenas «lista de comandos». |
| Frase reconhecida | Experimenta `/escuta` com a mesma frase para receber a lista. |

O nível RMS mede a intensidade em blocos de 100 ms. Ruído também pode passar o limiar de 250. O tempo indicado para o Whisper exclui a captura. O teste usa a entrada do quiosque, sem mudar o ganho, guardar o áudio, imprimir a transcrição livre ou enviar pedidos à TV.

## Entrar pelo telemóvel

[Reinstala o atalho da Alpha 27](atualizar.md) uma vez para atualizar o cliente de confirmação pessoal. Depois usa `~/camoes diagnostico` e `~/camoes assistente`. Se já tens o modelo podes mantê-lo. Numa instalação nova, para acrescentar conversa livre, executa

```bash
~/camoes inteligencia
~/camoes assistente
```

O primeiro comando verifica o Qwen3 e o motor de inferência. O segundo abre a conversa integrada. **Não precisas de alternar entre chat e TV.** Os comandos conhecidos funcionam sem o Qwen. Para sair escreve `/sair`. Para apagar o contexto desta conversa usa `/limpar`.

| Pedido | Resposta ou confirmação |
|---|---|
| Consegues dizer-me o que posso fazer agora? | Escolhe vídeo, música, jogos ou RAM |
| Qual é o volume atual? | Leitura local quando disponível |
| Apetece-me ver uns vídeos de gatos | Pode sugerir o YouTube. A escolha do vídeo fica contigo |
| Abre o YouTube | Escreve `youtube` quando aparecer o pedido de confirmação |
| Baixa o volume em três pontos | Escreve `-3` para enviar a alteração |
| Próxima música | Escreve `seguinte` para enviar a tecla multimédia |
| Explica-me o que é a gravidade | Resposta experimental do modelo local |

**Enter cancela uma proposta.** Tens 30 segundos para escrever a opção indicada. «Sim» não autoriza ações neste modo. Na primeira ação confirmada, a conta pessoal verifica o certificado do ADEGA e pede uma conta admin ou owner disponível. Escreve a palavra-passe apenas no pedido oculto do terminal. Quando saíres, o cliente tenta terminar a sessão. O comando separado `~/camoes tv` mantém o procedimento anterior.

## Abrir o jogo escolhido

1. Pergunta «Temos o BombSquad?» ou diz «sugere um jogo». Se aparecerem várias entradas, escolhe pela posição.
2. Dentro de 60 segundos diz «abre esse». Para um jogo Steam identificado, verifica o título e escreve o identificador numérico apresentado no telemóvel em 30 segundos. Enter cancela. A voz e «sim» não autorizam o pedido.
3. Para abrir só a plataforma, diz «abre o lançador». A Steam, o Lutris e o RetroArch pedem confirmação pelo nome do lançador. Para PS2 usa o menu da TV.

O lançamento individual experimental requer [servidor](https://github.com/imperador1k/Adega/tree/feature/camoes-steam) e [TV atualizada](https://github.com/imperador1k/ADEGA-OS/tree/feature/camoes-alpha14). O atalho só atualiza o Camões. No candidato RC10, a linha «Servidor · protocolo de jogos Steam» indica se o servidor obteve confirmação do agente incluído na TV. A TV valida separadamente o título e o identificador contra o manifesto local da Steam nativa. Se o servidor ainda não suportar a extensão, o cliente interrompe o pedido antes do login. Não há segunda tentativa automática.

Os jogos sem identificador Steam inequívoco ficam limitados ao lançador. Confirma o arranque na TV. A criação do processo Steam não comprova que o jogo abriu.

## Perguntar por um jogo

| Pedido | Como funciona |
|---|---|
| Temos o BombSquad? | Procura o título na conta do quiosque. |
| Procura na biblioteca bomb | Mostra correspondências parciais a partir de três caracteres. |
| E o segundo? | Escolhe o segundo jogo da página visível, mesmo depois de dizeres «mais». |
| Dá para duas pessoas? | Consulta os dados de jogadores locais do jogo escolhido ou sugerido. |
| Em que plataforma? | Indica a origem da entrada. |
| Mostra a lista | Volta à primeira página da biblioteca após uma pesquisa. |

Os títulos exatos têm prioridade. A pesquisa ignora diferenças de acentos, espaços, pontuação e maiúsculas. Se aparecerem várias entradas, escolhe pela posição visível. O contexto expira após 60 segundos de inatividade.

O número de jogadores refere-se ao modo local. Quando os dados faltam, o Camões avisa. Podes completar a informação em `~/.config/camoes/jogadores.json` na conta do quiosque. Estas consultas funcionam sem Qwen e não iniciam jogos.

## Explorar os jogos

No `~/camoes assistente`, experimenta **«Apetece-me fazer algo engraçado, o que tens?»**. O Camões sugere um jogo encontrado na conta do quiosque. Diz **«outro»** para receber uma sugestão diferente. Se recusaste jogos nesta conversa ou a biblioteca estiver vazia, recebes uma ideia para inventar uma história.

| Pedido | Resultado |
|---|---|
| Quero jogar → 1 | Primeiros três jogos da biblioteca |
| Mais / próxima página | Três títulos seguintes |
| Anteriores / volta | Página anterior |
| Primeira página / última página | Saltar para uma extremidade da lista |
| Quantos jogos temos disponíveis? | Total de entradas e contagem por plataforma |
| Quais são? | Mostrar a lista desde o início |
| Quantos jogos temos para dois? | Contar apenas títulos com suporte confirmado para duas pessoas |
| Quantos são? | Contar os títulos do filtro em uso |

A navegação expira ao fim de 60 segundos sem interação ou ao mudar de assunto. A consulta reutiliza a lista em memória. Diz «mostra os jogos» para voltar a ler a biblioteca. Um título presente em duas plataformas conta duas vezes. A presença na lista não garante que o jogo arranque. Nenhuma destas consultas inicia um jogo.

## Escolhas por nome, número ou posição

| Primeiro pedido | Resposta possível | Próximo passo |
|---|---|---|
| Apetece-me ver um vídeo | A segunda | Propor a RTP Play |
| Quero ouvir música | Rádio | Propor a rádio |
| Bora jogar | Dois | Propor a Steam |
| O que posso fazer agora? | Ouvir | Mostrar os leitores disponíveis no menu |

Responde no turno seguinte, dentro de 60 segundos. A posição refere-se às opções visíveis, mesmo quando recusaste um tema. Podes dizer «nenhuma» ou «não abras o YouTube» para desistir antes da proposta. Se já aparece a confirmação escrita, carrega em Enter para cancelar. Uma recusa posterior não fecha uma aplicação já aberta.

O menu apresenta sugestões fixas. A disponibilidade real de cada aplicação depende da instalação do ADEGA. Estas frases funcionam no assistente integrado sem carregar o Qwen.

## Voz

Para experimentar uma única chamada com o atalho da Alpha 25, basta atualizar o painel com `~/camoes` e voltar a abrir `~/camoes assistente`. Para o modo de vários turnos, [reinstala o atalho da Alpha 26](atualizar.md).

| Comando escrito | O que acontece |
|---|---|
| `/escuta` | Espera até 30 segundos por uma chamada como «Camões, lista de comandos». |
| `/continuo` | Repete a escuta até seis vezes. Cada janela sem resposta também conta. |
| `/voz` | Grava um pedido direto, sem precisar de chamar pelo nome. |
| `Ctrl+C` | Termina o assistente e regressa ao terminal SSH. |

Fala junto do Acer e diz o nome e o pedido na mesma frase, sem uma pausa longa. Aguarda a mensagem do microfone antes de cada novo pedido. A captação usa blocos de até sete segundos e pausa durante a transcrição e a resposta. O processamento pode demorar além do prazo de captação. Para terminar o modo contínuo diz **«Camões, para de ouvir»**. Se não resultar, usa Ctrl+C.

A escuta requer `whisper-cli` e o modelo de voz de `~/camoes modelo`. O Whisper transcreve localmente os trechos com som antes de verificar o nome. A gravação fica em memória. Só o pedido reconhecido após o nome segue para o assistente. Uma frase de paragem pode encerrar a escuta mesmo sem o nome. As respostas são lidas na sala quando há voz instalada. A TV ou outras pessoas também podem ativar o reconhecimento. Usa este modo apenas com o conhecimento de quem estiver presente.

Uma proposta de ação termina o ciclo antes da confirmação escrita. A escuta não arranca com o computador. Os comandos de escuta pertencem à sessão pessoal SSH e são independentes da chamada isolada por Vosk no painel gráfico.

Escreve `/voz` e fala junto do Acer. O Whisper transcreve uma frase. A resposta é lida em voz alta quando o leitor está instalado e a transcrição aparece no terminal. Usa `/alsa` para comparar com a entrada predefinida. A confirmação de ações é sempre escrita. Evita usar o modo pessoal na presença de convidados se não quiseres divulgar os títulos em reprodução ou outros dados pessoais.

## Decisões e limites

1. O Camões reconhece primeiro comandos locais, correções, opções de diálogo e perguntas de estado.
2. Para certos pedidos informais de entretenimento, o Qwen3 escolhe entre vídeo, música, jogos ou outro. Só existe proposta quando as palavras do pedido apontam para uma só categoria e o modelo concorda. Em caso de dúvida, pede uma aplicação explícita.
3. Perguntas livres usam a memória curta do chat. O texto gerado nunca é interpretado como uma ação.
4. O cliente pessoal recebe uma sugestão e espera a escolha manual. Só envia ao ADEGA a opção escrita que coincida com a proposta. O processo do quiosque não recebe essa escolha, a palavra-passe ou o token.

O controlo inclui as oito aplicações do menu pessoal, volume relativo de 1 a 10 pontos e faixa seguinte ou anterior. Pedidos compostos e outras alterações continuam em simulação. O registo de lançamento não garante que apareceu imagem na televisão.

## Se o teste de arranque terminar com SIGABRT

Na Alpha 17, o motor podia abortar ao tentar consultar a pasta de onde lançaste o comando SSH. Com o atalho da Alpha 17 já instalado, executa `~/camoes && ~/camoes inteligencia && ~/camoes assistente`. A partir da Alpha 18 o motor arranca em `/`, sem mudar as permissões das pastas pessoais. Se continuar a falhar, verifica o diagnóstico que acompanha o sinal.

## Se o pacman responder com 404

Um pacote que mudou de versão pode desaparecer dos espelhos. Não atualizes só as bases de dados com `pacman -Sy` para depois instalares pacotes isolados. O atalho `~/camoes inteligencia` usa o motor do sistema quando disponível. Se faltar, em Linux x86-64 descarrega o [llama.cpp b6500 para CPU](https://github.com/ggml-org/llama.cpp/releases/tag/b6500), verifica o SHA-256 e testa o executável numa pasta temporária antes de o instalar em `~/.local/share/camoes/llama-b6500` da conta do quiosque. O arquivo do motor ocupa cerca de 13 MB. O modelo ocupa 639 MB e é reutilizado quando já está instalado e válido. O instalador não altera os pacotes do Arch.
