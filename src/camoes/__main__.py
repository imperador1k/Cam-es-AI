import json
import sys

from .replies import render
from .session import Session


def main():
    session = Session()
    chat = sys.argv[1:] == ["--chat"]

    def show(text):
        reply = session.request(text)
        print(render(reply) if chat else json.dumps(reply, ensure_ascii=False))

    if len(sys.argv) > 1 and not chat:
        show(" ".join(sys.argv[1:]))
        return
    print("CAMÕES · Simulação local · Enter para sair")
    try:
        while text := input("› "):
            show(text)
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
