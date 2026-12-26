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

## Executar no Kaggle

1. Importar [CAMOES_KAGGLE.ipynb](../notebooks/CAMOES_KAGGLE.ipynb) num notebook Python.
2. Escolher CPU, ativar Internet e executar **Run All**. Os dados e o código seguem no notebook.
3. Confirmar a verificação de 205 previsões e descarregar `/kaggle/working/CAMOES_08_resultados.zip`.
4. Se a transferência for interrompida, remover apenas o ficheiro de cache identificado pelo erro de integridade e repetir a célula de treino. A regressão logística reinicia integralmente.

As células Python foram executadas localmente com dependências já instaladas. A instalação e os tempos na infraestrutura Kaggle continuam por validar. Para regenerar depois de modificar dados ou módulos, executar `python training/notebook.py` na raiz.

## O que guardar

O ZIP inclui métricas, previsões por frase, manifesto SHA-256, parâmetros lineares NPZ e vocabulários TF-IDF com IDF em JSON. Para usar o modelo TF-IDF descompactado, indicar a pasta a `training/predict.py`. A cabeça MiniLM exige o encoder da revisão definida em [encoder.py](encoder.py). O ZIP não transporta os pesos externos.

O treino usa regressão logística com pesos de classe equilibrados e C igual a 10. A representação TF-IDF combina palavras, pares de palavras e n-gramas de caracteres de 3 a 5. Na experiência de transferência, o encoder quantizado permanece congelado. A média dos tokens válidos é normalizada pela norma L2. Só se treina o classificador final. Os dois métodos usam a mesma normalização e apenas o treino ajusta o vocabulário TF-IDF.

[Resultados e limitações](../docs/evaluation.md) · [Dados](../datasets/README.md)
