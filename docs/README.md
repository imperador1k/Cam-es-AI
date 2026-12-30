# Guia técnico

[Início](../README.md) / Documentação

| Objetivo | Leitura |
|---|---|
| Conversar e agir no mesmo terminal | [Assistente](assistente.md) |
| Abrir aplicações com confirmação | [Comando da TV](televisao.md) |
| Conversa livre e sugestões | [Chat local](chat.md) |
| Atualizar, voltar atrás e consultar jogos | [Atalho SSH](atualizar.md) |
| Diagnosticar por SSH e testar o guia X11 | [Ensaio no Acer](acer.md) |
| Ouvir as respostas em português europeu | [Piper e eSpeak NG](piper.md) |
| Instalar no Acer | [Instalação e ensaio](sala.md#instalar-e-testar-no-acer) |
| Ligar Android e ADEGA OS | [Patches e teste local](../integrations/README.md) |
| Usar a TV, o comando e a voz | [Sala](sala.md) |
| Ensinar expressões pessoais | [Aprendizagem local](learning.md) |
| Seguir um pedido até à resposta | [Arquitetura e contratos](architecture.md) |
| Comparar o classificador e a sessão | [Avaliação](evaluation.md) |
| Reproduzir as experiências | [Laboratório](../training/README.md) |
| Consultar a origem das frases | [Dados](../datasets/README.md) |
| Analisar a fronteira com o sistema operativo | [Segurança](../SECURITY.md) |

## Estado da versão 0.8.0a25

| Área | Estado | Próxima verificação |
|---|---|---|
| Observação da TV | Ensaio com X11 virtual e volume simulado | [Confirmar no Acer](televisao.md) |
| Aprendizagem pessoal | Testada com exemplos sintéticos | Validar com frases espontâneas e consentidas |
| Interpretação textual e contexto | Testados em simulação | Pedidos espontâneos de vários falantes |
| TF-IDF, MiniLM e detetor afinado | Executados em CPU | Reduzir as rejeições de pedidos válidos |
| Notebook | Versão rápida executada em CUDA e verificada em CPU | Validar a comparação completa de profundidades |
| Integração ADEGA | Sessão temporária e socket Unix testados | Compilar Android e testar o lançador no Acer |
| Voz e desempenho no Acer | Por medir | Botão de voz, ruído ambiente, RAM e latências com jogos |

## Ordem de desenvolvimento

1. Reservar uma avaliação inédita por famílias e medir acertos de intenção **e** argumentos. Corrigir falsos positivos antes de ligar previsões à conversa.
2. Distinguir as aplicações mencionadas do estado observado no equipamento. Um plano sensível ou incompleto deve ficar sem efeitos.
3. Testar um adaptador ADEGA em modo de pré-visualização, com autorização existente e tratamento de falhas parciais.
4. Medir a utilização de CPU e memória no Acer antes de acrescentar reconhecimento contínuo. Começar com áudio por botão.

A licença de distribuição do projeto está por definir. Os modelos externos mantêm as licenças de origem.
