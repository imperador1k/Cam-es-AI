# Avaliação experimental

[Documentação](README.md) / Resultados

## Alpha 4 · Aprendizagem supervisionada local

### Duas rondas de ensino

O [ensaio pessoal](../benchmarks/personal.py) cria uma base temporária independente. As duas rondas usam sempre os mesmos dez pedidos e seis comentários de avaliação. A primeira adiciona três pares revistos e a segunda acrescenta mais três. Os testes incluem erros ortográficos e expressões com vocabulário diferente. O índice sem exemplos ignora todos os pedidos.

| Exemplos ativos | Pedidos reconhecidos | Pedidos perdidos | Comentários confundidos com pedidos | Acertos totais |
|---:|---:|---:|---:|---:|
| 0 | 0/10 | 10 | 0/6 | 6/16 |
| 3 | 4/10 | 6 | 0/6 | 10/16 |
| 6 | 7/10 | 3 | 0/6 | 13/16 |

[Previsões por ronda](results/alpha4/personal.json). A avaliação mede o índice de sugestões isolado. Os exemplos e as variações são sintéticos e foram escolhidos para demonstrar o funcionamento, incluindo falhas de paráfrase. Não permitem estimar a qualidade para um utilizador real. A ativação não altera os pesos do MiniLM nem o código do simulador.

### Tipos de enunciado

O laboratório usa 168 exemplos de treino e 48 exemplos de teste, com 12 por categoria. Uma regressão logística recebe n-gramas de caracteres ou representações do MiniLM ONNX congelado. As famílias de cinema e rede ficam reservadas para o teste. A tarefa mede o tipo de enunciado e não a intenção específica ou a autorização de uma operação.

| Modelo | Acertos | F1 macro | Ordens reconhecidas | Falsas ordens |
|---|---:|---:|---:|---:|
| TF-IDF | 34/48 | 0,697 | 8/12 | 2/36 |
| MiniLM ONNX | 34/48 | 0,706 | 5/12 | 1/36 |

O MiniLM confundiu cinco ordens com perguntas. No TF-IDF, quatro comentários foram classificados como negações. Os dois modelos reconheceram 11 das 12 negações. A precisão agregada esconde diferenças importantes de cobertura e nenhum deles decide ações no simulador.

[Matrizes de confusão](results/alpha4/speech.json) · [Previsões por frase](results/alpha4/speech.csv)

### Profundidade do detetor binário

O ensaio anterior de 36 etiquetas mantém 1 406 exemplos de treino. O detetor binário avalia se a intenção TF-IDF deve ser conservada. Compara-se o ajuste de um, dois e quatro blocos com quatro épocas, semente 77 e seleção do limiar na mesma calibração. Os resultados abaixo referem-se à divisão histórica challenge. Os tempos medem a etapa de ajuste e avaliação em CPU com os pesos de base em cache.

| Blocos | Parâmetros ajustados | Segundos | Limiar | Corretos em 20 pedidos | FP em 20 negativos |
|---:|---:|---:|---:|---:|---:|
| 1 | 1775234 | 68.59 | 0.98 | 2 | 0 |
| 2 | 3549698 | 96.06 | 0.96 | 3 | 0 |
| 4 | 7098626 | 177.41 | 0.97 | 2 | 1 |

O ajuste de quatro blocos demorou mais e não melhorou os acertos nesta divisão. Os três detetores recusaram pelo menos 17 pedidos válidos. A redução da perda de treino não se traduziu em cobertura suficiente para os integrar na conversa.

[Um bloco](results/alpha4/depth_1.json) · [Dois blocos](results/alpha4/depth_2.json) · [Quatro blocos](results/alpha4/depth_4.json)

O notebook correu localmente com dependências instaladas e cache de pesos. A configuração predefinida em CPU usa dois blocos. As configurações de um e quatro blocos foram executadas separadamente em CPU para testar as três variantes. Os tempos não estimam o desempenho de uma T4. A execução no Kaggle e o teste no Acer permanecem pendentes.

## Alpha 3 · Conversa e comandos

O ensaio acrescentou 76 exemplos de treino e reservou 40 frases sintéticas, com 20 pedidos de cortesia ou contextualizados e 20 menções a ações futuras ou perguntas sobre quem as realizou. A calibração manteve os 40 casos anteriores. O ajuste usou os dois últimos blocos, mais a cabeça binária, num total de 3 549 698 parâmetros treináveis. Quatro épocas em CPU com a semente 77 demoraram cerca de 105 segundos na etapa do detetor, com os pesos de base em cache.

| Método | Limiar | Corretos em 20 pedidos | Recusados | Intenção errada | FP em 20 negativos |
|---|---:|---:|---:|---:|---:|
| TF-IDF | sem filtro | 18 | 2 | 0 | 18 |
| TF-IDF | 0,96 | 1 | 19 | 0 | 1 |
| MiniLM ONNX | sem filtro | 16 | 4 | 0 | 18 |
| MiniLM ONNX | 0,83 | 6 | 14 | 0 | 3 |
| TF-IDF + detetor afinado | 0,96 | 3 | 17 | 0 | 0 |

A ausência de falsos positivos nesta amostra acompanha uma cobertura correta de apenas 15% com o detetor. O classificador não alimenta o planeador. Na regressão histórica de 80 exemplos, o TF-IDF desceu de 69 para 67 acertos enquanto o MiniLM passou de 67 para 69. Novos dados e profundidade mudaram em simultâneo. Estes resultados não isolam o efeito de cada alteração.

