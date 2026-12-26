"""Números de zero a cem e níveis de volume."""

import re

UNITS = [
    "zero",
    "um",
    "dois",
    "tres",
    "quatro",
    "cinco",
    "seis",
    "sete",
    "oito",
    "nove",
    "dez",
    "onze",
    "doze",
    "treze",
    "catorze",
    "quinze",
    "dezasseis",
    "dezassete",
    "dezoito",
    "dezanove",
]
NUMBERS = {word: i for i, word in enumerate(UNITS)}
NUMBERS.update(uma=1, duas=2, cem=100, quatorze=14)
for i, ten in enumerate(
    [
        "vinte",
        "trinta",
        "quarenta",
        "cinquenta",
        "sessenta",
        "setenta",
        "oitenta",
        "noventa",
    ],
    2,
):
    NUMBERS[ten] = i * 10
    for j in range(1, 10):
        NUMBERS[f"{ten} e {UNITS[j]}"] = i * 10 + j


def number(text: str) -> int | None:
    if re.fullmatch("[0-9]{1,3}", text):
        return int(text)
    return NUMBERS.get(text)


def level(text: str) -> int | None:
    if text == "metade":
        return 50
    return number(re.sub(r"(?: ?%| por cento)$", "", text))
