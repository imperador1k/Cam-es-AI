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

## Alpha 2 · Contrastes e separação por família

[contrast.csv](contrast.csv) acrescenta 190 frases sintéticas com um quarto campo, `family`. As 85 frases de treino incluem 35 pedidos e 50 negativos. A calibração recebe 20 pedidos e 20 negativos. A avaliação reservada recebe 35 pedidos e 30 negativos. No total, há 1 330 exemplos de treino e 310 de avaliação, incluindo as divisões anteriores.

O carregador recusa textos repetidos após normalização em qualquer ficheiro e impede que uma família declarada no novo CSV apareça em duas divisões. As famílias do material histórico não foram anotadas retroativamente. A separação por família aplica-se apenas ao novo ficheiro.

O conjunto reservado inclui convites, elipses, perguntas sobre o sistema, citações, proibições e pedidos de aconselhamento. As etiquetas seguem uma interpretação assumida e algumas frases são ambíguas. Depois da publicação, estes exemplos passam a integrar o histórico de regressão. Uma nova decisão de produto requer dados inéditos.

## Alpha 3 · Conversa em torno de uma ação

A extensão de contrast.csv acrescenta 36 pedidos, 40 negativos de treino e 40 exemplos de avaliação na divisão `challenge`. Os pedidos de treino exprimem desejos e instruções diretas. Os negativos incluem explicações, citações, recusas e observações. As novas famílias de avaliação cobrem cortesia, contexto, intenção futura e atribuição de uma ação. As famílias são separadas por identificador e os dados permanecem sintéticos.

O laboratório reúne agora 1 406 exemplos de treino e 350 para validação, calibração e avaliação. A divisão `challenge` já foi consultada para melhorar a gramática local. Deve passar a servir para regressão.

## Alpha 4 · Tipos de enunciado

[speech.csv](speech.csv) contém 54 grupos sintéticos com uma ordem, uma pergunta informativa, uma observação e uma negação por grupo. O separador é o ponto e vírgula. As etiquetas correspondem à finalidade da frase. Uma pergunta de cortesia que pede uma ação pertence a `command`.

Há 168 exemplos de treino em sete famílias e 48 de teste em duas famílias reservadas, cinema e rede. O carregador verifica repetições e separação por família neste ficheiro. O ensaio é autónomo e não soma estes exemplos às 36 classes do treino histórico. A base de correções pessoais não faz parte dos dados públicos.

## Alpha 8 · Sala e temas de avaliação

[room.csv](room.csv) contém 74 casos sintéticos de regressão com campos separados por ponto e vírgula. Cada linha começa numa sessão nova. Quando existe, o campo `context` é o pedido anterior. O campo `action` identifica uma operação ou um estado da sessão e `argument` especifica o valor esperado. As 44 situações de pedido e 30 situações de recusa servem para testar regras. Não entram no treino.

Acrescentámos 24 grupos de quatro frases a `speech.csv` para treino e 12 para a divisão `unseen`. O laboratório usa 264 frases de treino, 48 de regressão histórica e 48 de novos temas. As famílias ficam separadas entre divisões deste CSV. A comparação de duplicados ignora acentos e pontuação. Nenhum exemplo provém de gravações ou correções pessoais.

## Alpha 9 · Ensaio posterior

[pilot.csv](pilot.csv) contém oito grupos sintéticos de sala com quatro enunciados cada. Foi criado após o ajuste neuronal da Alpha 9. O carregador verifica repetições face a todas as divisões de speech.csv após normalização. As frases usam temas próximos do treino. A etiqueta descreve o tipo de enunciado. Por exemplo, «Põe o volume nos vinte e tal» é uma ordem incompleta que exige esclarecimento. O ensaio não mede a precisão da transcrição nem a capacidade de executar a ordem.
