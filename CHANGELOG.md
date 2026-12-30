# Histórico de alterações

## 0.8.0a27

- Novo `/testevoz` no assistente com medição do sinal, tempo do Whisper e verificação da frase sem executar ações.
- A escuta sugere o teste em caso de silêncio ou falha no reconhecimento do nome.
- O atalho atualizado anuncia a frase de teste antes da captação.

## 0.8.0a26

- Escuta local opcional com `/escuta` e até seis turnos com `/continuo`.
- Paragem por voz, por interrupção e antes de cada confirmação manual.
- Ensaio de transcrições com e sem pistas dadas ao Whisper.

## 0.8.0a25

- «Abre esse» usa o último jogo escolhido ou recomendado enquanto a referência estiver válida.
- Confirmação pessoal por identificador Steam e deteção do protocolo do servidor.
- «Abre o lançador» para Steam, Lutris e RetroArch.

## 0.8.0a24

- Pesquisa local de jogos por nome completo ou parcial.
- Escolha de um título pela posição na página atual.
- Perguntas sobre a plataforma e o número de jogadores após uma pesquisa ou recomendação.

## 0.8.0a23

- O assistente interpreta «mais» e «anteriores» durante a consulta da biblioteca e conserva a posição quando perguntas pelo total.
- Contagens locais por plataforma e por número de jogadores.
- Sugestões de jogos instalados para pedidos de diversão, com alternativa quando o utilizador recusa jogos.

## 0.8.0a22

- Escolha de vídeo, música e jogos por posição, número ou nome no assistente.
- Recusas explícitas de abertura cancelam o menu pendente no assistente integrado.
- Atualização pelo atalho da Alpha 21, sem reinstalar o modelo.

## 0.8.0a21

- Compatibilidade com a identidade antiga do ADEGA mediante validação do certificado local.
- Diagnóstico do erro TLS por código no terminal e no assistente.
- Migração do atalho da Alpha 20.

## 0.8.0a20

- Novo diagnóstico por SSH e dentro do assistente.
- Observação das janelas X11 e do volume após confirmação manual. Os títulos das janelas ficam no quiosque.
- Atualização do atalho pessoal das Alphas 12 a 19.

## 0.8.0a19

- Retirado o exemplo de música que acompanhava todas as perguntas do chat.
- Saudações e recusas comuns recebem respostas locais. Os temas recusados ficam fora da lista de atividades durante a conversa.
- Se o modelo repetir uma das duas últimas respostas, o chat limpa o histórico curto e pede uma reformulação.

## 0.8.0a18

- O teste de arranque e a geração de respostas do llama.cpp usam uma pasta acessível à conta do quiosque.
- Quando o teste falha, o instalador mostra o código ou sinal e um excerto do diagnóstico do motor.

## 0.8.0a17

- Conversa, consultas e propostas de controlo na mesma sessão SSH.
- Instalação opcional do motor de inferência na conta do quiosque quando o pacote do sistema está ausente.
- Escolha explícita na conta pessoal para aplicações, volume relativo e mudança de faixa.

## 0.8.0a16

- Abertura manual de aplicações pela API HTTPS do ADEGA, com confirmação e verificação de sessão.
- Sugestões de atividades em português e seleção por número ou palavra.
- Chat experimental com Qwen3 local, limitado às duas últimas trocas e isolado do controlo.

## 0.8.0a15

- Conversa pessoal por SSH com voz opcional, consultas locais e aprendizagem supervisionada.
- Recomendações a partir da biblioteca instalada e sugestões de frases próximas.
- Captação pela entrada analógica do Acer com verificação de mute.
- Instalação inicial pelo atalho e verificação independente do modelo de voz.

## 0.8.0a14

- Cartão em Ouvir, ícone e manifesto para o ADEGA Cinematic numa branch separada.
- Diagnóstico do catálogo e do ícone via SSH.
- Instruções para o comando no modo partilhado e espaço para o botão de regresso.
- Ensaio gráfico de abertura e regresso ao cartão em X11.

## 0.8.0a13

- Consultas locais de bateria, CPU, temperatura, RAM, disco, volume e Spotify.
- Página Estado no guia e leitura assíncrona no painel pessoal.
- Atalhos SSH para consultar o estado e iniciar separadamente os testes de ecrã e microfone.
- Correção das perguntas com «é» que eram separadas em dois pedidos.

