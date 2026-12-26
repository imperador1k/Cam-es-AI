# Do texto ao plano

[Documentação](README.md) / Arquitetura

## Ciclo de um pedido

1. A interface cria uma sessão por conversa. A sessão limita a entrada a 240 caracteres e usa um relógio monotónico para a referência temporária.
2. A normalização remove acentos e fórmulas de cortesia reconhecidas. Conserva sinais, vírgulas decimais e unidades até à análise numérica. A conjunção em «trinta e sete» pertence ao número.
3. A gramática exige correspondência completa. O catálogo identifica oito aplicações e aceita até três passos distintos. Um valor relativo tem magnitude entre 1 e 10. Um valor absoluto pertence ao intervalo de 0 a 100. A pesquisa de jogos aceita 1 a 16 jogadores como limite experimental.
4. Cada passo passa pela validação de argumentos. Um passo desconhecido, inválido ou duplicado invalida o conjunto. A sessão recusa alterações repetidas ao volume, modos de silêncio incompatíveis, conflitos de reprodução, maximizar e minimizar, ou abrir e fechar o mesmo alvo. A política é conservadora e também recusa sequências intencionais com duas alterações do mesmo tipo. Não há deteção geral de contradições semânticas.
5. O resultado é uma estrutura de dados. A sessão conserva uma pergunta ou uma referência à única aplicação proposta para abertura, mesmo num plano com volume. O contexto expira em 60 segundos e pode ser limpo com «cancela».

| Estado | Significado |
|---|---|
| `simulated` | Plano interno válido, sem efeitos |
| `clarify` | Referência ambígua ou pedido indireto. A resposta pode incluir uma pergunta. Uma escolha requer o nome do alvo. Uma pergunta sobre subir ou baixar o volume aceita «sim». |
| `confirmation_required` | Confirmação da aplicação escolhida ou de um plano de fecho |
| `maintenance_required` | Pedido de manutenção, sem autorização concedida |
| `cancelled` | Contexto local limpo |
| `rejected` | Entrada inválida ou rejeitada pela sessão |
| `help` | A interface mostra uma categoria e opções após um pedido de ajuda ou uma rejeição da gramática |
| `info` | Mensagem sobre preferências ou aprendizagem local |

A camada `Assistant` recebe pedidos do painel e do terminal. Pedir ajuda invalida a confirmação anterior. Uma escolha numerada da lista passa de novo pela interpretação. A voz usa o mesmo percurso, com bloqueio adicional das confirmações de escrita. Para regenerar o guia portátil usa `PYTHONPATH=src python scripts/guide.py`.

## Diálogo de um só uso

```mermaid
stateDiagram-v2
    [*] --> Livre
    Livre --> Escolha: ouvir música
    Escolha --> Confirmacao: aplicação
    Confirmacao --> Confirmacao: corrigir aplicação
    Confirmacao --> Validacao: sim com volume opcional
    Livre --> Valor: falta percentagem
    Valor --> Validacao: número
    Validacao --> Livre: simular ou rejeitar
    Confirmacao --> Livre: cancelar ou expirar
    Escolha --> Livre: cancelar ou expirar
    Valor --> Livre: cancelar ou expirar
```

A gramática produz uma intenção linguística com entidades. Por exemplo, `open_app(application="spotify")` passa a `app.launch` com argumento `id` em [intent.py](../src/camoes/intent.py). A tradução é explícita para 18 intenções. Os 36 rótulos antigos só pertencem ao laboratório. O planeador recusa operações sem mapeamento, entidades inesperadas, valores inválidos ou passos em conflito.

Cada mensagem consome a pergunta anterior antes de ser analisada. Uma correção reconhecida cria outra pergunta. Uma resposta inválida não deixa uma confirmação reutilizável. Uma instrução autónoma pode iniciar outro pedido. Uma confirmação composta só admite uma alteração de volume junto à abertura de música. A confirmação de fecho nunca admite passos adicionais. Um «sim» não concede permissões ao sistema operativo.

## Sugestões pessoais

