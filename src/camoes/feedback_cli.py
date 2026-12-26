"""Recolha voluntária. Os comandos administrativos não confirmam planos."""

import json
from collections import Counter

from .learning import NEGATIVE, eligible, target

HELP = """/corrigir  rever a última frase
/ensinar   introduzir uma frase e a interpretação pretendida
/listar    mostrar os registos locais
/rever     aprovar, reservar para teste ou apagar cada novo exemplo
/treinar   comparar o candidato com a versão ativa e decidir se o ativas
/repor     trocar a versão ativa com a anterior
/apagar    remover um exemplo de todas as versões
/exportar  mostrar contagens por intenção aprovada em JSON
/limpar    remover correções, versões e preferência
/ajuda     mostrar este guia"""


def yes(prompt):
    return input(prompt + " [sim/N] ").strip().casefold() == "sim"


def manage(store, command, last):
    if command == "/ajuda":
        print(HELP)
    elif command in ("/corrigir", "/ensinar"):
        text = (
            last
            if command == "/corrigir"
            else input("Frase que costumas usar › ").strip()
        )
        if not text or not eligible(text):
            print(
                "Usa uma frase simples de duas ou mais palavras, sem dados pessoais, números, perguntas ou negações."
            )
            return
        answer = input(
            "Comando equivalente (ex. «abre o Spotify») ou «ignorar» › "
        ).strip()
        if answer != NEGATIVE and not target(answer):
            print("Escolhe um comando simples de multimédia, aplicações ou consulta.")
            return
        print(f"«{text}» → «{answer}»")
        consent = yes(
            "Guardar este par localmente para revisão e aprendizagem? Não incluas dados pessoais."
        )
        key = store.submit(text, answer, consent=consent)
        print(f"Exemplo {key} pendente. Usa /rever." if key else "Nada guardado.")
    elif command in ("/listar", "/rever"):
        rows = [r for r in store.rows() if command == "/listar" or r.state == "pending"]
        if not rows:
            print("Sem registos para mostrar.")
        for row in rows:
            state = {"pending": "pendente", "approved": "aprovado", "test": "teste"}[
                row.state
            ]
            print(
                f"{row.id} · {state}{' · ativo' if row.active else ''} · {row.phrase} → {row.correction}"
            )
            if command == "/rever":
                choice = (
                    input("Treino [t], avaliação [v], apagar [a], Enter para saltar › ")
                    .strip()
                    .lower()
                )
                if choice in ("t", "v", "a"):
                    store.decide(
                        row.id, {"t": "approved", "v": "test", "a": "delete"}[choice]
                    )
    elif command == "/treinar":
        result = store.compare()
        print(f"Candidato com {result['size']} exemplos de treino.")
        if result["tests"]:
            print(
                f"Avaliação em {result['tests']} exemplos (acertos, sugestões erradas). Atual {result['old']}, candidato {result['new']}."
            )
        else:
            print("Sem exemplos de avaliação. A qualidade não foi medida.")
        if not result["changed"]:
            print("Os exemplos aprovados já estão ativos.")
        elif not result["allowed"]:
            print("Foi detetada uma regressão. A versão atual foi mantida.")
        elif yes("Ativar o candidato apenas para sugestões?"):
            store.activate(result)
            print("Modelo local ativo. Usa /repor para desfazer.")
    elif command == "/apagar":
        raw = input("Número do exemplo a apagar › ").strip()
        if (
            raw.isdecimal()
            and len(raw) <= 18
            and yes(f"Apagar o exemplo {raw} de todas as versões?")
        ):
            store.decide(int(raw), "delete")
            print("Exemplo removido.")
    elif command == "/exportar":
        if yes("Mostrar contagens das intenções aprovadas, sem frases nem argumentos?"):
            counts = Counter()
            for row in store.rows():
                if row.state == "approved":
                    intent = target(row.correction)
                    counts[intent.name if intent else NEGATIVE] += 1
            print(json.dumps(dict(counts), sort_keys=True))
    elif command == "/limpar":
        if (
            input(
                "Escreve APAGAR para remover todos os exemplos, versões e preferência › "
            )
            == "APAGAR"
        ):
            store.clear()
            print("Dados de aprendizagem removidos.")
    elif command == "/repor":
        if yes("Trocar o modelo ativo pelo anterior?"):
            store.rollback()
            print("Versões trocadas.")
    else:
        print("Comando desconhecido. Usa /ajuda.")
