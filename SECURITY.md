# Segurança e privacidade

Esta versão funciona em simulação. Não executa processos a partir de pedidos, não escuta o microfone, não expõe portas e não conserva um histórico persistente da sessão. O terminal pode guardar comandos no histórico da shell. Para pedidos privados, usa o modo interativo.

O laboratório grava previsões e textos dos conjuntos de avaliação. A experiência MiniLM transfere o encoder e o tokenizador de uma revisão fixa e verifica os respetivos resumos SHA-256. A inferência dos exemplos é local. Não publiques gravações, credenciais, dados pessoais ou relatórios com pedidos privados.

Uma previsão, uma palavra de ativação ou uma confirmação textual nunca concedem acesso ao sistema. Não ligar a saída do simulador diretamente a uma shell nem ao adaptador Linux. A autorização deve continuar sob controlo da infraestrutura ADEGA.