A gramática da sessão produziu inicialmente um plano em 20 pedidos. Após observar os exemplos e alargar as expressões de cortesia, produziu nove planos com a intenção correta e rejeitou os 20 negativos. É uma verificação de regressão após adaptação. Não representa uma avaliação independente. Os testes de diálogo verificam ainda argumentos, memória entre turnos, cancelamentos, mudança de assunto e expiração.

As células Python do notebook correram localmente. O verificador reproduziu as 350 previsões TF-IDF guardadas e o detetor foi reaberto para inferência. A execução no Kaggle, o perfil de quatro blocos e a utilização real no Acer continuam por validar.

[Métricas](results/alpha3/metrics.json) · [Detetor](results/alpha3/detector.json) · [Previsões do detetor](results/alpha3/detector.csv) · [TF-IDF](results/alpha3/tfidf_selection.csv) · [MiniLM](results/alpha3/minilm_selection.csv)

## Alpha 2 · O custo da rejeição

O objetivo foi reduzir os falsos positivos sem perder a capacidade de compreender pedidos válidos. O novo [conjunto de contrastes](../datasets/README.md) ficou registado antes do treino. A calibração usou 40 exemplos distintos dos 65 reservados. Os classificadores e a gramática local foram medidos separadamente.

| Método | Limiar | Corretos em 35 pedidos | Recusados em 35 | Intenção errada em 35 | FP em 30 negativos |
|---|---:|---:|---:|---:|---:|
| TF-IDF | sem filtro | 28 | 5 | 2 | 26 |
| TF-IDF | 0,87 | 6 | 29 | 0 | 10 |
| MiniLM ONNX | sem filtro | 29 | 3 | 3 | 23 |
| MiniLM ONNX | 0,78 | 9 | 25 | 1 | 6 |
| TF-IDF + detetor afinado | 0,99 | 3 | 31 | 1 | 2 |

Os dois classificadores usam 1 330 exemplos e as mesmas 36 classes. Para os filtros simples, a pontuação é a maior probabilidade estimada pela regressão logística. O detetor binário recebe o texto original e pode vetar a classe TF-IDF. Nenhum filtro recupera uma intenção já classificada como ignorar.

A política experimental maximiza o número de intenções positivas corretas menos duas vezes o número de falsos positivos na calibração. Percorre limiares de 0 a 1 em passos de 0,01 e desempata por menos falsos positivos e depois pelo menor limiar. A penalização é uma escolha experimental. A pontuação não representa uma garantia de segurança.

### Interpretação

Na regressão histórica o TF-IDF passou de 64 para 69 acertos em 80 e o MiniLM de 66 para 67. Nas 45 sondagens o TF-IDF passou de 30 para 33 e o MiniLM manteve 30. A dificuldade das famílias reservadas torna imprudente usar estas melhorias para prever o desempenho real.

Na avaliação reservada o detetor elimina 24 dos 26 falsos positivos do TF-IDF e perde 25 dos 28 pedidos bem classificados. Uma análise exploratória posterior com limiar fixo de 0,50 preservou 20 intenções corretas, mas deixou passar 14 negativos. Esta análise não serviu para mudar o limiar publicado. A sessão por regras não gerou planos para nenhum dos 35 pedidos reservados e rejeitou os 30 negativos. A cobertura de frases indiretas e abreviadas continua limitada.

### Reprodução

O ajuste atualiza 1 775 234 parâmetros no último bloco do MiniLM e na camada de decisão. Usa AdamW, lotes de 32, quatro épocas, semente 77 e taxas de aprendizagem de 0,00005 para o bloco e 0,001 para a cabeça. Limita as entradas a 32 tokens e guarda estados dos onze blocos congelados em memória. Os pesos de base e o tokenizador têm revisão e resumos fixos em [encoder.py](../training/encoder.py).

Duas execuções em CPU com PyTorch 2.8.0 produziram o mesmo CSV do detetor. A etapa de ajuste do notebook demorou 68 segundos com pesos em cache. As células Python correram localmente com dependências já disponíveis. Não há medições no Kaggle, na T4 ou no Acer.

[Métricas das referências](results/alpha2/metrics.json) · [Ajuste do detetor](results/alpha2/detector.json) · [Previsões do detetor](results/alpha2/detector.csv) · [TF-IDF](results/alpha2/tfidf_selection.csv) · [MiniLM](results/alpha2/minilm_selection.csv)

## Alpha 1 · Classificação em CPU

Treino com 1 245 exemplos base e 36 classes. A validação e a regressão incluem dez negativos cada. As 45 sondagens também incluem dez negativos. FP conta negativos classificados como uma intenção positiva.

| Método | Divisão | Acertos | F1 macro | FP |
|---|---|---:|---:|---:|
| TF-IDF | Validação | 76/80 | 0,960 | 2 |
| MiniLM | Validação | 71/80 | 0,905 | 4 |
| TF-IDF | Regressão | 64/80 | 0,805 | 5 |
| MiniLM | Regressão | 66/80 | 0,855 | 6 |
| TF-IDF | Sondagens | 30/45 | 0,720 | 8 |
| MiniLM | Sondagens | 30/45 | 0,690 | 8 |

A diferença de dois acertos na regressão é insuficiente para preferir o encoder. O TF-IDF ocupa menos espaço e obteve menos falsos positivos nessa divisão. Ambos falham em distinguir vários comentários de pedidos. As sondagens foram criadas durante o desenvolvimento e têm apenas um exemplo por classe positiva. É necessária uma avaliação independente antes de selecionar um método para utilização real.

