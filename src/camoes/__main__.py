import json
import sys

from .session import Session


def main():
    session = Session()

    def show(text):
        print(json.dumps(session.request(text), ensure_ascii=False))

    if len(sys.argv) > 1:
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
