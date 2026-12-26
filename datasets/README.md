# Dados experimentais · 0.8

[Início](../README.md) / Dados

Cada linha representa um exemplo sintético. Os campos são `split` (divisão), `label` (etiqueta histórica) e `text` (frase). A versão dos ficheiros é identificada pelo commit e pelos resumos em [metrics.json](../docs/results/metrics.json).

| Divisão | Linhas | Origem e finalidade |
|---|---:|---|
| train | 1 245 | Frases base de dados.json da 0.7, sem multiplicação por fórmulas de cortesia |
| validation | 80 | Validação histórica reconstruída por dados.py |
| regression | 80 | Teste histórico já consultado durante o desenvolvimento |
| probe | 45 | Sondagens sintéticas novas, uma por etiqueta positiva e dez negativas |

As primeiras três divisões estão em [commands.csv](commands.csv). As sondagens estão em [probes.csv](probes.csv). O carregamento verifica etiquetas, cobertura das classes e repetições após normalização. Um número isolado é substituído por «numero» para classificar a intenção. O simulador preserva o valor original.

Os exemplos partilham vocabulário e construções. Não há separação garantida por família linguística nem amostras humanas independentes. As etiquetas medem intenção e não disponibilidade de aplicações ou autorização. Para o próximo conjunto, registar família, proveniência, entidades, contexto e decisão esperada antes de separar as divisões.