[Métricas](results/metrics.json) · [Previsões TF-IDF](results/tfidf.csv) · [Previsões MiniLM](results/minilm.csv)

## Simulação e desempenho

O simulador por regras devolveu 41 planos para 70 pedidos positivos e rejeitou os dez negativos da regressão. As construções desta divisão orientaram a implementação da gramática. O resultado descreve cobertura nessa amostra conhecida. A revisão das intenções não valida todos os argumentos nem qualquer execução. O benchmark mede 1 600 chamadas após aquecimento, sem criação da sessão no intervalo medido. O P95 foi cerca de 0,09 ms no ambiente de desenvolvimento, sem rede neuronal, áudio ou controlo do sistema.

[Decisões e latências](results/simulation.json) · [Código do benchmark](../benchmarks/simulation.py)

## Referências anteriores

Na 0.7, a rede 0.6 obteve 59/80 e a BiLSTM 56/80 no teste histórico. A sessão combinada produziu 26 sugestões corretas e uma errada, recusando 43 pedidos positivos. A nova experiência usa outras representações e menos exemplos de treino. Comparar apenas as contagens não isola o efeito da arquitetura.

Para repetir a avaliação anterior com NumPy, conservar o arquivo original fora do repositório e executar numa pasta de trabalho limpa. O programa verifica o resumo do ZIP antes de importar os módulos históricos e grava dois CSV na pasta atual.

```bash
python benchmarks/legacy.py /caminho/camoes07_modelo.zip
```

## Modelos considerados

