import json
import sqlite3
import sys

from .assistant import Assistant, message
from .feedback_cli import manage
from .learning import Feedback


def main():
    if sys.argv[1:2] and sys.argv[1].startswith("--") and sys.argv[1] != "--chat":
        from .voice import run

        return run(sys.argv[1:])
    chat = sys.argv[1:] == ["--chat"]
    store = Feedback() if chat else None
    session = Assistant(store)

    def show(text):
        reply = session.request(text)
        if chat:
            print(message(reply))
            for n, option in enumerate(reply.get("choices", []), 1):
                print(f"  {n}. {option}")
        else:
            print(json.dumps(reply, ensure_ascii=False))

    if len(sys.argv) > 1 and not chat:
        show(" ".join(sys.argv[1:]))
        return
    print("CAMÕES · Simulação local · Enter para sair")
    last = None
    if chat:
        print(
            "Diz «Camões, dá-me a lista de comandos» ou usa /ajuda para gerir correções."
        )
    try:
        while text := input("› "):
            try:
                if chat and text.startswith("/"):
                    session = Assistant(store)
                    manage(store, text.strip(), last)
                    last = None
                else:
                    show(text)
                    last = text
            except (OSError, ValueError, sqlite3.Error) as error:
                print(f"Operação local interrompida. {error}")
                session = Assistant(store)
                last = None
    except (EOFError, KeyboardInterrupt):
        print()
    finally:
        if store:
            store.close()


if __name__ == "__main__":
    main()
