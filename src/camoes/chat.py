"""Conversa local opcional. O texto gerado nunca entra no interpretador de ações."""

import hashlib
import os
import shutil
import subprocess
from collections import deque
from pathlib import Path

from .assistant import wants_ideas
from .language import normalize
from .topics import Topics

MODEL = "Qwen3-0.6B-Q8_0.gguf"
DIGEST = "9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031"
URL = (
    "https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/23749fefcc72300e3a2ad315e1317431b06b590a/"
    + MODEL
)
SYSTEM = (
    "És o Camões, assistente de conversa do ADEGA. Responde em português de Portugal. "
    "Trata a pessoa por tu. Dá uma resposta concreta em duas frases curtas. "
    "Não tens acesso ao computador nem podes executar ações. Não inventes factos sobre o utilizador. "
    "Não peças dados pessoais ou palavras-passe."
)


def verify(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != DIGEST:
        raise ValueError(
            "O ficheiro do modelo de conversa não corresponde à versão verificada."
        )


def turn(role, text):
    safe = text.replace("<", "‹").replace(">", "›")
    return f"<|im_start|>{role}\n{safe}<|im_end|>\n"


class Chat:
    def __init__(self):
        self.topics = Topics()
        self.history = deque(maxlen=2)
        self.model = Path.home() / ".local/share/camoes/models" / MODEL
        self.checked = None

    def ask(self, text):
        if not text.strip() or len(text) > 400 or not text.isprintable():
            raise ValueError("Escreve uma pergunta de até 400 caracteres.")
        key = normalize(text)
        if response := self.topics.respond(key):
            self.history.clear()
            return response
        if wants_ideas(key):
            if self.topics.skipped:
                return "Podes pedir uma destas opções. " + " · ".join(
                    item[0] for item in self.topics.choices().values()
                )
            answer = (
                "Se te apetece relaxar, escolhe um vídeo no YouTube. Se tens companhia, "
                "podemos pensar num jogo para o grupo. Preferes ver, ouvir ou jogar?"
            )
            self.history.append((text, answer))
            return answer
        instructions = SYSTEM
        if self.topics.skipped:
            instructions += (
                " Não sugiras estes temas recusados: "
                + ", ".join(sorted(self.topics.skipped))
                + "."
            )
        prompt = turn("system", instructions)
        for question, answer in self.history:
            prompt += turn("user", question[:180]) + turn("assistant", answer[:240])
        prompt += (
            turn("user", text + " /no_think")
            + "<|im_start|>assistant\n<think>\n\n</think>\n\n"
        )
        answer = self.generate(prompt)
        if any(
            normalize(answer) == normalize(previous) for _, previous in self.history
        ):
            self.history.clear()
            return "Estava a repetir-me. Podes reformular a pergunta?"
        self.history.append((text, answer))
        return answer

    def category(self, text):
        prompt = turn(
            "system",
            "Classify each request in Portuguese. VIDEO = ver, assistir a vídeos ou filmes. MUSICA = ouvir música ou canções. JOGOS = jogar. OUTRO = unrelated.",
        )
        for example, label in [
            ("Quero jogar futebol", "JOGOS"),
            ("Apetece-me ouvir rock", "MUSICA"),
            ("Gostava de ver vídeos engraçados", "VIDEO"),
        ]:
            prompt += turn("user", example) + turn("assistant", label)
        prompt += turn("user", text) + "<|im_start|>assistant\n<think>\n\n</think>\n\n"
        return self.generate(prompt, classify=True)

    def generate(self, prompt, *, classify=False):
        binary = shutil.which("llama-completion") or shutil.which("llama-cli")
        if not binary:
            portable = self.model.parent.parent / "llama-b6500/llama-cli"
            binary = str(portable) if portable.is_file() else None
        if not binary or not self.model.is_file():
            raise ValueError("Executa ~/camoes inteligencia para ativar o chat.")
        info = self.model.stat()
        stamp = (info.st_ino, info.st_size, info.st_mtime_ns)
        if stamp != self.checked:
            verify(self.model)
            self.checked = stamp
        with os.fdopen(os.memfd_create("conversa"), "w+b") as stream:
            stream.write(prompt.encode())
            stream.seek(0)
            result = subprocess.run(
                [
                    binary,
                    "-m",
                    str(self.model),
                    "-f",
                    f"/proc/self/fd/{stream.fileno()}",
                    "-c",
                    "2048",
                    "-n",
                    "10" if classify else "128",
                    *(
                        ["--grammar", 'root ::= "VIDEO" | "MUSICA" | "JOGOS" | "OUTRO"']
                        if classify
                        else []
                    ),
                    "-t",
                    "2",
                    "-no-cnv",
                    "--no-warmup",
                    "--no-display-prompt",
                    "--seed",
                    "42",
                    "--temp",
                    "0" if classify else "0.45",
                    "--repeat-penalty",
                    "1.1",
                ],
                # A pasta herdada do SSH pode estar vedada ao quiosque.
                cwd="/",
                pass_fds=(stream.fileno(),),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=100,
                check=True,
            )
        answer = (
            result.stdout.decode(errors="replace")
            .split("<|im_end|>")[0]
            .split("[end of text]")[0]
        )
        answer = " ".join(answer.split())
        if not answer or not answer.isprintable() or "<think>" in answer:
            raise ValueError(
                "Não obtive uma resposta legível. Tenta uma pergunta mais curta."
            )
        return answer
