"""Conversa integrada no quiosque. Só devolve texto e sugestões ao cliente pessoal."""

import contextlib
import io
import json
import re
import sqlite3
import subprocess
import sys

from .assistant import Assistant, message
from .call import check_voice, listen_once
from .catalog import APPS
from .chat import Chat
from .conversation import Conversation, microphone, speak
from .language import normalize
from .learning import Feedback

NEGATIVE = re.compile(
    r"\b(nao|nunca|nem|sem|se|exceto|ignora|evita|cancela|depois|antes|em vez|ou|e|fecha|apaga|desliga|reinicia|terminal|senha|password|token)\b"
)
DESIRE = re.compile(
    r"^(?:apetece-me|apetece me|gostava de|quero|queria|estou com vontade de|estamos com vontade de|vamos|bora) "
)
CONTEXTS = {
    "VIDEO": (
        "youtube",
        "Posso sugerir o YouTube para veres vídeos. A pesquisa fica por tua conta.",
    ),
    "MUSICA": (
        "spotify",
        "Posso sugerir o Spotify para ouvires música. Escolhe a faixa no leitor.",
    ),
    "JOGOS": ("steam", "Posso sugerir a Steam. Também podes pedir «mostra os jogos»."),
}
SIGNALS = {
    "VIDEO": r"\b(ver|videos?|youtube|assistir)\b",
    "MUSICA": r"\b(ouvir|musica|cancoes|spotify|escutar)\b",
    "JOGOS": r"\b(jogar|jogos?|steam)\b",
}


def button(reply):
    steps = reply.get("steps", [])
    if reply.get("status") != "simulated" or len(steps) != 1:
        return None
    step = steps[0]
    args = step["args"]
    if step["action"] == "app.launch" and args.get("id") in APPS:
        return args["id"]
    if step["action"] == "audio.volume":
        delta = args.get("delta")
        if type(delta) is int and 1 <= abs(delta) <= 10:
            return f"{delta:+d}"
    if step["action"] == "media.transport":
        return {"next": "seguinte", "previous": "anterior"}.get(args.get("operation"))
    return None


class Hybrid:
    def __init__(self):
        self.local = Conversation(Assistant(Feedback()))
        self.model = Chat()
        self.model.topics = self.local.bot.topics

    def game_request(self, launcher):
        browse, picks = self.local.browse, self.local.picks
        now = self.local.bot.clock()
        game = browse.focus if now < browse.until else None
        if not game and now < picks.until:
            game = picks.last
        if not game:
            return {
                "message": "Escolhe primeiro um título da lista ou pede uma sugestão de jogo."
            }
        if game.source == "Steam" and game.steam_id and not launcher:
            return {
                "message": f"Jogo escolhido · {game.title} (Steam). Requer a extensão de jogos do ADEGA.",
                "suggestion": {
                    "id": "steam_game",
                    "appid": game.steam_id,
                    "title": game.title,
                },
            }
        app = {"Steam": "steam", "Lutris": "lutris", "RetroArch": "retroarch"}.get(
            game.source
        )
        if app:
            return {
                "message": f"Posso abrir apenas {game.source}. Escolhe {game.title} no lançador.",
                "suggestion": app,
            }
        return {
            "message": f"Escolhe {game.title} no menu {game.source} da TV. Não enviei nenhum pedido."
        }

    def request(self, text, voice=False):
        if not text.isprintable() or not text.strip() or len(text) > 400:
            return {"message": "Usa uma frase até 400 caracteres."}
        key = normalize(text)
        if key in {
            "abre esse",
            "abre esse jogo",
            "abre este",
            "inicia esse jogo",
            "quero jogar esse",
            "abre o lancador",
        }:
            return self.game_request(key == "abre o lancador")
        if re.fullmatch(
            r"(?:nao (?:abras|abram|abras mais|quero abrir|quero)|nunca abras|nem abras)"
            r" (?:[oa] )?(?:youtube|you tube|spotify|steam|kodi|radio|rtp(?: play)?|lutris|retro ?arch|esse(?: jogo)?|este(?: jogo)?|nada)(?: agora)?",
            key,
        ):
            self.local.bot.reset()
            self.local.bot.last = None
            self.local.browse.clear()
            self.local.picks.reset()
            self.model.history.clear()
            return {"message": "Está bem, não vou abrir nada."}
        if key in {"sim", "confirmo", "confirmar"} or len(text) > 240:
            self.local.browse.clear()
        if (
            key in {"sim", "confirmo", "confirmar"}
            and not self.local.bot.session.question_kind
            and not self.local.bot.pending
        ):
            return {"message": "Não há nenhuma confirmação pendente."}
        if len(text) > 240:
            self.local.bot.reset()
            return {"message": self.model.ask(text), "generated": True}
        reply = self.local.request(text, voice)
        if reply.get("restart") or reply.get("status") == "cancelled":
            self.model.history.clear()
        if reply.get("unmatched"):
            self.local.bot.reset()
            signals = [
                name for name, pattern in SIGNALS.items() if re.search(pattern, key)
            ]
            if DESIRE.match(key) and signals:
                if len(signals) == 1 and not NEGATIVE.search(key):
                    label = self.model.category(text)
                    if label == signals[0]:
                        action, info = CONTEXTS[label]
                        return {"message": info, "suggestion": action}
                return {
                    "message": "Qual é a aplicação que queres abrir? Podes dizer «abre o YouTube» ou «abre o Spotify»."
                }
            if not re.search(
                r"\b(abre|abrir|apaga|desliga|ligar|executa|fecha|baixa|aumenta|terminal|palavra-passe|senha|password|token)\b",
                key,
            ):
                return {"message": self.model.ask(text), "generated": True}
            return {
                "message": "Não identifiquei um pedido único. Diz «lista de comandos» para ver exemplos."
            }
        suggested = button(reply)
        if suggested:
            return {
                "message": f"Pedido identificado · {suggested}. Confirma no telemóvel.",
                "suggestion": suggested,
            }
        result = message(reply)
        for i, item in enumerate(reply.get("choices", []), 1):
            result += f" · {i}. {item}" if reply.get("page") else f" · {item}"
        return {"message": result}


def worker():
    bot = Hybrid()
    for line in sys.stdin:
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                text = json.loads(line)
                if text == "/testevoz":
                    result = check_voice()
                elif text == "/escuta":
                    result = listen_once(bot)
                    if "heard" in result:
                        speak(result)
                elif text == "/limpar":
                    bot = Hybrid()
                    result = {"message": "Contexto limpo."}
                else:
                    voice = text in ("/voz", "/alsa")
                    if voice:
                        text = microphone("acer" if text == "/voz" else "default")
                    result = bot.request(text, voice)
                    if voice:
                        result["heard"] = text
                        speak(result)
        except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as exc:
            result = {
                "message": str(exc)
                if isinstance(exc, ValueError)
                else "Consulta indisponível. Verifica o modelo e a entrada de áudio."
            }
            bot = Hybrid()
        print(json.dumps(result), flush=True)
