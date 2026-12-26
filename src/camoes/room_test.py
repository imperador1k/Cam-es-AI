"""Ensaio guiado local. Só mantém contagens e tempos durante o teste."""

from statistics import median

from .assistant import Assistant
from .guide import help_page
from .language import normalize

PHRASES = (
    "Camões, dá-me a lista de comandos",
    "Lista de comandos",
    "Ajuda",
    "Baixa o volume",
    "Abre o Spotify",
)


class RoomTest:
    def __init__(self):
        self.times = []
        self.hits = 0

    @property
    def phrase(self):
        return PHRASES[len(self.times)]

    def prompt(self, prefix=""):
        return {
            "status": "info",
            "message": f"{prefix}Teste {len(self.times) + 1}/{len(PHRASES)} · Carrega em Falar e diz «{self.phrase}».",
            "testing": True,
        }

    def score(self, text, seconds):
        expected = self.phrase
        if page := help_page(normalize(expected)):
            correct = help_page(normalize(text)) == page
        else:
            correct = Assistant().request(text) == Assistant().request(expected)
        self.hits += int(correct)
        self.times.append(seconds)
        if len(self.times) == len(PHRASES):
            return {
                "status": "info",
                "message": f"Teste concluído · {self.hits}/{len(PHRASES)} pedidos certos. Tempo mediano com gravação {median(self.times):.1f} s.",
            }
        return self.prompt("Certo. " if correct else "Não reconhecido. ")
