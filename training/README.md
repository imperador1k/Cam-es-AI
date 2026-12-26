# Laboratório de classificação

[Início](../README.md) / Experiências

O laboratório mantém as 36 etiquetas históricas para permitir comparações. O simulador trata aplicações como argumentos. As duas representações têm objetivos diferentes.

## Executar em CPU

Na raiz do projeto, com o ambiente virtual ativo, instala as dependências da experiência pretendida.

```bash
python -m pip install -e '.[training]'
OPENBLAS_NUM_THREADS=1 python training/train.py
python training/verify.py artifacts
python training/predict.py artifacts "Queria ouvir rádio"
```

Para comparar com o MiniLM, num processador x86 com AVX2, executa também o segundo fluxo.

```bash
python -m pip install -e '.[training,encoder]'
OPENBLAS_NUM_THREADS=1 python training/train.py --encoder artifacts/cache
python training/verify.py artifacts
```

A primeira execução com encoder requer Internet. O modelo e o tokenizador ocupam cerca de 122 MiB em disco. Para evitar substituir métricas de uma experiência anterior, indica outra pasta com `--out` e passa essa pasta ao verificador.

## Afinar o detetor de pedidos

Depois do treino TF-IDF, usa Python 3.12 num ambiente de laboratório com PyTorch e executa os comandos seguintes. A primeira execução transfere os pesos de base. A deteção usa uma GPU CUDA disponível ou CPU. O ajuste de quatro épocas atualiza os dois últimos blocos e a cabeça binária por defeito. A opção --depth permite escolher 1, 2 ou 4 blocos. O relatório regista a profundidade e o pico de memória alocada pelo PyTorch em CUDA.

```bash
python -m pip install -e '.[training,encoder,finetune]'
python training/finetune.py
python training/verify.py artifacts
python training/finetune.py --text "A rádio está a funcionar"
```

O último comando reabre os pesos ajustados e mostra a previsão bruta, pontuação do detetor, limiar e classe final. Nunca executa ações. O ZIP atualizado inclui detector.safetensors, detector.json e detector.csv. O modelo base é necessário para inferência. A cache fica em artifacts/cache. O encoder deriva de [MiniLM multilingue](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2), sob Apache 2.0. O primeiro arranque requer Internet. Uma nova execução de train.py substitui o ZIP, pelo que o ajuste deve ser o último passo.

## Executar no Kaggle

1. Importar [CAMOES_KAGGLE.ipynb](../notebooks/CAMOES_KAGGLE.ipynb) num notebook Python.
2. Escolher CPU ou uma T4, ativar Internet e executar **Run All**. Os dados e o código seguem no notebook.
3. Confirmar a verificação de 350 previsões e descarregar `/kaggle/working/CAMOES_08a9_resultados.zip`.
4. Se a transferência for interrompida, remover apenas o ficheiro de cache identificado pelo erro de integridade e repetir a célula de treino. Cada etapa reinicia integralmente se for interrompida. Reservar cerca de 600 MiB para a cache de modelos e espaço adicional para as dependências.

Em CPU corre a experiência de dois blocos. Quando CUDA está disponível, a terceira etapa executa sequencialmente 1, 2 e 4 blocos na mesma GPU, com diretórios separados. Descarregar os três ficheiros `CAMOES_08a9_depth_N.zip` para comparar profundidades. O ficheiro `CAMOES_08a9_resultados.zip` replica a configuração de dois blocos. A métrica de memória CUDA corresponde às alocações PyTorch e exclui memória do sistema e do controlador.

O treino das referências também gera `speech.json` e `speech.csv` para o ensaio de quatro classes. Nenhum comando do laboratório lê a base SQLite de aprendizagem pessoal.

As células Python foram executadas localmente com dependências já instaladas. A instalação e os tempos na infraestrutura Kaggle continuam por validar. Para regenerar depois de modificar dados ou módulos, executar `python training/notebook.py` na raiz.

