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
