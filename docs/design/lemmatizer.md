# Turkish lemmatization

Durak returns one base form for one token. Choose the amount of guessing your application can tolerate. Keep the original token and any offsets so that a search match can be traced back to the text.

## Choosing a strategy

| Strategy | Exact dictionary hit | Missing form | Suitable use |
| --- | --- | --- | --- |
| `lookup` | Return the stored lemma | Return the input | Conservative indexing and debugging |
| `heuristic` | Start with suffix rules | Same rules | Inspect behavior without the normal lookup pass |
| `hybrid` (default) | Return the stored lemma | Try suffix rules | General preprocessing with limited dictionary coverage |

```python
from durak import Lemmatizer

lookup = Lemmatizer(strategy="lookup")
assert lookup("kitabı") == "kitap"
assert lookup("telefonlarımda") == "telefonlarımda"

checked = Lemmatizer(strategy="hybrid", validate_roots=True)
assert checked("telefonlarımda") == "telefon"
assert checked("girişim") == "girişim"
```

Use lowercase Turkish input for dictionary matching. Pass original spelling separately to an annotation pipeline. The dictionary has one reading per form. For example, `yazar` can be a noun or an inflected verb. Context-sensitive sense selection is outside this API.

## Data and lookup

[The TSV](../../resources/tr/lemmas/README.md) maps inflected forms to lemmas. Rust embeds the file, initializes a hash map once, then derives a root set from its values. A key such as `çocuklar` provides evidence for `çocuk`. Treating every key as a root would stop `çocuklarım` too early. Conversely, stripping every possible suffix would turn `girişim` into `giriş`. Both rule paths stop at known roots.

A rebuild is required after editing the dictionary. Review new forms for suffix harmony, stem changes, missing buffer consonants and collisions with other readings. The test suite checks distinct keys, sample corrections and the checksum of the embedded inventory.

## Suffix rules and validation

The heuristic path reuses ordered suffix tables, checks root length in characters and filters suffixes by front/back vowel harmony. It leaves mismatches such as `evlar` intact. Rounding and exceptions in loanwords require separate handling. Short or ambiguous words may stay unchanged. A plural normally completes a nominal analysis. Possible tense markers can allow a verbal reading. See the [sequence rules](morphotactics.md).

- `validate_roots=True` adds a minimum length, candidate checks and ordering constraints. The default is `False`.
- `min_root_length` defaults to two. It applies to candidate stripping. A direct dictionary lookup can bypass it.
- `strict_validation=True` with validation enabled lets the Rust validator consult the dictionary first and restrict candidate roots to known lemmas. Unseen intermediate forms can prevent an otherwise plausible analysis. This option also affects the heuristic strategy.

Use `lookup` if an unlisted token must remain unchanged. Validation is still heuristic and cannot guarantee grammatical correctness. Include an unchanged example alongside each proposed stripping rule.

## Cache and metrics in 0.5.0

```python
from durak import Lemmatizer

lemma = Lemmatizer(cache_size=128, collect_metrics=True)
assert lemma("kitaplar") == lemma("kitaplar") == "kitap"
assert lemma.get_cache_info().hits == 1
lemma.clear_cache()
assert lemma.get_cache_info().currsize == 0
```

Each instance owns a bounded LRU cache. It defaults to 10,000 entries. Set `cache_size=0` to disable retention for sensitive inputs or one-off workloads. Reuse the instance for repeated vocabulary. The strategy and validation settings are part of the cache key. Serialized state omits cached tokens.

`get_cache_info()` measures reuse. `get_metrics()` with `collect_metrics=True` counts requests including cached calls. Timing tracks backend work. A dictionary hit describes where a result came from. It does not tell you whether the lemma was correct.

## Evaluation and contributions

Run `python scripts/evaluate_lemmatizer.py --verbose` for dictionary and regression examples. Run again with `--test-set resources/tr/lemmas/eval/unseen.tsv` for words outside the lookup keys. The latter includes both inflected forms and unchanged controls. Both sets are development fixtures. An independent estimate needs unseen, licensed, human-annotated text with a declared ambiguity policy.

Use `python benchmarks/benchmark_suffixes.py` to compare Rust paths on the same forms. Keep the output hashes with the timings. A change in hash requires inspecting the changed results. Avoid extrapolating a repeated vocabulary benchmark to a stream of unique tokens.

See [Python policy](../../python/durak/lemmatizer.py), [Rust implementation](../../src/lib.rs), [tests](../../tests/test_lemmatizer.py) and the [evaluation guide](../../resources/tr/lemmas/eval/README.md).
