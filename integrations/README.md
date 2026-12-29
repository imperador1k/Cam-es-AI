# Ligação ao ADEGA

Estas alterações são opcionais. O repositório CAMÕES contém os patches de menu e um [guia opcional para a sessão X11](../docs/acer.md). A sua instalação no painel não modifica os projetos externos.

| Projeto e revisão testada | Alteração |
|---|---|
| [Adega](https://github.com/imperador1k/Adega/commit/df83344847e3fc4f628cd862a33e6016a1a620e9) | [android.patch](android.patch) acrescenta **Abrir CAMÕES na TV** às opções do Remote e reconhece o identificador no serviço |
| [ADEGA-OS](https://github.com/imperador1k/ADEGA-OS/commit/defcbdc287d131c13272de5904ca6844c90fa3c1) | [os.patch](os.patch) regista o painel no lançador GTK e no adaptador |

## Verificar os patches antigos em cópias de desenvolvimento

A partir da raiz do CAMÕES, com os três projetos em pastas vizinhas nas revisões acima e sem alterações locais, verifica os dois patches antes de os aplicar.

```bash
git -C ../Adega apply --check "$PWD/integrations/android.patch"
git -C ../ADEGA-OS apply --check "$PWD/integrations/os.patch"
git -C ../Adega apply "$PWD/integrations/android.patch"
git -C ../ADEGA-OS apply "$PWD/integrations/os.patch"
python3 integrations/check.py ../Adega ../ADEGA-OS
```

O ensaio em Linux cria uma base de dados temporária, autentica uma conta de teste e adquire o controlo. Verifica a rejeição de uma geração incorreta e de argumentos extra. Envia um pedido autorizado pelo socket Unix privado para uma janela simulada. Não inicia aplicações no computador. Para desfazer apenas os patches usa os mesmos comandos de aplicação com `git apply -R`.

## Ativação no equipamento

Instala o painel na conta que executa o lançador do quiosque. O caminho fixo é `~/.local/bin/camoes-sala --shared`. Compila a aplicação Android com o SDK 37 e publica o serviço e o lançador correspondentes no ambiente de teste do ADEGA. A compilação local do Android ficou bloqueada na resolução do plugin Gradle Foojay 1.0.0. A sintaxe Kotlin passou na análise do compilador. Não foi gerado APK.

No Android, o botão usa a ação existente `app.launch` com o identificador `camoes`. Exige controlo ativo de OWNER ou ADMIN. O serviço continua responsável pela autorização. Fecha a aplicação ativa antes de abrir o painel. A confirmação de envio não comprova que a janela ficou visível.

O modo partilhado só permite consultar os comandos e simular pedidos por texto ou pelas teclas. A aplicação Android pode delegar teclas e ponteiro a convidados. Por isso, o painel partilhado não abre o microfone, o histórico de correções ou as preferências. Usa a sessão pessoal para voz e aprendizagem. Não há transmissão do microfone do telemóvel.

## ADEGA Cinematic 0.10.0

A [branch da Alpha 14](https://github.com/imperador1k/ADEGA-OS/tree/feature/camoes-alpha14) já inclui o cartão, o ícone, os testes e o manifesto. Nesta branch não voltes a aplicar o patch. Para testar com uma cópia local de confiança usa `bash integrations/gtk_trial.sh ../ADEGA-OS` na raiz do Camões. Requer Linux, Python com Tk, GTK 3 e PyGObject no Python do sistema, Xvfb, xauth, D-Bus, Xfwm4 e wmctrl. O ensaio instala o painel numa pasta temporária e inicia uma sessão gráfica isolada. Para guardar imagens com ImageMagick, define `CAMOES_SCREENSHOTS` com o caminho absoluto de uma pasta existente.

A sessão com atualização por versões carrega o lançador de `/opt/adega-update/runtime/current/tv`. O antigo `os.patch` destina-se ao lançador 0.9.6. Para Cinematic, a referência é [31ff009](https://github.com/imperador1k/ADEGA-OS/tree/31ff00911e169013d971aea5a96a45cea0d0f17a). O [patch do catálogo](cinematic.patch) acrescenta o guia partilhado como quinto cartão em **Ouvir**. Preserva as oito posições de Início, o modo de manutenção e a verificação de disponibilidade. Não altera permissões do Android.

Na raiz do Camões, `python3 scripts/cinematic.py` compara o lançador, o ecrã, o catálogo e, na versão integrada, o ícone sem importar o código do ADEGA. Na sessão do quiosque, acrescenta `--voice-test` para dizer «Lista de comandos». O microfone abre até sete segundos e o áudio fica em memória. O terminal omite a transcrição do microfone. Em caso de dúvida, o guia também pode aparecer automaticamente. O teste nunca inicia Spotify ou jogos.

Aplica o patch apenas numa cópia de desenvolvimento da revisão de referência. Na raiz do Camões, usa `git -C ../ADEGA-OS apply --check "$PWD/integrations/cinematic.patch"` e depois o mesmo comando sem `--check`. Valida o menu e o regresso ao quiosque antes de preparar uma nova versão do ADEGA. Não edites a árvore ativa nem o apontador `current`.
