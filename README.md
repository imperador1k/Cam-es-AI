<div align="center">

# CAMÕES AI

**Um assistente local que interpreta pedidos em português europeu.**

![Python](https://img.shields.io/badge/Python-3.10%2B-326891?logo=python&logoColor=white)
![Idioma](https://img.shields.io/badge/idioma-pt--PT-19735c)
![Versão](https://img.shields.io/badge/0.8.0-alpha_3-c48227)
![Modo](https://img.shields.io/badge/modo-simulação-6553a3)

[Começar](#começar) · [Exemplos](#exemplos) · [Arquitetura](docs/architecture.md) · [Experiências](training/README.md) · [Resultados](docs/evaluation.md)

</div>

> **«Ó Camões, abre o Spotify e depois baixa o volume em três pontos.»**

O CAMÕES divide o pedido em duas operações, identifica a aplicação e valida a variação do volume. Se uma das operações falhar a validação, rejeita o plano inteiro. A versão atual mostra o que faria e deixa o sistema intacto.

O projeto nasceu para o [ADEGA OS](https://github.com/imperador1k/ADEGA-OS), um centro multimédia sobre Arch Linux. O equipamento de destino tem um Intel Core i3-6006U e 4 GB de RAM. A interpretação por regras funciona offline com a biblioteca padrão de Python. O laboratório de aprendizagem automática instala-se em separado.

## Começar

Com Python 3.10 ou superior, na raiz do projeto, em Linux ou macOS, basta executar o seguinte comando.

```bash
PYTHONPATH=src python3 -m camoes "Abre o Spotify e depois baixa o volume em três pontos"
```

<details open>
<summary><strong>Plano devolvido em simulação</strong></summary>

```json
{
  "status": "simulated",
  "steps": [
    {"action": "app.launch", "args": {"id": "spotify"}},
    {"action": "audio.volume", "args": {"delta": -3}}
  ]
}
```

</details>

Para instalar a interface de linha de comandos num ambiente isolado e manter uma conversa entre pedidos, usa o modo interativo.

```bash
git clone https://github.com/imperador1k/Cam-es-AI.git
cd Cam-es-AI
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
camoes
```

Em Windows, ativa o ambiente com `.venv\Scripts\Activate.ps1`. Uma linha vazia termina a sessão.

## Conversar no terminal

Executa `camoes --chat` depois da instalação ou `PYTHONPATH=src python3 -m camoes --chat` na raiz do projeto. Sem esta opção, a interface mantém as respostas JSON.

```text
› Camões, apetece-me ouvir música.
Preferes Spotify, YouTube ou rádio?
› Spotify.
Queres que abra o Spotify?
› Sim, e mete o volume nos quarenta.
Simulação — abrir Spotify e depois definir o volume para 40%.
```

Antes de confirmar podes mudar a escolha com «Afinal mete no YouTube» ou dizer «cancela». Cada pergunta vale para a resposta seguinte durante 60 segundos. A simulação de abertura não inicia a reprodução de música.

## Exemplos

| Pedido | Resultado esperado |
|---|---|
| «Epá, isto está demasiado alto.» | Pergunta se deve baixar o volume |
| «Silencia e repõe o som.» | Recusa as instruções incompatíveis |
| «Mete o volume nos trinta e sete por cento.» | Volume absoluto de 37% |
| «Mostra-me os jogos para duas pessoas.» | Consulta com dois jogadores |
| «Põe isto sem som.» | Silenciar |
| «Sai do silêncio.» | Repor som |
| «Abre o Kodi» → «Fecha isso» | Pedir confirmação para fechar o Kodi |
| «Abre o terminal.» | Encaminhamento para manutenção, sem acesso ao terminal |
| «Abre a Steam e mete o volume a -5%.» | Rejeição integral |

## Como funciona

```mermaid
flowchart LR
    A["Pedido em pt-PT"] --> B["Normalização"]
    B --> C["Intenções e argumentos"]
    C --> D["Validação do plano"]
    D --> E["Simulação"]
    D --> F["Recusa ou esclarecimento"]
    G["Dados sintéticos"] --> H["TF-IDF · MiniLM"]
    H --> I["Métricas de classificação"]
```

A sessão conserva uma referência durante o turno seguinte, até 60 segundos. Uma aplicação mencionada pode estar fechada. O assistente pede esclarecimento antes de assumir o alvo.

## Resultados da Alpha 3

O novo ensaio inclui 20 pedidos e 20 frases de conversa sobre os mesmos temas. Os classificadores brutos reconhecem muitos pedidos mas também interpretam comentários como ordens.

| Experiência | Pedidos corretos | Falsos positivos |
|---|---:|---:|
| TF-IDF | 18/20 | 18/20 |
| MiniLM quantizado | 16/20 | 18/20 |
| TF-IDF com detetor MiniLM afinado | 3/20 | 0/20 |

O detetor recusou 17 pedidos válidos. O simulador mantém uma gramática explícita e valida o plano completo. Estes números medem classificação em frases sintéticas. O [relatório](docs/evaluation.md) separa a avaliação dos modelos e a cobertura das regras.

## Explorar o projeto

| Diretório | Conteúdo |
|---|---|
| [src/camoes](src/camoes) | Gramática, catálogo, sessões e interface de terminal |
| [tests](tests) | Testes de regressão e casos críticos |
| [datasets](datasets/README.md) | Proveniência, etiquetas e divisões |
| [training](training/README.md) | Treino, exportação e verificação local |
| [notebooks](notebooks/CAMOES_KAGGLE.ipynb) | Experiência autónoma para o Kaggle |
| [benchmarks](benchmarks) | Latência da simulação e reprodução da 0.7 |
| [docs](docs/README.md) | Decisões técnicas, integração e resultados |

## Desenvolvimento

```bash
python -m unittest discover -s tests -v
python benchmarks/simulation.py
```

A próxima etapa é recolher pedidos espontâneos com consentimento e avaliar a rejeição de frases ambíguas. Voz, controlo real do ADEGA OS e medições no Acer permanecem em investigação.

[Estado e roteiro](docs/README.md) · [Segurança](SECURITY.md) · [Alterações](CHANGELOG.md)
