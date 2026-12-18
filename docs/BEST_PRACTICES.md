# Working with Turkish text

1. Keep an untouched copy of each input. Use [source spans](TOKENIZATION.md) for highlighting. Cleaning can change length and spelling.
2. Choose casing deliberately. For example `Normalizer()("IĞDIR")` yields `ığdır`. Check names and abbreviations before applying it to identifiers.
3. Tokenize before joining suffixes or filtering stopwords. Require an apostrophe for conservative [suffix attachment](design/suffixes.md). Review how conjunctions and negation affect the downstream task.
4. Use [lookup](design/lemmatizer.md) to preserve unknown forms. Compare heuristic results with annotated examples before using them in search or statistics. Disable the cache when the process should avoid retaining text.
5. Process large files incrementally. File-oriented CLI commands read the whole input. Reuse configured Python objects across records.

```python
from durak import Pipeline

prepare = Pipeline(["clean", "tokenize"])
for line in ["Bir gün.", "İki gün."]:
    print(prepare(line))
```

Record [versions and resources](REPRODUCIBILITY.md). A timing comparison should report the exact inputs, equivalent work, cache state and build mode. For experiments see [benchmarks](../benchmarks).
