"""Verifica o percurso Ouvir → CAMÕES → ADEGA numa sessão Xvfb isolada."""

import os
import subprocess
import sys
import time
from pathlib import Path


def main():
    if os.getenv("ADEGA_TEST_XVFB") != "1" or not os.getenv("DISPLAY"):
        raise SystemExit("Requer Xvfb isolado e HOME temporário.")
    sys.path.insert(0, str(Path.cwd()))
    import launcher
    from gi.repository import Gtk

    panel = Path.home() / ".local/bin/camoes-sala"
    if launcher.APPS["camoes"][-1] != [str(panel), "--shared"]:
        raise ValueError("O cartão não abre o modo partilhado.")
    window = launcher.AdegaLauncher()

    def wait(condition, timeout=12):
        end = time.monotonic() + timeout
        while not condition():
            if time.monotonic() > end:
                raise TimeoutError("A interface não chegou ao estado esperado.")
            Gtk.main_iteration_do(False)
            time.sleep(0.005)

    def capture(name):
        start = time.monotonic()
        wait(lambda: time.monotonic() - start > 0.65)
        if os.getenv("CAMOES_SCREENSHOTS"):
            dest = Path(os.environ["CAMOES_SCREENSHOTS"]) / name
            subprocess.run(
                ["import", "-window", "root", str(dest)], check=True, timeout=8
            )

    try:
        window.show_all()
        window.focus_card()
        wait(lambda: window.is_active() and window.available)
        if not window.available["camoes"]:
            raise ValueError("Painel indisponível.")
        window.show_page("Music")
        card = window.tiles[-1]
        if card.app_key != "camoes":
            raise ValueError("Cartão fora da página Ouvir.")
        card.grab_focus()
        capture("ouvir.png")
        card.clicked()
        wait(lambda: window.active_app and window.active_app[2].seen)
        if window.active_app[0] != "CAMÕES":
            raise ValueError("Aplicação inesperada.")
        capture("painel.png")
        window.return_button.clicked()
        wait(lambda: not window.active_app and window.is_active())
        if window.get_focus() is not card or window.return_bar.get_visible():
            raise ValueError("Foco ou barra incorretos após regresso.")
        wait(lambda: all(proc.poll() is not None for proc in window.children))
        print("Ouvir → CAMÕES → ADEGA · foco restaurado")
    finally:
        window.destroy()


if __name__ == "__main__":
    main()
