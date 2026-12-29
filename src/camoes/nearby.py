"""Sugestões conservadoras para uma palavra mal reconhecida no guia."""

from difflib import SequenceMatcher

from .guide import PAGES
from .language import normalize
from .learning import eligible

EXAMPLES = {
    example: normalize(example).split()
    for page, examples in PAGES.items()
    if page != "Pessoal"
    for example in examples
    if eligible(example)
}


def nearby(text):
    if not eligible(text):
        return []
    words = normalize(text).split()
    scores = []
    for example, tokens in EXAMPLES.items():
        if len(words) != len(tokens):
            continue
        differences = [(a, b) for a, b in zip(words, tokens) if a != b]
        if len(differences) != 1:
            continue
        actual, expected = differences[0]
        if min(len(actual), len(expected)) < 4 or actual[0] != expected[0]:
            continue
        score = SequenceMatcher(None, actual, expected).ratio()
        if score >= 0.75:
            scores.append((score, example))
    return [example for _, example in sorted(scores, reverse=True)[:3]]
