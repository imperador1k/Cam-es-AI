"""Memória supervisionada local. O vizinho mais próximo só sugere uma pergunta."""

import math
import os
import re
import sqlite3
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .dialogue import CANCEL, MUSIC, prompt
from .intent import Intent, plan
from .language import NUMBERS, normalize, parse

NEGATIVE = "ignorar"
ALLOWED = {
    "open_app",
    "mute",
    "unmute",
    "pause",
    "resume",
    "transport",
    "home",
    "temperature",
    "storage",
    "memory",
    "find_games",
    "change_volume",
    "set_volume",
}
BLOCK = re.compile(
    r"\b(nao|nunca|nem|sem|se|ou|e|depois|antes|afinal|cancela|evita|exceto|terminal|consola|desliga|reinicia|fecha|apaga|esquece|quem|como|quando|porque|ontem|amanha|disse|pediu|proibido|senha|password|token|segredo)\b"
)


def location():
    return (
        Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
        / "camoes"
        / "feedback.sqlite3"
    )


def eligible(text):
    key = normalize(text)
    return (
        3 <= len(text) <= 240
        and len(key.split()) >= 2
        and key not in CANCEL
        and not prompt(key)
        and not BLOCK.search(key)
        and bool(re.fullmatch(r"[a-z ]+", key))
        and not any(word in NUMBERS for word in key.split())
        and text.isprintable()
        and "?" not in text
    )


def target(command: str) -> Intent | None:
    intent = parse(normalize(command))
    if intent and intent.name in ALLOWED and plan((intent,)):
        return intent
    return None


@dataclass(frozen=True)
class Example:
    id: int
    phrase: str
    correction: str
    state: str
    active: int


def grams(key):
    padded = f"  {key}  "
    return Counter(padded[i : i + 3] for i in range(len(padded) - 2))


class Neighbours:
    """TF-IDF de trigramas e semelhança do cosseno, sem dependências externas."""

    def __init__(self, examples):
        self.examples = list(examples)
        counts = [grams(normalize(row.phrase)) for row in self.examples]
        df = Counter(k for item in counts for k in item)
        self.idf = {k: 1 + math.log((1 + len(counts)) / (1 + v)) for k, v in df.items()}
        self.vectors = [self.vector(item) for item in counts]

    def vector(self, counts):
        weighted = {
            key: value * self.idf.get(key, 1 + math.log(1 + len(self.examples)))
            for key, value in counts.items()
        }
        norm = math.sqrt(sum(v * v for v in weighted.values())) or 1
        return {key: value / norm for key, value in weighted.items()}

    def predict(self, text):
        if not eligible(text) or not self.examples:
            return NEGATIVE
        key = normalize(text)
        for row in self.examples:
            if key == normalize(row.phrase):
                return row.correction
        query = self.vector(grams(key))
        ranked = sorted(
            (
                (sum(v * query.get(k, 0) for k, v in vector.items()), row.correction)
                for vector, row in zip(self.vectors, self.examples)
            ),
            reverse=True,
        )
        score, choice = ranked[0]
        if score < 0.78 or any(
            other != choice and score - s < 0.10 for s, other in ranked[1:]
        ):
            return NEGATIVE
        return choice


