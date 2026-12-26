"""Executar com Python 3.10+ e NumPy, passando o ZIP original como argumento."""

import csv
import hashlib
import json
import os
import sys
import tempfile
import time
import zipfile
from collections import Counter
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np

PROBES = [
    "Ó Camões, abre o Spotify.",
    "Mete aí qualquer coisa para ouvir.",
    "Epá, isto está demasiado alto.",
    "Baixa lá um bocadinho o som.",
    "Quase que não se ouve nada.",
    "Mete o volume nos trinta e sete por cento.",
    "Fecha isso.",
    "Volta ao que estava aberto antes.",
    "Não abras o Spotify.",
    "Afinal esquece aquilo que te pedi.",
    "Abre o Spotify e depois baixa o volume.",
    "Quero jogar qualquer coisa com os meus amigos.",
    "Mostra-me os jogos para duas pessoas.",
    "Quanto espaço ainda tenho no computador?",
    "Que temperatura tem o processador?",
    "Abre o terminal.",
    "Daqui a meia hora desliga o computador.",
    "mete o volume a -5%",
    "abre o spotify e mete o volume a -5%",
    "baixa o som em -3",
    "mete o volume a 101%",
    "não só abre o spotify como baixa o som",
    "abre o Spotify e fecha isso",
    "abre o spotify e baixa o volume em 2,5 pontos",
    "põe isto sem som",
    "se faz favor abre o spotify",
    "abre-me o Spotify",
    "o spotify está aberto?",
    "não abras o spotify e baixa o volume",
    "abre o spotify e baixa o volume em três pontos",
    "sai do silêncio",
    "abre o spotify e mete o volume a 50%",
]

source = Path(sys.argv[1]).resolve()
target = Path.cwd()
if (
    hashlib.sha256(source.read_bytes()).hexdigest()
    != "b8b6eb62665c939596c95b45d8ddc07cb81a843ad2e8531d9a5ac6bf92103fac"
):
    sys.exit("O ZIP difere do original auditado.")
with tempfile.TemporaryDirectory() as folder:
    with zipfile.ZipFile(source) as archive:
        archive.extractall(folder)
    sys.path.insert(0, folder)
    os.chdir(folder)
    from assistente import Sessao
    from base06 import limpar
    from dados import corpus, tokens
    from local import soft

    train, val, test = corpus()
    session = Sessao()
    net = session.novo.modelo
    print(sys.version, np.__version__, len(train), len(val), len(test))
    print("Parâmetros", sum(x.size for x in net.w.values()))
    with open("previsoes.csv", encoding="utf-8-sig") as src:
        saved = list(csv.reader(src, delimiter=";"))[1:]
    result = []
    counts = Counter()
    for phrase, label in test:
        session.ultimo = None
        old = session.base.rede(limpar(phrase))[0]
        probs = soft(net.logits(phrase))
        new = net.cfg["classes"][probs.argmax()]
        outcome = session.pedido(phrase)
        unknown = [x for x in tokens(phrase) if x not in net.cfg["vocab"]]
        counts[label == "ignorar", new == label, outcome["estado"]] += 1
        result.append(
            [
                phrase,
                label,
                new,
                old,
                round(float(probs.max()), 5),
                outcome["estado"],
                outcome.get("hipotese", ""),
                " ".join(unknown),
            ]
        )
    assert [row[:3] for row in result] == saved
    print(counts)
    with open(
        target / "diagnostico80.csv", "w", encoding="utf-8-sig", newline=""
    ) as out:
        writer = csv.writer(out, delimiter=";")
        writer.writerow(
            [
                "Frase",
                "Esperado",
                "Rede 07",
                "Rede 06",
                "Softmax 07",
                "Estado",
                "Hipótese",
                "Fora do vocabulário",
            ]
        )
        writer.writerows(result)
    timings = []
    for phrase, _ in test * 5:
        session.ultimo = None
        start = time.perf_counter_ns()
        session.pedido(phrase)
        timings.append((time.perf_counter_ns() - start) / 1e6)
    print("Sessão P50/P95/P99 (ms)", np.percentile(timings, [50, 95, 99]))
    with open(target / "sondagens.csv", "w", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out, delimiter=";")
        writer.writerow(["Origem", "Frase", "Rede 07", "Estado", "Resposta simulada"])
        # Cada frase começa sem contexto.
        for i, phrase in enumerate(PROBES):
            session.ultimo = None
            answer = session.pedido(phrase)
            writer.writerow(
                [
                    "Plano" if i < 17 else "Diagnóstico sintético",
                    phrase,
                    session.novo.rede(phrase)[0],
                    answer["estado"],
                    json.dumps(answer, ensure_ascii=False),
                ]
            )
    os.chdir(target)
