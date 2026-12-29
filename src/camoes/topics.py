"""Respostas curtas e temas recusados nesta conversa, sem persistência."""

import re

IDEAS = {
    "vídeos": ("Abre o YouTube", ("ver", "ver um video", "videos")),
    "música": ("Quero ouvir música", ("ouvir", "ouvir musica", "musica")),
    "jogos": ("Mostra os jogos", ("jogar", "jogos")),
    "estado": ("Mostra a RAM", ("ram",)),
}
DECLINE = re.compile(
    r"(?:(?:eu )?nao (?:quero|me apetece)(?: mais)?|agora nao quero|nada de|sem) "
    r"(?:(?:ouvir|ver) )?(musica|musicas|videos?|jogos?|jogar)(?: agora| hoje)?"
)


class Topics:
    def __init__(self):
        self.skipped = set()

    def respond(self, key):
        key = key.rstrip("!?.")
        if re.fullmatch(
            r"(?:ola|oi|boas|bom dia|boa tarde|boa noite)(?:,? camoes)?", key
        ):
            return "Olá! Em que te posso ajudar?"
        if match := DECLINE.fullmatch(key):
            word = match[1]
            topic = (
                "música"
                if word.startswith("musica")
                else "vídeos"
                if word.startswith("video")
                else "jogos"
            )
            self.skipped.add(topic)
            return "Está bem, deixamos esse assunto de lado."
        if key in {
            "nenhuma",
            "nenhum",
            "nada",
            "nenhuma dessas",
            "nenhuma das opcoes",
            "nada disso",
            "muda de assunto",
            "vamos mudar de assunto",
        }:
            return "Combinado. Fico por aqui."
        return None

    def choices(self):
        return {
            topic: choice
            for topic, choice in IDEAS.items()
            if topic not in self.skipped
        }
