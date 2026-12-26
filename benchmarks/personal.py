"""Reproduz duas sessões de ensino com exemplos sintéticos num diretório temporário."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from camoes.learning import NEGATIVE, Feedback

LESSONS = [
    [
        ("põe a minha seleção favorita", "abre o Spotify"),
        ("vamos para a sala de cinema", "abre o Kodi"),
        ("preciso de sossego", "silencia"),
    ],
    [
        ("hora das partidas", "abre a Steam"),
        ("vamos fazer intervalo", "pausa"),
        ("continua o espetáculo", "retoma"),
    ],
]
PROBES = [
    ("põe a minha seleção favoritta", "abre o Spotify"),
    ("põe a seleção favorita", "abre o Spotify"),
    ("vamos para a sala do cinema", "abre o Kodi"),
    ("estou a precisar de silêncio", "silencia"),
    ("preciso de sosego", "silencia"),
    ("hora das partidass", "abre a Steam"),
    ("chegou a hora de jogar", "abre a Steam"),
    ("vamos fazer intervaalo", "pausa"),
    ("continua o espetaculo agora", "retoma"),
    ("prossegue com o filme", "retoma"),
    ("a minha seleção favorita ganhou", NEGATIVE),
    ("gosto de sossego", NEGATIVE),
    ("a sala de cinema está cheia", NEGATIVE),
    ("as partidas foram adiadas", NEGATIVE),
    ("o intervalo dura pouco", NEGATIVE),
    ("o espetáculo acabou", NEGATIVE),
]


def experiment(folder):
    store = Feedback(folder / "benchmark.sqlite3")
    result = []
    try:
        for text, answer in PROBES:
            store.decide(store.submit(text, answer, consent=True), "test")
        for batch in LESSONS:
            for text, answer in batch:
                store.decide(store.submit(text, answer, consent=True), "approved")
            report = store.compare()
            if report["allowed"]:
                store.activate(report)
            guesses = [store.suggest(t) for t, _ in PROBES]
            result.append(
                {
                    "examples": report["size"],
                    "activated": report["allowed"],
                    "before": report["old"],
                    "candidate": report["new"],
                    "false_suggestions": sum(
                        g != NEGATIVE and answer == NEGATIVE
                        for g, (_, answer) in zip(guesses, PROBES)
                    ),
                    "missed": sum(
                        g == NEGATIVE and answer != NEGATIVE
                        for g, (_, answer) in zip(guesses, PROBES)
                    ),
                    "predictions": guesses,
                }
            )
    finally:
        store.close()
    return result


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        print(json.dumps(experiment(Path(folder)), indent=2, ensure_ascii=False))