## O que guardar

O ZIP inclui métricas, previsões por frase, manifesto SHA-256, parâmetros lineares NPZ e vocabulários TF-IDF com IDF em JSON. Para usar o modelo TF-IDF descompactado, indicar a pasta a `training/predict.py`. A cabeça MiniLM exige o encoder da revisão definida em [encoder.py](encoder.py). O ZIP não transporta os pesos externos.

O treino usa regressão logística com pesos de classe equilibrados e C igual a 10. A representação TF-IDF combina palavras, pares de palavras e n-gramas de caracteres de 3 a 5. Na experiência de transferência, o encoder quantizado permanece congelado. A média dos tokens válidos é normalizada pela norma L2. Só se treina o classificador final. Os dois métodos usam a mesma normalização e apenas o treino ajusta o vocabulário TF-IDF.

[Resultados e limitações](../docs/evaluation.md) · [Dados](../datasets/README.md)

### Alpha 8

O classificador de enunciados acrescenta ao TF-IDF de caracteres um segundo vetor com palavras e pares das duas primeiras palavras. O ficheiro `speech.json` separa as métricas de `test` e `unseen` dentro de cada método. A coluna `consensus` de `speech.csv` mostra se todos os métodos executados previram uma ordem. Confirma `consensus.methods` antes de comparar experiências. Sem `--encoder`, apenas os dois métodos TF-IDF participam. A verificação de 350 previsões em `verify.py` corresponde à tarefa histórica de 36 etiquetas.

## Alpha 9 · Classificação neuronal de enunciados

Com as dependências de treino e de ajuste instaladas, executa na raiz do projeto os comandos seguintes. A primeira execução precisa da cache do MiniLM indicada em `encoder.py` ou de acesso à Internet para obter os ficheiros verificados.

```bash
python training/neural.py --depth 2
python training/pilot.py
python training/neural.py --text "Não abras o Spotify"
```

O primeiro comando grava pesos parciais e métricas em `artifacts/neural`. O segundo recarrega os pesos em CPU, exige a reprodução das 96 previsões e junta o ensaio posterior de 32 frases ao ZIP. Se houver divergência, verifica a versão das bibliotecas e o dispositivo antes de interpretar os resultados. O terceiro comando mostra a classe e pontuações softmax sem executar a frase.

No Kaggle guarda também `CAMOES_08a9_enunciados.zip`. Este arquivo contém os dois blocos ajustados, a camada final, as previsões, os resultados e o manifesto. Para reutilizá-lo, extrai-o para uma pasta dedicada e passa essa pasta em `--out` ao comando com `--text`. É necessário o modelo base da revisão indicada no código. As quatro classes são `command`, `question`, `conversation` e `negation`. A pontuação não representa uma autorização ou uma probabilidade calibrada de acerto.

## Verificar o ZIP rápido

O [notebook rápido da Alpha 9](../notebooks/CAMOES_KAGGLE_RAPIDO.ipynb) é uma cópia fixa da experiência em CUDA. Usa duas camadas, omite a comparação ONNX e gera um único `CAMOES_RESULTADOS.zip`. O gerador do notebook completo mantém-se independente.

Num computador de desenvolvimento com Python 3.12 e ambiente virtual, usa o ZIP original, sem extrair. Na primeira execução, o verificador descarrega a revisão do MiniLM usada no treino. Para usar uma cópia local, acrescenta `--cache /pasta/do/modelo`.

```bash
python -m pip install -e '.[training,finetune]'
python training/replay.py CAMOES_RESULTADOS.zip
```

O verificador confere os manifestos e repete as previsões numa pasta temporária. Compara as decisões e aceita pequenas diferenças numéricas nas pontuações do detetor. Usa apenas arquivos de origem conhecida, pois os manifestos internos não autenticam o remetente. O processo não treina nem instala modelos no painel. [Comparação com CPU](../docs/evaluation.md#alpha-9--kaggle-rápido)
