# Acer · Primeiro ensaio por SSH

[Início](../README.md) / [Integração](../integrations/README.md)

## 1. Diagnosticar com o menu ADEGA aberto

Na conta SSH habitual, na raiz do Camões, executa `python3 -I -B scripts/acer.py`. O diagnóstico consulta a sessão da conta `adega-kiosk`, a memória, os programas disponíveis e as entradas ALSA. Não grava áudio nem imprime variáveis de ambiente, endereços de rede ou argumentos de processos. A disponibilidade de áudio na conta SSH pode diferir da sessão da televisão.

Se não houver sessão X11 ativa ou o lançador não for detetado, confirma a conta e a instalação do ADEGA antes de avançar. A ausência de DISPLAY numa ligação SSH é normal. Não copies credenciais X11 nem uses `xhost +`.

## 2. Guia visual opcional

O guia apresenta três exemplos durante dez segundos. Não captura teclas, não abre o microfone nem envia comandos às aplicações. O painel completo continua disponível em separado.

Na conta do quiosque, com Python 3.10+ e Tk, instala o executável da Alpha 10 com `python3 scripts/install.py`. Para um ensaio único, inicia `~/.local/bin/camoes-sala --overlay` **na sessão X11 local**. O instalador não ativa o arranque automático.

Para iniciar o guia em segundo plano, usa `~/.local/bin/camoes-sala --guide start` na mesma sessão gráfica. A unidade transitória de utilizador recebe o ecrã e o caminho de autorização da sessão. O gestor systemd aguarda o aviso de prontidão. O guia fica oculto até receber um pedido.

Na mesma conta, podes depois controlar o guia por SSH se o gestor de utilizador estiver acessível.

```bash
~/.local/bin/camoes-sala --guide status
~/.local/bin/camoes-sala --guide show
```

Verifica na TV se os exemplos aparecem e desaparecem, se o comando continua a controlar a aplicação e se o regresso ao menu funciona. Repete com a tampa fechada apenas depois de confirmar que o Acer continua acordado. Para parar, usa `~/.local/bin/camoes-sala --guide stop`.

## 3. Arranque opcional com a sessão

O [patch da sessão](../integrations/guide.patch) é independente do [patch do menu](../integrations/os.patch). Em cópia de desenvolvimento do ADEGA OS na revisão `defcbdc`, verifica e aplica a partir da raiz do Camões.

```bash
git -C ../ADEGA-OS apply --check "$PWD/integrations/guide.patch"
git -C ../ADEGA-OS apply "$PWD/integrations/guide.patch"
```

A instalação ativa precisa de usar essa versão de `session.py`. Não substituas a versão do Acer sem comparar as alterações locais. Após validar o ensaio manual, cria o marcador na conta do quiosque com `mkdir -p ~/.config/camoes && touch ~/.config/camoes/guia-ativo`. Na próxima sessão o ADEGA tenta iniciar o guia e pede a paragem ao sair. Uma falha de arranque do guia permite continuar para o menu. Para desativar, renomeia o marcador para `guia-inativo` e para o serviço. Para reverter o patch na cópia de desenvolvimento, usa `git -C ../ADEGA-OS apply -R "$PWD/integrations/guide.patch"`.

A validação física do arranque, da sobreposição em jogos e da voz continua pendente. O modelo do Kaggle permanece no laboratório.

## 4. Isolar falhas de voz

Na conta do quiosque, na raiz do projeto, usa primeiro o ensaio silencioso.

```bash
python3 -I -B scripts/cinematic.py --self-test
```

O ensaio compara os ficheiros Cinematic, consulta a fonte de áudio predefinida, verifica o SHA-256 do modelo Base Q5_1 instalado e passa uma amostra sintética pelo Whisper e pelo interpretador. Não abre o microfone, não reproduz áudio nem mostra o guia. A comparação do ADEGA é independente do resultado de voz. Uma divergência impede recomendar o patch. O autoteste exige um pedido explícito de ajuda e não aceita sugestões por engano.

Só junto ao Acer, na sessão gráfica do quiosque, usa o ensaio de captação.

```bash
python3 -I -B scripts/cinematic.py --voice-test
```

Diz «Lista de comandos» quando aparecer «Fala agora». O ensaio lê sete segundos em memória, sem guardar áudio ou imprimir o texto ouvido. Em modo de simulação, o guia pode surgir por reconhecimento ou como ajuda automática. O terminal distingue os dois casos.

| Resultado | Como interpretar |
|---|---|
| Falha ALSA | Consulta a mensagem do gravador. Compara com as entradas de `arecord -L` antes de mudar de dispositivo. |
| Silêncio digital | Todas as amostras são zero. Confirma a fonte e o mute da conta do quiosque. |
| Sinal abaixo do limiar | Repete perto do microfone. Se necessário, compara com `--voice-test --threshold 120` num ambiente silencioso. |
| Sinal contínuo | Testa com a TV em silêncio. O nível de som por si só não identifica fala. |
| Guia automático | O pedido de ajuda não foi identificado explicitamente. |

Se `arecord -L` listar `pulse` ou `pipewire`, podes comparar com `--voice-test --device pulse` ou `--voice-test --device pipewire`. A entrada ALSA pode diferir da predefinição do servidor. Cada ensaio usa uma única entrada. Nenhum altera o volume nem a configuração do sistema.
