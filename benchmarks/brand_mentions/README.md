# Turkish brand mentions in search and AI answers

Can you highlight a named brand in the original text? For the name `Işık Veri`, the text `IŞIK VERİ rapor sundu.` has one mention at Python character offsets `[0, 9)`. For `Turna` in `Gölde bir turna gördük.`, the bird shares the brand's spelling. A case-insensitive match alone gives a false positive.

## Run

With Python 3.9+ in a fresh virtual environment, run these commands from the repository root:

```sh
python -m pip install durak-nlp==0.2.4
python benchmarks/brand_mentions/evaluate.py
```

The example also runs against a wheel built from this branch. Its JSON output includes the installed version, counts, precision, recall and the missing or extra spans for each failing case. Pass a JSONL path as the first argument to score another labeled set.

## Method

The 26 original, synthetic examples in [cases.jsonl](cases.jsonl) cover Turkish casing, decomposed Unicode, apostrophes, multiword names, similar names, aliases and common nouns. Each row names one target. A gold span covers only the brand spelling in the original text, including internal whitespace and excluding grammatical suffixes. Its end is exclusive. An empty list marks a negative case. The labels include two cases where the intended entity is clear despite a missing apostrophe or an undeclared alias.

All three methods use identical candidate windows and NFC normalization. The candidate name consists of whole words separated by whitespace. Scores count exact spans per document. Only the case conversion changes. The Turkish Python baseline maps capital İ to i and capital I to ı before lowercasing. Unicode casefold uses Python's locale-independent rule.

| Method | Correct spans | Extra | Missed | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unicode casefold | 11 | 2 | 6 | 84.6% | 64.7% |
| Python with Turkish casing | 15 | 1 | 2 | 93.8% | 88.2% |
| Durak normalize_case | 15 | 1 | 2 | 93.8% | 88.2% |

The Turkish rule accounts for the improvement on this fixture. The plain Python implementation reproduces it. Both Turkish methods still count the bird, miss the brand in `Korudan`, and miss the abbreviation `KI` for `Kuzey Işık`. None of the three uses context or resolves aliases. The sample was selected to exercise these rules. Estimating field performance requires independently labeled data. Link citations require separate labels and a separate measurement.