## 0.8.0a12

- Atualização manual por SSH com verificação prévia e reposição do executável anterior.
- Consulta local de Steam, Lutris, RetroArch e PS2 no painel pessoal e pelo terminal.
- Filtragem pelo tamanho do grupo quando há dados locais de jogadores.

## 0.8.0a11

- Leitura opcional no painel com Piper Tugão em dois ritmos.
- Instalação isolada e ensaio silencioso do sintetizador.
- Diagnóstico de captação e autoteste independente do Whisper.

## 0.8.0a10

- Diagnóstico por SSH da sessão ADEGA, áudio e memória.
- Guia X11 temporário com arranque opcional pela sessão do quiosque.

## 0.8.0a9

- Ajuste neuronal para quatro tipos de enunciado com verificação independente dos pesos em CPU.
- Ensaio posterior com 32 exemplos de sala e exportação no notebook Kaggle.
- Esclarecimento de pedidos de volume aproximado.
- Botões manuais de som e reprodução associados à geração de controlo do ADEGA.

## 0.8.0a8

- Respostas curtas com contexto de jogos e volume durante um turno.
- Novas formas de pedir música, abrir aplicações e consultar o sistema em português europeu.
- Correção de perguntas com «é» e de pedidos de pausa interpretados como volume.
- 74 casos de sala, 144 frases de classificação e notebook Kaggle atualizado.

## 0.8.0a7

- Instalação por utilizador, modelo Base Q5_1 verificado e descodificação rápida opcional.
- Ensaio guiado com cinco pedidos e medição de tempo no painel.
- Modo partilhado sem acesso à memória pessoal ou ao microfone.
- Patches para Android, serviço e lançador com ensaio local do protocolo.

## 0.8.0a6

- Chamada opcional «Ó Camões» com Vosk, pausa no painel e vocabulário opcional para o Whisper.
- Cinco botões manuais para integração com o motor autorizado do ADEGA.
- Ensaios de ativação e transcrição com voz sintética.

## 0.8.0a5

- Painel para TV, guia móvel offline e sugestões por categoria quando um pedido falha.
- Voz por botão com ALSA, whisper.cpp e leitura opcional por eSpeak NG.
- Correção guiada, comparação de sugestões, preferência musical e alteração temporária do volume.
- Ensaio com cinco pedidos sintéticos e dois modelos de voz.

## 0.8.0a4

- Aprendizagem pessoal por exemplos em SQLite, revisão voluntária, comparação, reversão e eliminação.
- Sugestões locais com confirmação de um só uso e verificação antes da simulação.
- Ensaio de quatro tipos de enunciado e 216 novas frases sintéticas.
- Comparação automática de profundidades do MiniLM no notebook com CUDA.

## 0.8.0a3

- Diálogo em português com `camoes --chat`, confirmação, escolha de aplicação e alteração do volume.
- Separação entre intenções, entidades e operações validadas em simulação.
- Novas famílias de pedidos e conversas com 116 exemplos sintéticos.
- Ajuste configurável de um, dois ou quatro blocos do MiniLM e registo da memória CUDA.

## 0.8.0a2

- Mais 190 exemplos sintéticos com separação entre treino, calibração e avaliação por família.
- Fine-tuning parcial de MiniLM e comparação do custo de rejeição em CPU.
- Perguntas de esclarecimento para pedidos indiretos e validação de ações incompatíveis.
- Testes de calibração, integridade dos dados e reprodução do TF-IDF na integração contínua.

## 0.8.0a1

- Introdução do pacote Python, interface de terminal e catálogo de ações simuladas.
- Preservação de sinais numéricos em planos compostos. Separação entre silêncio, reposição de som e alternância.
- Referências temporárias isoladas por sessão e esclarecimento antes do fecho.
- Experiências com TF-IDF e MiniLM, exportação verificável e notebook autónomo.
- Testes de regressão e comparação com os protótipos 0.6 e 0.7.

Os protótipos históricos permanecem identificados pelo arquivo original. A preparação de uma versão para distribuição depende da validação no Acer.
