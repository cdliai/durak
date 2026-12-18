# Durak · Turkish NLP for Python

[![PyPI](https://img.shields.io/pypi/v/durak-nlp.svg)](https://pypi.org/project/durak-nlp/)
[![Python Versions](https://img.shields.io/pypi/pyversions/durak-nlp.svg)](https://pypi.org/project/durak-nlp/)
[![Tests](https://github.com/cdliai/durak/actions/workflows/tests.yml/badge.svg)](https://github.com/cdliai/durak/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/cdliai/durak/blob/main/LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.17477942.svg)](https://doi.org/10.5281/zenodo.17477942)

<p align="center">
  <img src="https://raw.githubusercontent.com/cdliai/durak/main/docs/durak.svg" alt="Durak logo" width="200" />
</p>

**Durak** is an open-source Turkish text preprocessing toolkit from [CDLI](https://cdli.ai). Use it to normalize Turkish casing, tokenize text with character offsets and reduce inflected words to base forms. The Python package includes a Rust extension and bundled language resources. It runs locally without a model download.

**Türkçe** · Durak, Türkçe metinleri arama, etiketleme ve araştırma için hazırlar. Özgün metindeki sözcük konumlarını koruyabilir, Türkçeye özgü harf dönüşümlerini uygulayabilir ve sözcükleri sözlükle ya da ek kurallarıyla çözümleyebilirsiniz.

[Wiki](https://github.com/cdliai/durak/wiki) · [Türkçe başlangıç](https://github.com/cdliai/durak/wiki/Turkce) · [PyPI](https://pypi.org/project/durak-nlp/) · [Project scope](https://github.com/cdliai/durak/blob/main/docs/ROADMAP.md) · [CDLI](https://cdli.ai)

## Install

Use Python 3.9 or later in a virtual environment. Where a wheel is unavailable, building from source requires Rust 1.85 or later.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade durak-nlp
durak version
```

## Find a normalized word in the original text

For annotation or search highlighting, compute offsets on the raw string. Python slices use the same character positions.

```python
from durak import tokenize_with_normalized_offsets

raw = "İğne  IĞDIR!"
token, start, end = tokenize_with_normalized_offsets(raw)[1]
assert token == "ığdır"
assert raw[start:end] == "IĞDIR"
```

## Prepare tokens for search

```python
from durak import Lemmatizer, Pipeline

prepare = Pipeline(["clean", "tokenize"])
tokens = prepare("Çocuklar kitapları okudu.")
assert tokens == ["çocuklar", "kitapları", "okudu", "."]

lemma = Lemmatizer(strategy="lookup")
assert lemma("kitaplar") == "kitap"
```

`lookup` leaves unlisted forms unchanged. The default `hybrid` strategy also tries suffix rules. Set `validate_roots=True` for extra root and suffix-order checks. In 0.5.0, the default heuristic also checks front/back vowel harmony. These operations choose a single reading and may miss context-dependent meanings.

Use `attach_detached_suffixes(tokens, allow_without_apostrophe=False)` when a suffix must have an explicit apostrophe. Attach before filtering stopwords so that a separated `da` survives. The [suffix guide](https://github.com/cdliai/durak/blob/main/docs/design/suffixes.md) covers custom lists and defaults.

```sh
echo "İSTANBUL'da kitaplar" | durak process --format json -
durak lemmatize kitaplar evler
```

## New in 0.5.0

Use written syllables, emoji labels and a configurable lemma cache with [durak-nlp 0.5.0](https://pypi.org/project/durak-nlp/0.5.0/). See the [changelog](https://github.com/cdliai/durak/blob/main/CHANGELOG.md) for changes to token boundaries and suffix rules.

```python
from durak import Lemmatizer, clean_text, syllabify

assert syllabify("Türkçe") == ["Türk", "çe"]
assert clean_text("Güzel 😊", emoji_mode="sentiment") == "güzel [HAPPY]"
lemma = Lemmatizer(cache_size=128, validate_roots=True)
assert lemma("kitaplarımda") == "kitap"
```

Syllables describe spelling. Emoji labels come from a fixed dictionary and cannot determine the sentiment of a sentence. Set `cache_size=0` to disable the per-instance lemma cache.

## Evaluate and contribute

- [API guide](https://github.com/cdliai/durak/blob/main/docs/overview.md) and [architecture](https://github.com/cdliai/durak/blob/main/docs/ARCHITECTURE.md) explain the processing paths and their limits.
- [Lemma regression sets](https://github.com/cdliai/durak/tree/main/resources/tr/lemmas/eval) distinguish dictionary overlap from unseen forms.
- [Turkish brand mentions](https://github.com/cdliai/durak/tree/main/benchmarks/brand_mentions) compares exact spans across three casing methods. On these synthetic examples a small Python implementation of Turkish casing matches Durak. Ambiguous names still need context.
- [Contributing](https://github.com/cdliai/durak/blob/main/CONTRIBUTING.md) · [Issues](https://github.com/cdliai/durak/issues) · [Examples](https://github.com/cdliai/durak/tree/main/examples)

From a source checkout with an active virtual environment and Rust installed, run the same checks used in development.

```sh
python -m pip install -e '.[dev]'
cargo test --locked
ruff check .
mypy python
python -m pytest
```

## Citation and license

Cite Durak using [CITATION.cff](https://github.com/cdliai/durak/blob/main/CITATION.cff) and [Zenodo](https://doi.org/10.5281/zenodo.17477942). Record the package version, revision and resource checksums with your experiment. Code is available under the [MIT license](https://github.com/cdliai/durak/blob/main/LICENSE). See the [lemma dictionary](https://github.com/cdliai/durak/tree/main/resources/tr/lemmas) for its CC0 terms.
