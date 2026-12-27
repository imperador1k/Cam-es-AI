import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from camoes import library
from camoes.assistant import Assistant


class LibraryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, HOME=tmp.name, ADEGA_PS2_ROOT=tmp.name)
        env.start()
        self.addCleanup(env.stop)

    def file(self, name, body):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
        return path

    def test_inventory(self):
        root = ".local/share/Steam/steamapps"
        (self.home / root / "common/A").mkdir(parents=True)
        self.file(
            root + "/appmanifest_1.acf",
            '"name" "Alpha"\n"installdir" "A"\n"StateFlags" "4"',
        )
        self.file(
            root + "/appmanifest_2.acf",
            '"name" "Erro"\n"installdir" "A"\n"StateFlags" "2"',
        )
        database = self.file(".local/share/lutris/pga.db", "")
        with closing(sqlite3.connect(database)) as db:
            db.executescript(
                "CREATE TABLE games(name,installed); INSERT INTO games VALUES('Beta',1),('Ausente',0);"
            )
        rom = self.file("example.rom", "rom")
        self.file(
            ".config/retroarch/playlists/a.lpl",
            json.dumps(
                {
                    "items": [
                        {"label": "Gama", "path": str(rom)},
                        {"path": "/missing.rom"},
                    ]
                }
            ),
        )
        self.file("games/D.ISO", "x" * 33000)
        self.file("games/D.json", '{"title":"Delta","players":"2-4"}')
        self.file("games/foo.part.iso", "x" * 33000)
        self.file(".config/camoes/jogadores.json", '{"Steam/Alpha":2}')
        games = library.scan()
        self.assertEqual([g.title for g in games], ["Alpha", "Beta", "Delta", "Gama"])
        self.assertEqual([g.title for g in library.select(games, 3)], ["Delta"])
        self.assertEqual(len(library.select(games, 2)), 2)
        self.assertIn("Sem jogos confirmados", library.page(games, 5)["message"])
        self.assertEqual(library.page(games, None)["choices"], ["Mais jogos"])
        self.assertEqual(library.page(games, None, 3)["choices"], ["Anteriores"])

    def test_malformed(self):
        self.file(".config/retroarch/playlists/test.lpl", "bad")
        self.file(".local/share/lutris/pga.db", "bad")
        self.assertEqual(library.scan(), [])
        for value in (True, 0, 17, "-1", "1-20", "4–2", "vários"):
            self.assertFalse(library.limits(value))

    def test_friends(self):
        reply = Assistant().request(
            "Camões, que jogos tenho para jogar com dois amigos?"
        )
        self.assertEqual(
            reply["steps"], [{"action": "games.list", "args": {"players": 3}}]
        )
        self.assertNotEqual(
            Assistant().request("Que jogos tenho para jogar com 16 amigos?")["status"],
            "simulated",
        )

    @unittest.skipUnless(os.getenv("DISPLAY"), "requer Xvfb")
    def test_only_personal_single_requests(self):
        import tkinter as tk

        from camoes.tv import Panel

        root = tk.Tk()
        self.addCleanup(root.destroy)
        panel = Panel(root, SimpleNamespace(windowed=True, speak=False, shared=True))
        self.addCleanup(panel.close)
        with patch.object(panel, "list_games") as show:
            panel.send("lista os jogos instalados")
            show.assert_not_called()
            panel.shared = False
            panel.send("mostra os jogos e abre a Steam")
            show.assert_not_called()
            panel.send("que jogos tenho para jogar com dois amigos", voice=True)
            show.assert_called_once_with(3)
