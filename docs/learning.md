# Ensinar o CAMÕES no próprio computador

[Início](../README.md) / [Documentação](README.md) / Aprendizagem pessoal

A personalização está disponível em `camoes --chat`. Funciona offline com Python e SQLite. A sessão normal em JSON não consulta correções pessoais.

## Primeira sessão

1. Escreve **Põe a minha seleção favorita**. Se a frase for desconhecida, o assistente recusa o pedido.
2. Escreve **/corrigir** e, quando aparecer o campo de correção, escreve **abre o Spotify**. Em alternativa, usa **/ensinar** para introduzir os dois textos diretamente.
3. Confere o par apresentado. Responde **sim** para guardar esse exemplo localmente. Enter ou outra resposta não guarda o par.
4. Usa **/rever**. Marca **t** para incluir no próximo treino, **v** para reservar para avaliação ou **a** para apagar. Enter mantém o registo pendente.
5. Usa **/treinar**. Examina a comparação e responde **sim** para ativar a nova versão. Se ainda não houver exemplos de avaliação, o programa avisa que a qualidade é desconhecida.
6. Repete a frase. O CAMÕES pergunta «Queres dizer “abre o spotify”?». Só depois de responderes **sim** aparece o plano simulado.

O consentimento para guardar um exemplo, a decisão de o incluir no treino e a confirmação de uma sugestão são independentes. Abrir uma aplicação em simulação não inicia reprodução nem altera o computador.

## Sessões seguintes

| Comando | Efeito |
|---|---|
| `/corrigir` | Usa a última frase escrita, disponível em memória até à frase ou comando seguinte |
| `/ensinar` | Recolhe uma frase espontânea e o comando esperado |
| `/listar` | Mostra número, estado, frase e correção no terminal |
| `/rever` | Revê apenas os registos pendentes |
| `/treinar` | Ajusta o índice com todos os exemplos aprovados e propõe ativação |
| `/repor` | Troca o conjunto ativo pelo anterior. Repetir volta a trocar |
| `/apagar` | Remove um registo de todos os conjuntos pelo número mostrado em /listar |
| `/limpar` | Apaga todos os exemplos após escrever APAGAR |
| `/ajuda` | Mostra os comandos disponíveis |

Os comandos de gestão interrompem o diálogo pendente. Um exemplo já revisto pode ser corrigido apagando-o e submetendo o par certo. Só a versão imediatamente anterior fica disponível. Ao retomar o treino, os exemplos aprovados continuam elegíveis mesmo depois de uma reversão. Para excluir definitivamente um deles, usa `/apagar`.

## Como avaliar

Reserva com **v** outras maneiras de expressar o mesmo pedido. Por exemplo, ensina «põe a minha seleção favorita» e avalia «põe a seleção favorita». Reserva também comentários semelhantes e indica **ignorar** como resultado esperado. Não reutilizes a mesma frase para treino e teste. O programa recusa duplicados após normalização.

A comparação mostra dois números para cada modelo. O primeiro conta as interpretações corretas, incluindo recusas esperadas. O segundo conta sugestões erradas. Um pedido válido recusado reduz os acertos. Se o candidato perder acertos ou aumentar as sugestões erradas, a ativação é bloqueada. Esta comparação mede o índice pessoal isolado. A gramática, o contexto e as permissões ainda podem bloquear uma sugestão.

## Funcionamento e limites

Cada exemplo associa uma expressão a um comando validado ou a `ignorar`. O modelo usa o vizinho mais próximo em vetores TF-IDF de sequências de três caracteres. O treino recalcula a importância das sequências a partir do conjunto aprovado. As versões guardam a participação dos exemplos no índice. Os vetores são reconstruídos em memória quando necessários.

Uma correspondência exata tem prioridade. Para uma frase desconhecida, o cosseno tem de atingir 0,78 e a vantagem sobre uma correção diferente deve ser pelo menos 0,10. Estes valores são escolhas experimentais. Frases com grafia semelhante tendem a funcionar melhor do que paráfrases com vocabulário totalmente diferente. Uma regra já reconhecida só pode ser corrigida com a frase exata normalizada.

A expressão de origem deve ser curta, com pelo menos duas palavras. O filtro exclui várias negações, referências temporais, comandos compostos, números e sinais de pergunta. A correção deve ser uma operação simples do catálogo permitido. Fecho, terminal, manutenção e comandos arbitrários ficam fora da aprendizagem. A sugestão expira ao fim de 60 segundos ou após o turno seguinte e volta a ser verificada antes da simulação.

## Privacidade

Os exemplos são guardados em `$XDG_DATA_HOME/camoes/feedback.sqlite3`, ou em `~/.local/share/camoes/feedback.sqlite3` por defeito. A base contém texto legível e usa permissões 0600 em Linux. O processo não transmite os exemplos ao GitHub, ao Kaggle ou a um serviço remoto. Guarda apenas frases que possas manter nesse computador. Os filtros não detetam todos os dados pessoais. A eliminação local não apaga cópias de segurança externas.

## Na sala

O [painel](sala.md) permite corrigir e rever com o comando. A aplicação e o volume habituais ficam na mesma base de dados, separados dos exemplos. A preferência é comum a quem usar a mesma conta local. No modo `--chat`, `/limpar` elimina também a preferência. Após confirmação, `/exportar` imprime apenas contagens por intenção aprovada em JSON, sem frases, argumentos, datas ou identificadores. As contagens podem revelar hábitos. Não permitem reconstruir um conjunto de treino personalizado.
