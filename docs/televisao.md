# Abrir o YouTube pelo Camões

[Início](../README.md) · [Instalar ou atualizar o atalho](atualizar.md)

A Alpha 16 acrescenta um comando pessoal por SSH. Usa o serviço do ADEGA já instalado. Funciona independentemente do cartão experimental em **Ouvir** e não exige trocar a versão da televisão.

## Alpha 21 · Diagnóstico TLS

Corre `~/camoes diagnostico && ~/camoes assistente` na conta pessoal. O assistente abre se o diagnóstico passar. Se surgir **HTTPS verificado**, podes experimentar um pedido. Se surgir um erro, partilha apenas a linha de diagnóstico, sem palavras-passe, chaves ou certificados.

| Resultado | Significado |
|---|---|
| TLS 85 · Identidade antiga confirmada | O certificado antigo foi validado. Podes continuar. |
| TLS 85 com falha | Confirma se existem OpenSSL, `~/.adega-identity-tls/ca.pem` e `server.pem` da mesma instalação. |
| TLS 9 ou 10 | Confere a data do Acer e o período de validade do certificado. |
| TLS 20 ou 21 | A cadeia de confiança não foi validada. Confirma a autoridade da instalação ativa. |
| TLS 62 | O nome apresentado não corresponde a `adega.home.arpa`. |

Apenas o erro 85, relativo à ausência de Authority Key Identifier, ativa a verificação adicional. O OpenSSL valida o certificado público local com a autoridade do ADEGA, a finalidade de servidor e o nome esperado. A segunda ligação TLS usa esse certificado como âncora explícita, mantém a verificação estrita e exige correspondência exata em cada ligação antes de transmitir HTTP. O cliente nunca lê `server.key` nem altera a configuração do ADEGA.

## Alpha 20 · Verificar pelo telemóvel

Depois de atualizar o atalho, executa `~/camoes diagnostico` por SSH ou escreve `/diagnostico` no assistente. O atalho pode pedir a palavra-passe de sudo no Acer. A verificação consulta o certificado, o modo de execução e a ligação ao quiosque sem iniciar sessão no ADEGA. Também consulta o X11, os executáveis e o volume, sem ligar o microfone.

- Se a ligação falhar, verifica o certificado e os serviços indicados pelo diagnóstico antes de tentar abrir aplicações.
- Se a consulta X11 falhar, confirma que a sessão gráfica de `adega-kiosk` está ativa. O Camões prefere `xprop` e recorre a `wmctrl -lx` se necessário.
- Uma nova janela compatível em duas leituras seguidas é um sinal de abertura. YouTube, rádio e RTP Play usam Firefox. Confirma a página na TV.
- Se a janela surgir apenas uma vez, desaparecer ou demorar mais de sete segundos, verifica a TV antes de repetir. Uma janela reutilizada também pode passar despercebida. O Camões só envia o pedido uma vez.
- Ao alterar o volume, compara as leituras da saída predefinida antes e depois. A percentagem não garante som audível.

## Primeiro ensaio

1. Reinstala o atalho da Alpha 21 na conta SSH pessoal do Acer. Fecha a aplicação ativa e volta ao menu do ADEGA.
2. Executa `~/camoes tv` numa sessão interativa ou escreve `/tv` na conversa. Ao mudar para TV, a conversa anterior termina.
3. Escreve **abre o YouTube**. O comando também aceita Spotify, Kodi, Rádio, Steam, Lutris, RetroArch e RTP Play.
4. Escolhe uma conta ADEGA livre, **admin** ou **owner**. Introduz a palavra-passe apenas no pedido oculto do terminal. Não a envies no chat. Uma sessão existente com a mesma conta impede a entrada. O ADEGA regista um dispositivo a cada novo login.
5. Confere o nome da aplicação e escreve **sim** em 30 segundos. Qualquer outra resposta cancela. Para terminar a sessão escreve **/sair**.

O utilizador escolhe diretamente a aplicação. A conversa, a voz e o modelo generativo não podem enviar ações. O painel da TV continua em simulação. A indicação de processo iniciado confirma que o lançador arrancou o processo. Se o vídeo não aparecer, verifica a aplicação na TV antes de repetir.

## Diagnóstico sem palavras-passe

Na conta SSH pessoal, verifica os serviços e o certificado público.

```bash
systemctl --user is-active adega-kiosk-core.service adega-kiosk-tls.service
test -r ~/.adega-identity-tls/ca.pem && echo 'Certificado local disponível'
```

- **Conta já ligada** — termina a sessão anterior na aplicação ou usa outra conta autorizada.
- **Outro comando tem o controlo** — liberta o controlo no telemóvel. O Camões não solicita o controlo quando vê outro controlador ativo.
- **Aplicação indisponível** — experimenta abrir a mesma aplicação no menu do ADEGA.
- **Sem confirmação** — verifica primeiro a TV. Uma falha de ligação pode ocorrer depois de o ADEGA já ter recebido o pedido. Não existe repetição automática.

## Como funciona

O atalho lê uma revisão fixa do cliente Git, verifica o SHA-256 e executa o ficheiro temporário na conta SSH pessoal. A ligação vai apenas para 127.0.0.1 na porta 9443, com TLS para adega.home.arpa e a CA da instalação. O cliente valida a ponte do quiosque e o modo linux-pilot antes do login. Usa a API v2 para pedir controlo, enviar um único `app.launch` e libertar a geração. Tenta terminar a sessão ao sair. Não persiste a palavra-passe nem o token.
