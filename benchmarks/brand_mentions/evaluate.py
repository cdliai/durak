"""Evaluate lexical brand mentions against annotated character spans."""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections.abc import Callable
from importlib.metadata import version
from pathlib import Path

from durak import normalize_case

# Include combining marks used in decomposed Turkish spellings. Tokenize the
# original sentence first so each match is an exact Python slice of the input.
WORD = re.compile(r"(?:[^\W_]|[\u0300-\u036f])+")
TURKISH_I = str.maketrans({"İ": "i", "I": "ı"})
CASES = Path(__file__).with_name("cases.jsonl")


def find_mentions(
    text: str, name: str, fold: Callable[[str], str]
) -> set[tuple[int, int]]:
    """Find a name composed of one or more whitespace-separated words."""
    words = name.split()
    if not words or not all(WORD.fullmatch(word) for word in words):
        raise ValueError(f"Expected a name made up of words: {name!r}")

    def key(word: str) -> str:
        return fold(unicodedata.normalize("NFC", word))

    target = [key(word) for word in words]
    tokens = list(WORD.finditer(text))
    keys = [key(token.group()) for token in tokens]
    spans = set()
    for start in range(len(tokens) - len(target) + 1):
        end = start + len(target)
        if keys[start:end] != target:
            continue
        window = tokens[start:end]
        if all(text[a.end() : b.start()].isspace() for a, b in zip(window, window[1:])):
            spans.add((window[0].start(), window[-1].end()))
    return spans


def evaluate(cases: list[dict], fold: Callable[[str], str]) -> dict:
    correct = extra = missed = 0
    errors = []
    for case in cases:
        text = case["text"]
        expected = {tuple(span) for span in case["spans"]}
        if any(not 0 <= start < end <= len(text) for start, end in expected):
            raise ValueError(f"Gold span outside text in {case['id']}")
        found = find_mentions(text, case["name"], fold)
        correct += len(found & expected)
        extra += len(found - expected)
        missed += len(expected - found)
        if found != expected:
            errors.append(
                {
                    "id": case["id"],
                    "extra_spans": sorted(found - expected),
                    "missed_spans": sorted(expected - found),
                }
            )
    return {
        "true_positives": correct,
        "false_positives": extra,
        "false_negatives": missed,
        "precision": correct / (correct + extra) if correct + extra else None,
        "recall": correct / (correct + missed) if correct + missed else None,
        "errors": errors,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path, nargs="?", default=CASES)
    args = parser.parse_args()
    cases = [json.loads(line) for line in args.cases.read_text("utf-8").splitlines()]
    print(
        json.dumps(
            {
                "durak_nlp": version("durak-nlp"),
                "cases": len(cases),
                "unicode_casefold": evaluate(cases, str.casefold),
                "python_turkish_lower": evaluate(
                    cases, lambda word: word.translate(TURKISH_I).lower()
                ),
                "durak_turkish_lower": evaluate(cases, normalize_case),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
