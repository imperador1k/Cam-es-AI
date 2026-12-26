# Avaliação experimental

[Documentação](README.md) / Resultados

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
