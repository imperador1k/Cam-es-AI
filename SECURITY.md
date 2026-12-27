# Segurança e privacidade

Esta versão funciona em simulação. Não executa os planos, não expõe portas e não conserva um histórico persistente da sessão. O botão Falar inicia arecord no Acer. O whisper-cli recebe o áudio em memória no Linux. A opção --speak usa espeak-ng. Instala binários e modelos de confiança. A transcrição de --audio aparece no terminal. O terminal pode guardar comandos no histórico da shell. Para pedidos privados, usa o modo interativo.

A recolha no painel ou por `/ensinar` ou `/corrigir` depende de consentimento por exemplo. A [base SQLite local](docs/learning.md) guarda os pares em texto legível. Não introduzir segredos. A revisão e a ativação são manuais. O modo JSON não utiliza dados pessoais. Nunca adicionar ficheiros SQLite ou cópias de segurança ao Git.

O laboratório grava previsões e textos dos conjuntos de avaliação. A experiência MiniLM transfere o encoder e o tokenizador de uma revisão fixa e verifica os respetivos resumos SHA-256. A inferência dos exemplos é local. Não publiques gravações, credenciais, dados pessoais ou relatórios com pedidos privados.

Uma previsão, uma palavra de ativação ou uma confirmação textual nunca concedem acesso ao sistema. Não ligar a saída do simulador diretamente a uma shell nem ao adaptador Linux. A autorização deve continuar sob controlo da infraestrutura ADEGA.

A opção `--wake` ativa o microfone repetidamente para deteção local até ser pausada ou fechada. Uma falsa ativação pode enviar a frase seguinte ao Whisper local. O áudio da captura permanece em memória. A deteção não identifica o falante. Só um anfitrião que forneça explicitamente o motor e a sessão do ADEGA pode disponibilizar os [controlos manuais](docs/architecture.md#botões-manuais-do-adega). Nunca partilhes o token em argumentos ou registos.

Ao abrir pelo lançador partilhado, usa `--shared` para excluir a memória pessoal e a captura de voz. O modo partilhado restringe a interface da aplicação. O isolamento da conta e o controlo de outros processos e janelas continuam sob responsabilidade do sistema operativo. O instalador só substitui o executável identificado como CAMÕES e valida o modelo Q5_1 por SHA-256.

Na Alpha 13, o painel pessoal pode consultar métricas locais, o volume e metadados de reprodução do Spotify. O relatório de estado por SSH exclui título e artista. Os metadados são apenas texto para apresentação ou leitura. O acesso MPRIS usa propriedades fixas e desativa o arranque automático. O atalho `microfone` inicia uma captação local explícita de sete segundos. Os atalhos `estado` e `testar` não ativam o microfone.
