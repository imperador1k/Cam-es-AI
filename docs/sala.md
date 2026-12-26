# CAMÕES na sala

[Início](../README.md) · [Guia para guardar no telemóvel](comandos.html) · [Resultados de voz](evaluation.md#voz-na-alpha-5)

![Painel com a opção Baixa o volume selecionada](sala.png)

Depois da [instalação](../README.md#começar), executa `camoes --tv` na sessão gráfica do Acer com a televisão ligada. Usa `--windowed` se preferires uma janela. No Arch, instala o pacote `tk` para o painel. O computador tem de permanecer acordado com a tampa fechada. O painel não altera a suspensão, a saída HDMI ou o arranque do ADEGA.

## Usar o comando

O [ADEGA Remote](https://github.com/imperador1k/Adega/blob/df83344847e3fc4f628cd862a33e6016a1a620e9/app/src/main/java/pt/adega/mobile/ui/Remote.kt) já prevê teclas e texto. Usa a sessão autorizada habitual com o painel em primeiro plano. Testámos os eventos de teclado num ecrã virtual. Falta validar a ligação física entre Android, Acer e TV.

| Controlo | Efeito |
|---|---|
| Esquerda e direita | Mudar de categoria com o campo de texto vazio |
| Cima e baixo | Selecionar uma opção ou um dos quatro botões laterais |
| OK | Enviar o texto introduzido ou escolher o botão realçado |
| Voltar | Cancelar e voltar ao início. Durante a captura, descartar o resultado quando terminar |
| Tab ou Falar | Iniciar uma gravação no microfone do Acer |
| Comandos | Mostrar a lista inicial e cancelar a pergunta anterior |
| Corrigir | Rever a última frase elegível durante 60 segundos |

O [guia HTML](comandos.html) é autónomo. Guarda o ficheiro no telemóvel e abre-o no navegador para pesquisar mesmo sem internet. Não se liga ao Acer. Podes usar o teclado do Remote para enviar texto. Se usares o ditado do teclado Android, a privacidade depende do fornecedor do teclado.

## Falar e ouvir

O painel funciona sem áudio. Para acrescentar voz no Arch, precisas de `alsa-utils`, de [whisper.cpp v1.8.2](https://github.com/ggml-org/whisper.cpp/tree/v1.8.2) e de um modelo multilingue. A leitura opcional usa `espeak-ng`. Para compilar localmente com Git, CMake, um compilador C++ e curl instalados, executa numa pasta de trabalho fora do projeto, com o ambiente Python do CAMÕES ativo.

```bash
git clone --depth 1 --branch v1.8.2 https://github.com/ggml-org/whisper.cpp.git
cd whisper.cpp
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --target whisper-cli -j 2
export PATH="$PWD/build/bin:$PATH"
bash models/download-ggml-model.sh base
echo "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe  models/ggml-base.bin" | sha256sum -c -
export CAMOES_MODEL="$PWD/models/ggml-base.bin"
camoes --diagnose
camoes --tv --device default --speak
```

Prossegue apenas se o SHA-256 corresponder. As variáveis acima duram até fechares o terminal. Também podes indicar `--model /caminho/ggml-base.bin`. Escolhe uma entrada da lista ALSA em `--device`. Evita `null`, que só devolve silêncio. Para testar uma gravação local usa `camoes --audio pedido.wav` com PCM mono de 16 bits a 16 kHz até 15 segundos.

1. Carrega em **Falar** e diz **«Ajuda»** ou **«Camões, dá-me a lista de comandos»**. O nome é opcional. Não há escuta permanente.
2. Experimenta **«Comandos de som»**. Usa OK ou volta a carregar em Falar e diz **«opção dois»** nos próximos 60 segundos. A captura termina após cerca de um segundo de silêncio ou sete segundos no total. O limiar RMS é 250 por defeito. Experimenta `--threshold 150` se a voz for baixa.
3. Se a frase não for reconhecida, escolhe uma das sugestões. Para ensinar uma expressão, usa **Corrigir**, escolhe o significado e confirma **Guardar correção**. Revê o exemplo, escolhe **Aprovar para treino** ou **Reservar para teste** e usa **Treinar sugestões** para comparar com a versão ativa. As decisões de gravação e ativação requerem o comando ou texto. A voz do Acer não as confirma.
4. Em **Pessoal**, escolhe **Define o habitual**, Spotify e 35%. Confirma no ecrã. Da próxima vez diz **«Mete o habitual»** e responde **«Sim, mas hoje mete nos 20%»**. O CAMÕES simula 20% nesta ocasião e conserva os 35%.

O microfone e a transcrição são experimentais. A tampa pode abafar o microfone. O guia e as setas continuam disponíveis sem reconhecimento de voz. Todas as ações multimédia permanecem em simulação.
