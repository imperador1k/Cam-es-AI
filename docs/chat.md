# Conversa local no Acer

[Início](../README.md) · [Atalho SSH](atualizar.md) · [Controlo da TV](televisao.md)

## Sem descarregar modelos

Em `~/camoes conversar`, pergunta «Consegues dizer-me o que posso fazer agora?». O Camões sugere vídeo, música, jogos ou uma consulta de memória. Experimenta responder «jogar» ou «ouvir». A seleção vale por 60 segundos. A lista dos jogos depende do inventário local.

## Chat livre experimental

Com o atalho da Alpha 16 instalado, confirma se tens o programa `llama-completion` do pacote [llama-cpp](https://archlinux.org/packages/extra/x86_64/llama-cpp/) no Arch. Se faltar, instala-o numa sessão de manutenção do Acer com o sistema atualizado. O comando de instalação é `sudo pacman -S --needed llama-cpp`.

```bash
~/camoes inteligencia
~/camoes chat
```

O primeiro comando transfere uma vez o [Qwen3 0.6B Q8](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF), cerca de 639 MB, e verifica o SHA-256. O segundo permite conversar sem Internet. O modelo fica em `~/.local/share/camoes/models` na conta do quiosque. Pode demorar dezenas de segundos a responder. A geração usa duas threads de CPU e termina após cada resposta. Evita correr jogos pesados em simultâneo nos 4 GB do Acer.

| Escreve | Resultado |
|---|---|
| `/chat` | Muda para a conversa livre e limpa o contexto |
| `/limpar` | Esquece o contexto atual |
| `/comandos` | Volta às consultas e simulações |
| `/voz` | Grava uma frase no Acer com Whisper instalado |
| `/tv` | Termina a conversa e inicia o comando autenticado da TV |
| `/sair` | Termina o programa |

A pergunta sobre o que fazer agora tem uma resposta preparada também no chat. As restantes perguntas livres seguem para o modelo, que recebe excertos das últimas duas trocas em memória. O histórico visual pode ficar no terminal SSH. Não introduzas segredos no chat.

O modelo pode errar, usar expressões brasileiras ou afirmar que fez algo. A resposta é apenas texto. Para consultar o estado real usa `/comandos`. Para abrir aplicações usa `/tv`. O chat não executa comandos, não pesquisa na Internet e não aprende automaticamente com o histórico.
