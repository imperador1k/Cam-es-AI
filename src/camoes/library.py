"""Inventário local de jogos. Não importa código das plataformas nem abre jogos."""

import json
import os
import re
import sqlite3
from contextlib import closing, suppress
from dataclasses import dataclass
from itertools import islice
from pathlib import Path


@dataclass(frozen=True)
class Game:
    source: str
    title: str
    players: tuple[int, ...] = ()
    steam_id: int | None = None


def limits(value):
    """Um inteiro indica o máximo local. Uma faixa indica mínimo e máximo."""
    if type(value) not in (str, int):
        return ()
    m = re.fullmatch(r"(?:(\d{1,2})\s*[-–]\s*)?(\d{1,2})", str(value).strip())
    if not m:
        return ()
    low, high = int(m[1] or 1), int(m[2])
    return tuple(range(low, high + 1)) if 1 <= low <= high <= 16 else ()


def paths(folder, pattern):
    with suppress(OSError):
        for path in islice(folder.glob(pattern), 2000):
            if not path.is_symlink() and path.is_file():
                yield path


def read(path, size=1024 * 1024):
    if path.is_file() and not path.is_symlink() and path.stat().st_size <= size:
        return path.read_text(encoding="utf-8-sig")
    return ""


def metadata(path):
    with suppress(OSError, ValueError, RecursionError):
        data = json.loads(read(path))
        if isinstance(data, dict):
            return data
    return {}


def steam(home):
    roots = [
        home / part / "steamapps"
        for part in (
            ".local/share/Steam",
            ".steam/steam",
            ".var/app/com.valvesoftware.Steam/.local/share/Steam",
        )
    ]
    for root in list(roots):
        with suppress(OSError, UnicodeError):
            for folder in re.findall(
                r'"path"\s+"(/[^"]+)"', read(root / "libraryfolders.vdf")
            )[:20]:
                roots.append(Path(folder) / "steamapps")
    seen = set()
    for folder in roots:
        with suppress(OSError, RuntimeError):
            key = folder.resolve()
            if key in seen:
                continue
            seen.add(key)
            for path in paths(folder, "appmanifest_*.acf"):
                with suppress(OSError, ValueError):
                    data = dict(
                        re.findall(
                            r'^\s*"(appid|name|StateFlags|installdir)"\s+"([^"]+)"',
                            read(path),
                            re.MULTILINE,
                        )
                    )
                    name = data.get("installdir", "")
                    if (
                        name
                        and name not in (".", "..")
                        and Path(name).name == name
                        and int(data.get("StateFlags", "0")) & 4
                        and (folder / "common" / name).is_dir()
                    ):
                        appid = data.get("appid", "")
                        valid = (
                            re.fullmatch(r"[1-9][0-9]{0,9}", appid)
                            and int(appid) < 2**32
                            and path.name == f"appmanifest_{appid}.acf"
                            and ".var/app/com.valvesoftware.Steam" not in str(folder)
                        )
                        yield Game(
                            "Steam",
                            data.get("name", ""),
                            steam_id=int(appid) if valid else None,
                        )


def lutris(home):
    for part in (".local/share/lutris", ".var/app/net.lutris.Lutris/data/lutris"):
        path = home / part / "pga.db"
        if path.is_symlink() or not path.is_file():
            continue
        with (
            suppress(sqlite3.Error),
            closing(
                sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.2)
            ) as db,
        ):
            db.execute("PRAGMA trusted_schema=OFF")
            for (name,) in db.execute(
                "SELECT name FROM games WHERE installed=1 LIMIT 2000"
            ):
                yield Game("Lutris", name)


def retro(home):
    for part in (
        ".config/retroarch",
        ".var/app/org.libretro.RetroArch/config/retroarch",
    ):
        for path in paths(home / part / "playlists", "*.lpl"):
            items = metadata(path).get("items")
            if not isinstance(items, list):
                continue
            for item in items[:2000]:
                if not isinstance(item, dict) or not isinstance(item.get("path"), str):
                    continue
                rom = Path(item["path"].split("#", 1)[0])
                with suppress(OSError, ValueError):
                    if rom.is_absolute() and rom.is_file():
                        yield Game("RetroArch", item.get("label") or rom.stem)


def ps2(root):
    folder = root / "games"
    if folder.is_symlink():
        return
    for path in paths(folder, "*"):
        if path.suffix.lower() not in (".iso", ".chd", ".cso") or re.search(
            r"^\.|\.(part|partial|tmp|download)\.", path.name, re.IGNORECASE
        ):
            continue
        with suppress(OSError):
            if path.stat().st_size >= 32768:
                data = metadata(path.with_suffix(".json"))
                yield Game(
                    "PS2", data.get("title") or path.stem, limits(data.get("players"))
                )


def scan():
    home = Path.home()
    root = Path(os.environ.get("ADEGA_PS2_ROOT", "/srv/adega/games/ps2"))
    known = metadata(home / ".config/camoes/jogadores.json")
    games = {}
    for source in (steam(home), lutris(home), retro(home), ps2(root)):
        for game in source:
            title = game.title
            if (
                not isinstance(title, str)
                or not title.isprintable()
                or not title.strip()
                or len(title) > 200
            ):
                continue
            title = title.strip()
            key = f"{game.source}/{title}"
            players = limits(known[key]) if key in known else game.players
            appid = game.steam_id
            if key in games and games[key].steam_id != appid:
                appid = None
            games[key] = Game(game.source, title, players, appid)
    return sorted(games.values(), key=lambda g: (g.title.casefold(), g.source))


def select(games, players):
    return [g for g in games if players is None or players in g.players]


PAGE_SIZE = 3


def page(games, players, start=0):
    matches = select(games, players)
    if not matches:
        unknown = sum(not g.players for g in games)
        note = (
            "Não encontrei jogos nesta conta."
            if not games
            else f"Sem jogos confirmados para {players}. Sem dados de jogadores em {unknown} títulos."
        )
        return {"status": "info", "local": True, "message": note}
    titles = ", ".join(g.title[:32] for g in matches[start : start + PAGE_SIZE])
    choices = []
    if start:
        choices.append("Anteriores")
    if start + PAGE_SIZE < len(matches):
        choices.append("Mais jogos")
    label = f"Para {players}" if players else "Biblioteca"
    return {
        "status": "info",
        "message": f"{label} · {start + 1}–{min(start + PAGE_SIZE, len(matches))} de {len(matches)} · {titles}",
        "choices": choices,
        "library": True,
        "local": True,
    }


def report():
    games = scan()
    print(f"Biblioteca local · {len(games)} entradas")
    for game in games:
        count = (
            f"{game.players[0]}–{game.players[-1]}" if game.players else "por confirmar"
        )
        print(f"{game.source} · {game.title} · jogadores {count}")