class Feedback:
    def __init__(self, path: Path | None = None):
        self.path = path or location()
        self.db = None
        self._cache = None
        self._revision = None

    def connect(self):
        if self.db is not None:
            return self.db
        self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        if self.path.is_symlink() or self.path.parent.is_symlink():
            raise ValueError("Caminho de dados inválido")
        fd = os.open(
            self.path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600
        )
        try:
            if hasattr(os, "fchmod"):
                os.fchmod(fd, 0o600)
        finally:
            os.close(fd)
        self.db = sqlite3.connect(self.path)
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.execute("""CREATE TABLE IF NOT EXISTS samples(
            id INTEGER PRIMARY KEY AUTOINCREMENT, phrase TEXT NOT NULL, correction TEXT NOT NULL,
            key TEXT UNIQUE NOT NULL, state TEXT DEFAULT 'pending', active INTEGER DEFAULT 0,
            previous INTEGER DEFAULT 0, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS favourite (id INTEGER PRIMARY KEY CHECK(id=1),app TEXT, level INTEGER)"
        )
        return self.db

    def set_favourite(self, app, level):
        if app not in MUSIC or type(level) is not int or not 0 <= level <= 100:
            raise ValueError("Preferência inválida.")
        db = self.connect()
        with db:
            db.execute("INSERT OR REPLACE INTO favourite VALUES(1,?,?)", (app, level))

    def favourite(self):
        if not self.path.exists():
            return None
        row = (
            self.connect()
            .execute("SELECT app,level FROM favourite WHERE id=1")
            .fetchone()
        )
        if row and row[0] in MUSIC and type(row[1]) is int and 0 <= row[1] <= 100:
            return row
        return None

    def close(self):
        if self.db is not None:
            self.db.close()
            self.db = None
        self._cache = None
        self._revision = None

    def rows(self):
        if not self.path.exists():
            return []
        return [
            Example(*row)
            for row in self.connect().execute(
                "SELECT id,phrase,correction,state,active FROM samples ORDER BY id"
            )
        ]

    def submit(self, phrase, correction, *, consent=False):
        if consent is not True:
            return None
        if len(correction) > 240 or not correction.isprintable():
            raise ValueError("Correção inválida.")
        phrase = phrase.strip()
        correction = normalize(correction)
        if not eligible(phrase) or (correction != NEGATIVE and not target(correction)):
            raise ValueError("Frase ou correção fora do âmbito da aprendizagem.")
        db = self.connect()
        with db:
            try:
                return db.execute(
                    "INSERT INTO samples(phrase,correction,key) VALUES (?,?,?)",
                    (phrase, correction, normalize(phrase)),
                ).lastrowid
            except sqlite3.IntegrityError as exc:
                raise ValueError(
                    "Frase repetida. Revê ou apaga o registo anterior."
                ) from exc

    def decide(self, key, state):
        if state not in ("approved", "test", "delete"):
            raise ValueError("Decisão inválida")
        db = self.connect()
        with db:
            if state == "delete":
                result = db.execute("DELETE FROM samples WHERE id=?", (key,))
            else:
                result = db.execute(
                    "UPDATE samples SET state=? WHERE id=? AND state='pending'",
                    (state, key),
                )
            if result.rowcount != 1:
                raise ValueError("Registo inexistente ou já revisto.")

    def exact(self, text):
        if not eligible(text) or not self.path.exists():
            return None
        row = (
            self.connect()
            .execute(
                "SELECT correction FROM samples WHERE active=1 AND state='approved' AND key=?",
                (normalize(text),),
            )
            .fetchone()
        )
        return row[0] if row else None

    def suggest(self, text):
        exact = self.exact(text)
        if exact is not None:
            return exact
        if not self.path.exists():
            return NEGATIVE
        db = self.connect()
        revision = (db.total_changes, db.execute("PRAGMA data_version").fetchone()[0])
        if self._revision != revision:
            self._cache = Neighbours(
                r for r in self.rows() if r.active and r.state == "approved"
            )
            self._revision = revision
        return self._cache.predict(text)

    def compare(self):
        rows = self.rows()
        current = Neighbours(r for r in rows if r.active)
        candidate = Neighbours(r for r in rows if r.state == "approved")
        tests = [r for r in rows if r.state == "test"]
        if not candidate.examples:
            raise ValueError("Ainda não há exemplos aprovados.")

        def score(model):
            guesses = [target(model.predict(r.phrase)) for r in tests]
            expected = [target(r.correction) for r in tests]
            return (
                sum(g == y for g, y in zip(guesses, expected)),
                sum(g is not None and g != y for g, y in zip(guesses, expected)),
            )

        old, new = score(current), score(candidate)
        return {
            "old": old,
            "new": new,
            "tests": len(tests),
            "size": len(candidate.examples),
            "changed": current.examples != candidate.examples,
            "allowed": new[0] >= old[0] and new[1] <= old[1],
            "ids": [(r.id, r.state, r.active) for r in rows],
        }

    def activate(self, report):
        db = self.connect()
        with db:
            db.execute("BEGIN IMMEDIATE")
            if not report["allowed"] or self.compare() != report:
                raise ValueError("Regressão ou revisão alterada. Repete a comparação.")
            if report["changed"]:
                db.execute(
                    "UPDATE samples SET previous=active,active=(state='approved')"
                )

    def clear(self):
        if self.path.exists():
            db = self.connect()
            with db:
                db.execute("DELETE FROM samples")
                db.execute("DELETE FROM favourite")
            self.close()

    def rollback(self):
        db = self.connect()
        with db:
            db.execute("UPDATE samples SET previous=active,active=previous")
