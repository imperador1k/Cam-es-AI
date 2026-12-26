# Do texto ao plano

[Documentação](README.md) / Arquitetura

## Ciclo de um pedido

1. A interface cria uma sessão por conversa. A sessão limita a entrada a 240 caracteres e usa um relógio monotónico para a referência temporária.
2. A normalização remove acentos e fórmulas de cortesia reconhecidas. Conserva sinais, vírgulas decimais e unidades até à análise numérica. A conjunção em «trinta e sete» pertence ao número.
3. A gramática exige correspondência completa. O catálogo identifica oito aplicações e aceita até três passos distintos. Um valor relativo tem magnitude entre 1 e 10. Um valor absoluto pertence ao intervalo de 0 a 100. A pesquisa de jogos aceita 1 a 16 jogadores como limite experimental.
4. Cada passo passa pela validação de argumentos. Um passo desconhecido, inválido ou duplicado invalida o conjunto. A sessão recusa alterações repetidas ao volume, modos de silêncio incompatíveis, conflitos de reprodução, maximizar e minimizar, ou abrir e fechar o mesmo alvo. A política é conservadora e também recusa sequências intencionais com duas alterações do mesmo tipo. Não há deteção geral de contradições semânticas.
5. O resultado é uma estrutura de dados. A sessão só recorda o alvo de uma proposta simples de abertura durante o turno seguinte. O contexto expira em 60 segundos e pode ser limpo com «cancela».

| Estado | Significado |
|---|---|
| `simulated` | Plano interno válido, sem efeitos |
| `clarify` | Referência ambígua ou pedido indireto. A resposta pode incluir uma pergunta. O utilizador deve reformular o comando completo, pois «sim» isolado não ativa ações. |
| `confirmation_required` | Fecho explícito que exigiria confirmação |
| `maintenance_required` | Pedido de manutenção, sem autorização concedida |
| `cancelled` | Contexto local limpo |
| `rejected` | Entrada fora da gramática ou inválida |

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