No modo de conversa, uma expressão simples pode ser comparada com [exemplos revistos](learning.md). A sessão verifica primeiro o diálogo pendente, cancelamentos, restrições, pedidos de esclarecimento e negações. Uma proposta pessoal só cria uma pergunta de um turno. A resposta afirmativa exige que a correção continue ativa e que o plano passe no mesmo catálogo. Os classificadores treinados no laboratório não são carregados pelo simulador.

## Compatibilidade com o ADEGA

A análise estática incidiu sobre [remote.py](https://github.com/imperador1k/ADEGA-OS/blob/defcbdc287d131c13272de5904ca6844c90fa3c1/backend/core_v2/remote.py), [linux_adapter.py](https://github.com/imperador1k/ADEGA-OS/blob/defcbdc287d131c13272de5904ca6844c90fa3c1/backend/core_v2/linux_adapter.py) e [kiosk_bridge.py](https://github.com/imperador1k/ADEGA-OS/blob/defcbdc287d131c13272de5904ca6844c90fa3c1/backend/core_v2/kiosk_bridge.py). O protocolo exige `generation`, `action` e `args`. O motor verifica o token, a geração e a função OWNER ou ADMIN. O CAMÕES não possui estas credenciais.

| Representação interna | Contrato externo observado |
|---|---|
| app.launch | Identificador numa lista de oito aplicações |
| audio.volume | Variação inteira entre −10 e +10, excluindo zero |
| media.transport | next, previous ou play_pause |
| app.home | Sem argumentos |
| audio.mute / audio.unmute | O adaptador externo alterna o estado. Exige consulta de estado antes de traduzir pedidos absolutos |
| audio.set, media.pause, media.resume, consultas e gestão de janelas | Sem correspondência direta confirmada no contrato analisado |

Nunca encaminhar um plano interno diretamente para o adaptador. Uma integração futura precisa de verificar disponibilidade, permissões e geração antes de iniciar o plano, distinguir aceitação de execução e tratar falhas entre passos.

O inventário confirmou [AdegaViewModel.kt](https://github.com/imperador1k/Adega/blob/df83344847e3fc4f628cd862a33e6016a1a620e9/app/src/main/java/pt/adega/mobile/ui/AdegaViewModel.kt) no Android e a estrutura do [website](https://github.com/imperador1k/Adega-Website/tree/423d8ceb42d436a23db57bc3794b93d8c581c823). O inventário não valida comunicação entre estes projetos.

## Botões manuais do ADEGA

O painel autónomo não recebe credenciais. Um anfitrião Python que já disponha de `RemoteEngine` e da sessão atual pode fornecer os dois ao construir o painel.

```python
from camoes.adega import Remote
from camoes.tv import Panel

panel = Panel(root, args, remote=Remote.bind(engine, token))
```

O anfitrião mantém o token em memória e já tem de possuir o controlo. A ligação verifica o perfil OWNER ou ADMIN e fixa a geração atual. Antes de cada pressão volta a consultar o controlo. Se a sessão mudar, o painel precisa de uma nova ligação. O próprio motor confirma a autorização ao processar a ação. A ligação não adquire nem renova o controlo.

O menu **ADEGA** mostra todos os botões manuais. Depois de uma simulação de volume relativo ou mudança de faixa com um único passo, o painel apresenta apenas os botões da categoria. As opções de volume são sempre três pontos para cima ou para baixo, mesmo que o pedido tenha outro valor. O utilizador escolhe explicitamente o botão. O painel não interpreta «sim» como autorização. Ao fim de 15 segundos as opções expiram. Não há repetição automática após um erro.

O teste com os dois projetos em cópias locais autenticou uma conta de teste e passou pelo motor, pelo socket Unix e pelo adaptador Linux. A janela e os efeitos de pactl e xdotool foram simulados. A transferência do controlo invalida a ligação anterior. O painel autónomo e o modo partilhado do Android continuam sem token. A integração da ligação pessoal no anfitrião, a compilação Android e o teste no Acer permanecem pendentes.
