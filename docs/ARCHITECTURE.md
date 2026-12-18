# Durak architecture

Durak ships as `durak-nlp` and imports as `durak`. Maturin builds a PyO3 extension named `durak._durak_core`. The public entry points live in [python/durak](../python/durak). Rust sources live in [src](../src).

## Two text paths

- **Source spans.** Pass raw text directly to `tokenize_with_offsets` or `tokenize_with_normalized_offsets`. The [Rust matcher](../src/lib.rs) counts characters in each gap and match before it transforms the token. See [tokenization](TOKENIZATION.md).
- **Cleaned tokens.** `Pipeline` composes Python callables in order. `clean` may remove text or replace characters. `tokenize` uses the registered Python tokenizer. Token-only filters require tokenization first. An exception includes the failing step and chains the original error. Processing one document is synchronous.

Python owns cleaning policy, the CLI, configuration, cache lifetime and metrics. Rust implements `Normalizer` case conversion, offset matching, lookup and suffix stripping, syllable boundaries and compiled resource access. A Rust function alone gives no guarantee of parallel execution. Time the complete workload.

## Linguistic decisions

- [Detached suffixes](design/suffixes.md) join tokens before optional filtering.
- [Lemmatization](design/lemmatizer.md) maps one word to one result. [Morphotactics](design/morphotactics.md) restricts stripping when validation is enabled.
- [Syllabification](design/syllabification.md) follows written vowel boundaries.
- [Cleaning](design/cleaning.md) includes optional emoji labels. [Stopwords](design/stopwords.md) are configurable.
- [Ottoman processing](../python/durak/ottoman) has its own entry point and mappings.

## Data and builds

The extension embeds UTF-8 resources with `include_str!`. Python readers prefer files in a source checkout and use [embedded getters](../python/durak/_resources.py) after installation. The lemma lookup and root index share one dictionary. Suffix tables live in Rust. The legacy `lemma_suffixes` manifest key describes a reference file.

After a data change, run `python scripts/generate_resource_metadata.py`, review the manifest diff, update the [resource changelog](../resources/CHANGELOG.md) and rebuild the package. Include a clean-install test when a new data file is required. Record the source revision with the [resource metadata](REPRODUCIBILITY.md).

See [project scope](ROADMAP.md) for change criteria and the [test workflow](../.github/workflows/tests.yml) for the supported CI matrix.