| Modelo e ficha de origem | Licença declarada | Avaliação |
|---|---|---|
| [MiniLM multilingue](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) | Apache 2.0 | Cerca de 118 M de parâmetros. Existe exportação ONNX quantizada AVX2. Testado em CPU. |
| [DistilBERT multilingue](https://huggingface.co/distilbert/distilbert-base-multilingual-cased) | Apache 2.0 | Cerca de 135 M de parâmetros. Suporta português. Exige avaliar adaptação e memória. |
| [BERTimbau Base](https://huggingface.co/neuralmind/bert-base-portuguese-cased) | MIT | Variante base treinada em português brasileiro. O desempenho em pt-PT carece de medição. |

A seleção inicial favoreceu uma representação de frases já disponível em ONNX quantizado. Apenas o MiniLM foi executado. O tamanho em disco não determina a memória residente. A comparação no Acer deve medir arranque, RAM, latências e interferência com aplicações multimédia.

## Voz na Alpha 5

Ensaio exploratório em CPU Linux com duas threads, whisper.cpp v1.8.2, eSpeak NG em português a 145 palavras por minuto e ffmpeg. Executar na raiz com `PYTHONPATH=src python benchmarks/voice.py "$CAMOES_MODEL"` para cada [modelo multilingue](https://huggingface.co/ggerganov/whisper.cpp). A mediana inclui carregar o modelo a cada pedido. O pico é o maior RSS de qualquer processo filho do ensaio, incluindo a síntese e a conversão. Não representa a memória total do painel.

| Modelo | Pedidos entendidos diretamente | Mediana de transcrição | Pico de processo filho |
|---|---:|---:|---:|
| Tiny | 1/5 | 3,32 s | 279,7 MiB |
| Base | 2/5 | 5,79 s | 279,7 MiB |

Ambos reconheceram «Ajuda». Base reconheceu também «Lista de comandos». Transcreveu a frase longa como «Camões, dá-me a lista do mundo». O painel abriu por falta de compreensão, pelo que este caso conta como falha. Nenhum modelo interpretou corretamente «Baixa o volume» ou «Abre o Spotify». A amostra de uma voz sintética não mede a precisão para falantes portugueses. Falta medir a latência, o ruído e a memória no Acer com a tampa fechada.

O [catálogo do Vosk](https://alphacephei.com/vosk/models) inclui modelos para português. Ficam como alternativa a comparar com as mesmas gravações consentidas de português europeu. Não foram executados nesta versão.

## Voz na Alpha 6

Repetimos as cinco frases sintéticas da Alpha 5 com `PYTHONPATH=src python benchmarks/voice.py "$CAMOES_MODEL" --context`. O Whisper Base interpretou os três pedidos de ajuda, incluindo a frase longa transcrita como «Camões, lista de comandos». Falhou «Baixa o volume» e «Abre o Spotify». A mediana foi de 7,39 s e o pico dos processos filhos foi de 293,6 MiB. A comparação de 3/5 com 2/5 usa vocabulário escolhido à vista dos testes. Não demonstra uma melhoria geral.

Para a chamada, usa `OPENBLAS_NUM_THREADS=1 PYTHONPATH=src python benchmarks/wake.py "$HOME/.local/share/camoes/models/vosk-model-small-pt-0.3"`. O Vosk 0.3.45 com gramática limitada ativou em «Ó Camões» isolado. Não ativou em «Camões» sozinho, em duas frases com nome e pedido juntos, nem nas seis frases de controlo. A mediana de 104 ms mede a decisão após o áudio, excluindo gravação e carregamento inicial. Pico de 132,2 MiB no processo Python. Não somar estas medições para estimar a memória da TV.

No ensaio integrado em ecrã virtual, substituímos a entrada física por duas amostras eSpeak NG. O painel passou da chamada para a captura e mostrou a lista após o pedido. Falta medir falsas ativações durante programas de televisão, vários falantes e o efeito da tampa fechada no Acer.

## Voz na Alpha 7

Repetimos as cinco frases sintéticas com o [Base Q5_1](https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base-q5_1.bin) e whisper.cpp v1.8.2. A opção `--fast` usa um candidato e desliga as novas tentativas com outras temperaturas.

```bash
PYTHONPATH=src python benchmarks/voice.py "$HOME/.local/share/camoes/models/ggml-base-q5_1.bin" --context --fast
```

| Configuração | Acertos | Mediana | Pico de processo filho |
|---|---:|---:|---:|
| Base com contexto, ensaio anterior | 3/5 | 7,39 s | 293,6 MiB |
| Base Q5_1 com contexto e modo rápido | 3/5 | 5,53 s | 163,0 MiB |
| Base Q5_1 com janela de áudio reduzida, descartada | 1/5 | 3,84 s | 134,0 MiB |

A descodificação rápida reconheceu os três pedidos de ajuda. Voltou a falhar «Baixa o volume» e «Abre o Spotify». A mediana do painel com entrada WAV simulada foi de 7,5 s, com os mesmos 3/5 acertos. A carga do computador variou entre ensaios. Não é uma medição no Acer nem uma estimativa de precisão com falantes reais.

## Alpha 8 · Português de sala

### Simulador

| Verificação textual | Alpha 7 | Alpha 8 |
|---|---:|---:|
| Pedidos históricos com uma operação simulada e etiqueta correta | 66/250 | 155/250 |
| Negativos históricos recusados | 100/100 | 100/100 |
| Pedidos de sala com resultado esperado | 8/44 | 44/44 |
| Negativos de sala recusados | 30/30 | 30/30 |

A referência da Alpha 7 é o commit `5070dba`. O teste histórico percorre as divisões fora do treino em commands, contrast e probes. Exige uma simulação de um passo com a etiqueta esperada. Não valida todos os argumentos. Perguntas de confirmação, pedidos de manutenção e aplicações fora do catálogo não contam como simulações corretas. As 95 frases restantes não produziram um plano simulado.

O [ensaio de sala](../datasets/room.csv) compara a operação e os argumentos exatos ou o estado esperado. Uma pergunta de confirmação tem de chegar sem plano. Reproduzir com `PYTHONPATH=src python benchmarks/room.py`. Ver [resultado](results/alpha8/room.json). Ambos os conjuntos foram consultados para ajustar a gramática. Estes números medem regressão em texto sintético. Não medem o reconhecimento de voz, a experiência no Acer ou o desempenho em frases novas.

### Classificação de enunciados

Treinámos com 264 exemplos de quatro classes. No conjunto histórico de cinema e rede, a variante que inclui as duas primeiras palavras classificou corretamente 43/48 e não confundiu nenhuma das 36 frases sem ordem com um pedido. Os novos temas, meteorologia e cozinha, deram os seguintes resultados.

| Modelo | Classe correta | Ordens identificadas | Outras frases confundidas com ordens |
|---|---:|---:|---:|
| TF-IDF de caracteres | 38/48 | 10/12 | 3/36 |
| TF-IDF com as duas primeiras palavras | 39/48 | 10/12 | 4/36 |
| MiniLM congelado e regressão logística | 37/48 | 7/12 | 3/36 |

Numa comparação exploratória posterior, exigir unanimidade dos três classificadores identificou apenas 5 das 12 ordens e ainda classificou uma frase comum como ordem. Houve 42 abstenções em 48 exemplos. O consenso não é usado para tomar decisões no painel. Os temas publicados passam a ser material de regressão.

[Previsões por frase](results/alpha8/speech.csv) · [Matrizes de confusão e métodos](results/alpha8/speech.json)

## Alpha 9 · Treino neuronal

Com PyTorch 2.8.0 em CPU, ajustámos os dois últimos blocos do MiniLM e uma camada de quatro saídas durante oito épocas. O conjunto de treino contém 264 frases sintéticas. O modelo tem 3 550 468 parâmetros ajustáveis. Os blocos iniciais permanecem congelados. O ensaio identifica a função de cada frase escrita. Não transcreve áudio nem extrai argumentos.

| Conjunto | Classe certa | Ordens reconhecidas | Outras frases classificadas como ordens |
|---|---:|---:|---:|
| Cinema e rede | 40/48 | 10/12 | 2/36 |
| Meteorologia e cozinha | 41/48 | 9/12 | 2/36 |
| Ensaio posterior de sala | 26/32 | 7/8 | 0/24 |

Nos primeiros dois conjuntos, o modelo acertou nas 24 negações. Classificou «Como se emparelha um telefone» e «Apetece-me arroz de forno» como ordens. A referência TF-IDF com as primeiras palavras da Alpha 8 acertou em 82/96 e o modelo neuronal em 81/96. Ambos produziram quatro falsos pedidos. O classificador neuronal permanece no laboratório.

As 32 frases do [ensaio posterior](../datasets/pilot.csv) foram escritas depois de gravar os pesos. As oito negações foram reconhecidas. A frase «Põe lá a televisão a dar a rádio» foi confundida com uma pergunta. O ensaio é pequeno e sintético. Depois de o consultar, acrescentámos à gramática uma pergunta sobre valores de volume imprecisos. Os pesos ficaram inalterados.

O detetor binário anterior também foi treinado em CPU durante quatro épocas com 1 406 exemplos. Com o limiar de 0,96 escolhido na calibração, a cadeia com TF-IDF identificou corretamente 10 dos 35 pedidos em `holdout` e aceitou quatro dos 30 negativos. Em `challenge`, acertou três dos 20 pedidos e recusou todos os negativos. Estes resultados não justificam ligar esta cadeia ao comando do computador.

A verificação recarregou os pesos de quatro classes e reproduziu as 96 previsões na CPU. A verificação separada da referência histórica reproduziu 350 previsões. Não houve execução no Kaggle, na T4 ou no Acer.

[Classificação](results/alpha9/neural.json) · [Previsões](results/alpha9/neural.csv) · [Ensaio de sala](results/alpha9/pilot.csv) · [Detetor binário](results/alpha9/detector.json)

## Alpha 9 · Kaggle rápido

O [notebook rápido](../notebooks/CAMOES_KAGGLE_RAPIDO.ipynb) ajustou os dois modelos em CUDA com PyTorch 2.11.0+cu130, duas camadas e semente 77. O relatório regista 10,88 s para o detetor e 6,90 s para o classificador de enunciados. Estes intervalos excluem parte da preparação e da avaliação. O ZIP não identifica a placa gráfica.

| Texto sintético | Acertos locais | Acertos Kaggle | Ordens reconhecidas no Kaggle | Falsas ordens no Kaggle |
|---|---:|---:|---:|---:|
| Cinema e rede | 40/48 | 38/48 | 9/12 | 2/36 |
| Meteorologia e cozinha | 41/48 | 40/48 | 7/12 | 1/36 |
| Sala | 26/32 | 24/32 | 5/8 | 0/24 |

No ensaio de sala, a rede confundiu «Ó Camões, abre aí o Spotify para a malta» e «Põe lá a televisão a dar a rádio» com perguntas. Interpretou «Faz lá uma pausa no que está a dar» como conversa. Reconheceu as oito negações. Nos outros conjuntos, «A coluna usa Bluetooth», «Como se emparelha um telefone» e «Qual é o passo seguinte» passaram por ordens.

O detetor binário com TF-IDF escolheu o limiar 0,99 na calibração. Em `holdout`, acertou 10 de 35 pedidos, rejeitou 23, trocou a intenção de dois e aceitou 2 dos 30 negativos. Em `challenge`, acertou 2 de 20 e rejeitou os outros 18 e todos os 20 negativos.

O [verificador](../training/README.md#verificar-o-zip-rápido) reproduziu em CPU as 350 previsões TF-IDF, as 350 decisões do detetor e as 96 + 32 classificações de enunciados do ZIP. Os conjuntos já eram conhecidos e as versões de PyTorch diferem. Esta comparação não permite atribuir as diferenças à GPU. Mantemos as regras no painel e reservamos a avaliação seguinte para frases espontâneas e voz no Acer.

## Alpha 10 · Guia X11

Com Xvfb a 1280 × 720, a instalação temporária de `camoes-sala --overlay-service` ocupou 25 980 KiB de RSS numa leitura de `ps -o rss` após um segundo em espera. O sinal USR1 mostrou o guia. Os testes em `tests/test_overlay.py` verificam também a ocultação com temporizador reduzido e a notificação de prontidão num socket temporário. Esta medição exclui voz e modelos. Ainda falta validar o gestor systemd de utilizador e a sessão gráfica real no Acer.

### Ensaio Cinematic

Com áudio sintético do Piper Tugão Medium convertido para PCM mono a 16 kHz, o Whisper Base Q5_1 em modo rápido com contexto transcreveu «Lista de comandos» corretamente. Numa amostra de «Camões, dá-me a lista de comandos», produziu «Camões, rádio, lista de comandos». A segunda abriu sugestões automáticas, sem reconhecimento explícito da intenção. Estes dois exemplos não medem a qualidade do microfone do Acer.

### Autoteste de voz sem microfone

A amostra [lista.wav](../tests/fixtures/lista.wav) contém apenas a frase «Lista de comandos», sintetizada com Piper 1.9.2 e [Tugão Medium](https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_PT/tug%C3%A3o/medium), convertida para PCM mono de 16 bits a 16 kHz. Com Base Q5_1 em CPU, o autoteste transcreveu «lista de comandos.» e confirmou a intenção de ajuda. Os testes de captação usam sinais artificiais e erros simulados. A causa da falha no Acer continua por medir.

## Alpha 11 · Síntese de voz

Em Linux x86-64 com Python 3.14.10, o [instalador](piper.md) instalou Piper 1.9.2 e ONNX Runtime 1.32.0 num ambiente novo. A amostra do instalador produziu 5,8 s no perfil normal e 6,1 s no perfil calmo. Estes valores são durações de áudio, não tempos de processamento. A síntese é variável. Num segundo ensaio, o leitor do painel enviou áudio PCM mono de 16 bits a 22 050 Hz para um recetor de teste. Os testes automáticos simulam a saída de som e verificam a interrupção antes de iniciar o microfone. Falta medir a latência, a memória e a reprodução física no Acer.

## Alpha 12 · Atualização e biblioteca

Um repositório Git temporário permite repetir a atualização, a tentativa sem alterações, a recuperação do executável anterior e as recusas de um instalador avariado e de alterações locais. O teste confirma a preservação de um ficheiro no diretório de modelos. As bibliotecas simuladas incluem manifestos Steam, uma base SQLite do Lutris, uma lista RetroArch e metadados PS2. Testámos o filtro para três jogadores, a paginação e o isolamento do painel partilhado. Falta validar os caminhos e os jogos reais do Acer.

## Alpha 13 · Estado do Acer e reprodução

Em Linux, o teste do executável instalado consultou o sistema de ficheiros, a memória e o processador. Os testes de sensores simulam leituras de bateria e temperatura, incluindo um sensor de disco que deve ser ignorado. Num barramento D-Bus isolado, um serviço de teste com o nome MPRIS do Spotify publicou estado, faixa e artista. O leitor recebeu os três campos e a consulta de terminal omitiu os metadados. O ensaio com Xvfb verificou a exclusão do modo partilhado e de pedidos compostos e o descarte de respostas tardias.

Os testes do atalho simulam a passagem à conta do quiosque. A saída real do WirePlumber, a sessão Spotify do Acer, as unidades transitórias na TV e a captação de voz continuam por validar no equipamento.

## Alpha 14 · Menu da televisão

Na revisão [9594c54 do ADEGA-OS](https://github.com/imperador1k/ADEGA-OS/commit/9594c5487c53c9d3601f4f3892f40d954ebd8876), passaram 73 testes e a verificação de 50 ficheiros do manifesto. A seleção de ficheiros do distribuidor incluiu o ícone. No Camões passaram 119 testes com ecrã virtual e 11 testes de treino.

Para repetir o [ensaio gráfico](../integrations/README.md#adega-cinematic-0100) com o lançador GTK e o painel Tk instalados numa sessão temporária, executa a partir da raiz do Camões.

```bash
for size in 1280x720 1366x768 1920x1080; do
    SIZE="$size" bash integrations/gtk_trial.sh ../ADEGA-OS || exit 1
done
```

Nas três resoluções, o quinto cartão abriu o painel partilhado. O botão de regresso fechou o processo, ocultou a barra e devolveu o foco ao cartão. O ensaio usa eventos GTK em Xvfb com Xfwm4. A distribuição assinada, o comando físico e a captação de voz no Acer continuam por validar.

## Alpha 15 · Conversa e voz

Os testes em `tests/test_conversation.py` cobrem o pedido com erro de escrita, a seleção explícita, negações, perguntas compostas, o contexto de 60 segundos, o filtro de jogadores, a voz a pedido e o limite da captação. O teste do executável usa uma pasta pessoal temporária.

No ensaio de voz, usei `tests/fixtures/lista.wav` em PCM mono a 16 kHz como saída de captadores simulados, com a entrada analógica indicada pelo Acer. O Whisper Base Q5_1 real em CPU transcreveu «lista de comandos.» e o assistente apresentou o guia. A seleção «1» simulou abrir o Spotify. Este exemplo não mede a precisão com fala espontânea. Faltam o ensaio físico do microfone e a reprodução no Acer.

## Alpha 16 · Aplicações e conversa

Passaram 143 testes com ecrã virtual e 11 testes de treino. Com Flask, OpenSSL e uma cópia local de [Adega na revisão 8760713](https://github.com/imperador1k/Adega/commit/87607132fecea9be60ae5d070af2b4d807ac0a92), o ensaio adicional é `python3 integrations/tv_api_trial.py ../Adega`.

O ensaio usa uma porta local temporária, a implementação de identidade do ADEGA, uma CA e contas temporárias. Verifica a recusa de uma segunda sessão, o pedido de controlo, a entrega de um único pedido YouTube pelo socket Unix, a libertação e a saída. A função final que inicia a aplicação foi simulada. A imagem na TV e a instalação TLS do Acer continuam por verificar.

Testei a geração em CPU com llama.cpp b6500 e dois modelos quantizados. O Qwen3 0.6B Q8 e o Qwen2.5 1.5B Q4_K_M deram respostas por vezes pouco naturais a uma pergunta sobre cinema. Escolhi o primeiro pelo tamanho menor. O ensaio do programa instalado incluiu uma pergunta preparada e duas respostas geradas sobre cinema e comida. Esta amostra não mede a precisão geral em português. A versão do pacote Arch e a latência no Acer não foram validadas.

## Alpha 17 · Assistente integrado

Passaram 153 testes do Camões e 11 do treino. Para repetir o ensaio da API com as dependências indicadas na Alpha 16, executa `python3 integrations/tv_api_trial.py ../Adega`. O painel empacotado comunicou por canais locais com o cliente pessoal. Uma confirmação genérica foi cancelada. Chegaram ao recetor de teste exatamente três ações, para YouTube, volume −5 e faixa seguinte.

Em Linux x86-64 testei o download, a verificação e a execução local do motor CPU b6500 com o Qwen3 0.6B Q8. Ajustei o pedido de classificação após erros em exemplos de vídeos e música. O ensaio final do painel identificou vídeos de gatos, jazz e jogos com amigos e respondeu a uma pergunta de aritmética. Estes exemplos de desenvolvimento não estimam precisão em dados novos. As entradas dessa experiência foram escritas. O microfone físico, a voz na sala, o sudo na instalação real e os efeitos no Acer continuam por verificar.

## Alpha 18 · Arranque a partir de uma pasta privada

Passaram 155 testes do Camões e 11 do treino. Num diretório temporário sem permissões para a conta de teste, o motor portátil b6500 terminou com SIGABRT ao herdar a pasta corrente. O mesmo executável devolveu zero com `cwd="/"`. Mantendo a pasta original inacessível, a instalação de raiz transferiu e verificou o motor, reutilizou o Qwen3 verificado, sugeriu YouTube e respondeu «Dois mais dois é quatro». O ensaio reproduziu a falha em Linux no ambiente de desenvolvimento. A causa concreta no Acer precisa de confirmação no equipamento.

## Alpha 19 · Recusas e repetição

Passaram 160 testes do Camões e 11 do treino. A sequência «olá», «eu nao quero musica», «nenhuma» recebeu respostas locais sem invocar o Qwen. Ao pedir ideias em seguida, a lista excluiu música e a opção 2 passou a corresponder aos jogos. O ensaio do modelo real respondeu corretamente a uma pergunta de aritmética mas usou «Lisbon» em vez de «Lisboa». A melhoria das recusas não garante fluência geral em português europeu.

## Alpha 20 · Efeito observado no quiosque

Passaram 169 testes com ecrã virtual e 11 testes de treino. O Ruff passou. Para repetir o ensaio da Alpha 16 numa sessão Xvfb com xfwm4, Tk e xprop, executa `ADEGA_TEST_XVFB=1 python3 integrations/tv_api_trial.py /caminho/para/ADEGA-OS` com a revisão `8760713` do ADEGA.

O servidor HTTPS e o socket local processaram um lançamento confirmado, uma alteração de volume e um pedido de faixa seguinte. O lançador de teste criou uma janela Tk com classe Firefox ao lado do menu de teste. O painel detetou a nova janela em duas leituras sem divulgar o título. O volume de 25% para 20% foi simulado. O ensaio substitui a passagem entre utilizadores por uma chamada local ao painel.

Neste ambiente, `wmctrl -lx` terminou com SIGSEGV. A leitura por `xprop` funcionou. A disponibilidade de um executável por si só não garante o seu funcionamento. Faltam validar o comando via sudo e systemd no Acer, a página real do YouTube e a saída de áudio.

## Alpha 21 · Identidade TLS do ADEGA

Passaram 174 testes do Camões com ecrã virtual e 11 de treino. O Ruff passou. Para repetir os cinco ensaios HTTPS com OpenSSL e certificados temporários, executa `python -m unittest discover -s tests -p test_tv_tls.py -v`.

Com Python 3.12 e verificação X.509 estrita, o certificado sem Authority Key Identifier reproduziu o erro 85. O servidor local recebeu um único POST tanto com o certificado atual como com a identidade antiga validada. Recebeu zero pedidos HTTP quando faltava a cópia local antiga, quando o número de série divergia apesar da mesma chave ou quando o nome era incorreto.

O ensaio da API ADEGA da Alpha 16 passou com os dois perfis de certificado e lançador simulado. No Acer, a Alpha 20 confirmou X11, Firefox e volume de 25%. A causa exata da falha TLS e a abertura da página na TV continuam por confirmar.

## Alpha 22 · Escolhas em português

Passaram 181 testes do Camões com ecrã virtual e 11 de treino. O Ruff passou. Os sete casos de `python -m unittest discover -s tests -p test_activities.py -v` cobrem os três menus, as posições após recusa, o cancelamento, o prazo de 60 segundos e os pedidos compostos. A voz foi testada com texto já transcrito.

O painel empacotado devolveu as propostas RTP Play, rádio e RetroArch sem carregar o modelo. O ensaio da API com o servidor ADEGA e lançador simulado passou. Ainda falta validar o microfone, a ligação TLS e a abertura real das aplicações no Acer.

## Alpha 23 · Conversa sobre a biblioteca

Passaram 188 testes do Camões com ecrã virtual e 11 de treino. O Ruff passou. Para repetir os sete testes de conversa, executa `python -m unittest discover -s tests -p test_game_dialogue.py -v`. A sequência com 20 entradas sintéticas bloqueia chamadas ao chat e ao classificador.

Num ensaio separado do painel instalado com `--worker`, uma pasta temporária com 20 ficheiros de teste de 32 KiB simulou o inventário PS2. «Mais» avançou de 1–3 para 4–6. A pergunta pelo total devolveu 20 e o pedido seguinte avançou para 7–9. A última página manteve 19–20 quando se pediu mais. Nenhum jogo foi iniciado. A contagem da conta real depende do inventário local.

## Alpha 24 · Referências a jogos

Passaram 196 testes do Camões com ecrã virtual e 11 de treino. O Ruff passou. Para repetir os oito testes específicos, executa `python -m unittest discover -s tests -p test_game_details.py -v`. Incluem títulos repetidos em plataformas diferentes, filtros, mudança de página, expiração e perguntas após recomendações.

Num ensaio do painel instalado com cinco entradas PS2 temporárias, a segunda tinha um intervalo de um a quatro jogadores. A consulta respondeu afirmativamente para dois e negativamente para cinco. Depois de «mais», «e o segundo?» identificou a quinta entrada e assinalou a falta de informação. Não houve pedidos de controlo. O ensaio usou texto e dados sintéticos.

## Alpha 25 · Lançamento de jogos Steam

Passaram 204 testes do Camões e 11 de treino. O Ruff passou. O ensaio `ADEGA_TEST_STEAM=1 python integrations/tv_api_trial.py /caminho/para/Adega` com a branch `feature/camoes-steam` usou HTTPS, conta temporária e socket local com o destino final simulado. «Sim» cancelou e o identificador correto produziu um único pedido de jogo. O ensaio habitual também passou com o servidor anterior.

Passaram 54 testes selecionados do servidor. No ADEGA-OS, 61 testes passaram e 15 testes gráficos foram omitidos na execução sem ecrã. O novo teste GTK passou separadamente em Xvfb com criação de processo simulada. O ensaio rejeitou um título divergente e conferiu os argumentos Steam do jogo válido. Falta a instalação coordenada no Acer e a validação física do arranque e do regresso ao menu.

## Integração Steam · candidato RC10

O diagnóstico do Acer confirmou a identidade TLS antiga, HTTPS em modo real, acesso ao quiosque, X11, Firefox e volume de 25%. A instalação ainda não anuncia suporte ao lançamento de um jogo Steam individual.

A base beta 2 corresponde à revisão 31ff009 da TV com o servidor 8760713. O candidato usa a [TV 4a4a0ac](https://github.com/imperador1k/ADEGA-OS/commit/4a4a0ac2032f1c37bb256e5f00715d9f75387ea6) e o [servidor daefa94](https://github.com/imperador1k/Adega/commit/daefa9429c22b4fdceb40e0669774108061d574e). As partes `os,core` alteram dez ficheiros. O agente incluído na TV confirma a capacidade de lançamento ao servidor por socket local. A versão anterior do agente continua disponível para pedidos tradicionais.

Para repetir o ensaio com Flask e OpenSSL, usa as duas revisões indicadas.

```bash
PYTHONPATH="" python integrations/tv_api_trial.py ../Adega
ADEGA_TEST_STEAM=1 python integrations/tv_api_trial.py ../Adega ../ADEGA-OS
```

Ambos os ensaios passaram com o processo final simulado. No primeiro, o agente antigo manteve a capacidade Steam desativada. No segundo, a consulta confirmou o novo agente e o pedido chegou uma única vez. No ADEGA-OS passaram 64 testes e ficaram de fora 16 testes gráficos. No Adega passaram os 54 testes selecionados do servidor, 12 de atualização e um de rotação de chave.

O ensaio separado de instalação reconstruiu os ficheiros da RC10 a partir das duas primeiras distribuições beta. Usou uma chave descartável, uma pasta temporária e serviços simulados. A aplicação da beta 3, a reversão manual e a recuperação de uma falha de ativação passaram. O candidato de distribuição continua sem assinatura do proprietário. Faltam verificar o Windows, os serviços no Acer e a abertura real de um jogo.

## Alpha 26 · Chamada por voz no assistente SSH

Passaram 219 testes do Camões e 11 de treino. O Ruff passou. Os 15 testes em `tests/test_call.py` cobrem a seleção das frases, a paragem, o prazo, o fecho do canal SSH, as seis tentativas e o fim da escuta antes de confirmar uma ação. A captura nestes testes é simulada.

Para repetir o ensaio sintético, instala a voz Piper Tugão no perfil calmo, FFmpeg e whisper-cli. Executa `PYTHONPATH=src python benchmarks/call.py ~/.local/share/camoes/models/ggml-base-q5_1.bin`. Cada configuração recebe quatro pedidos dirigidos ao Camões, três controlos sem chamada e um pedido de paragem. Os resultados da tabela usam a transcrição completa dos quatro pedidos, sem contar a paragem.

| Pistas no Whisper Base Q5_1 | Pedidos transcritos corretamente | Ativações indevidas nos controlos |
|---|---|---|
| Sem pistas | 0 de 4 | 0 de 3 |
| Contexto de /voz com o nome | 2 de 4 | 1 de 3 |
| Contexto de /escuta sem o nome | 1 de 4 | 0 de 3 |

Com o nome nas pistas, «Abre o YouTube» tornou-se «Camões, YouTube». Retirámos o nome das pistas da escuta. O pedido reconhecido foi «Camões, lista de comandos». Noutra passagem com silêncio antes e depois, o modelo produziu «listas de comandos», variante também aceite. As frases de paragem toleram o nome mal reconhecido quando terminam em «para de ouvir». Usar Ctrl+C se o reconhecimento falhar.

A amostra é pequena e sintética. O ensaio não mede a precisão para a voz do utilizador, o ruído da televisão ou a tampa fechada. Falta a validação física no Acer.

## Alpha 27 · Duração da transcrição

Reutilizámos os oito áudios sintéticos da Alpha 26, em PCM mono a 16 kHz. Para repetir a comparação, gera cada frase de `benchmarks/call.py` uma vez com `synthesize`, ordena por comprimento da frase e depois pelo texto e usa os mesmos áudios em cada ronda. Mede com `time.monotonic()` a duração de cada chamada a `transcribe` com `context="call"` e `fast=True`, acrescentando `-ac 384`, `-ac 512` ou `-ac 0` ao whisper-cli. Inclui o carregamento do modelo Base Q5_1. Uma execução por ficheiro e configuração no ambiente de desenvolvimento.

| Contexto de áudio | Mediana | Pedidos corretos | Ativações indevidas |
|---|---|---|---|
| 384 | 1,82 s | 1 de 4 | 0 de 3 |
| 512 | 1,86 s | 0 de 4 | 0 de 3 |
| Predefinido (0) | 6,66 s | 1 de 4 | 0 de 3 |

A frase de paragem foi identificada nas três rondas. Com 384 houve repetições extensas em dois áudios. Mantivemos o contexto predefinido. Esta amostra não permite estimar a precisão em uso normal.

Num ensaio separado com o painel instalado, simulámos a entrada analógica com 300 ms de silêncio, a frase sintética «Camões, lista de comandos» e silêncio até perfazer sete segundos. O Whisper reconheceu a frase em 7,5 s após a captura. Falta medir a captação e a latência no Acer físico.
