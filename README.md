# Durak · Türkçe doğal dil işleme / Turkish NLP

[![Tests](https://github.com/cdliai/durak/actions/workflows/tests.yml/badge.svg)](https://github.com/cdliai/durak/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/cdliai/durak/blob/main/LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.17477942.svg)](https://doi.org/10.5281/zenodo.17477942)

<p align="center">
  <img src="https://raw.githubusercontent.com/cdliai/durak/main/docs/durak.svg" alt="Durak logo" width="128" />
</p>

[CDLI](https://cdli.ai) · [Türkçe rehber](https://github.com/cdliai/durak/wiki/Turkce) · [English guide](https://github.com/cdliai/durak/wiki) · [PyPI](https://pypi.org/project/durak-nlp/) · [GitHub](https://github.com/cdliai/durak)

**Türkçe** · Durak, [CDLI](https://cdli.ai/acik-kaynak) tarafından Python ve Rust ile geliştirilen açık kaynaklı bir Türkçe metin işleme kütüphanesidir. Arama ve etiketleme için Türkçe harfleri dönüştürür, sözcüklerin metindeki konumlarını korur ve çekimli sözcüklerin köklerini bulur. Dil kaynakları pakete dahildir. İşlemler yerel olarak çalışır.

**English** · Durak is an open-source Turkish NLP library from [CDLI](https://cdli.ai/en/open-source). It handles Turkish casing, tokenization with character offsets and lemmatization for search and annotation. The Python package includes a Rust extension and language resources. Processing runs locally without a model download.

## Kurulum / Installation

Python 3.9 veya üstüyle sanal ortam kullanın. Hazır paket bulunmayan sistemlerde kaynak koddan derleme için Rust 1.85 veya üstü gerekir.

Use Python 3.9 or later in a virtual environment. Where a wheel is unavailable, building from source requires Rust 1.85 or later.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade durak-nlp
durak version
```

## Özgün metinde arama / Source spans

Arama için `ığdır` biçimini kullanırken ekranda özgün `IĞDIR` yazımını gösterebilirsiniz. Konumları temizlikten önce alın. Dönen başlangıç ve bitiş değerleri Python dizge dilimleriyle uyumludur.

For annotation or search highlighting, compute offsets on the raw string. Python slices use the same character positions.

```python
from durak import tokenize_with_normalized_offsets

raw = "İğne  IĞDIR!"
token, start, end = tokenize_with_normalized_offsets(raw)[1]
assert token == "ığdır"
assert raw[start:end] == "IĞDIR"
```

## Sözcüklere ayırma ve kök bulma / Tokenization and lemmatization

```python
from durak import Lemmatizer, Pipeline

prepare = Pipeline(["clean", "tokenize"])
tokens = prepare("Çocuklar kitapları okudu.")
assert tokens == ["çocuklar", "kitapları", "okudu", "."]

lemma = Lemmatizer(strategy="lookup")
assert lemma("kitaplar") == "kitap"
```

`lookup` sözlükte bulamadığı sözcüğü korur. Varsayılan `hybrid` stratejisi ek kurallarını da dener. 0.5.0 sürümünde bu kurallar büyük ünlü uyumunu denetler. `validate_roots=True` ek sırasını ve kök adaylarını ayrıca kontrol eder. Durak her sözcük için tek sonuç verir. Anlamı cümle bağlamına göre seçmez.

`lookup` leaves unlisted forms unchanged. The default `hybrid` strategy also tries suffix rules. Set `validate_roots=True` for extra root and suffix-order checks. In 0.5.0, the default heuristic also checks front/back vowel harmony. These operations choose a single reading and may miss context-dependent meanings.

Kesme işaretiyle ayrılan ekleri birleştirmek için `attach_detached_suffixes(tokens, allow_without_apostrophe=False)` kullanın. Ayrı yazılan `da` gibi ekleri kaybetmemek için bu adımı durak sözcüklerini filtrelemeden önce uygulayın.

Use `attach_detached_suffixes(tokens, allow_without_apostrophe=False)` when a suffix must have an explicit apostrophe. Attach before filtering stopwords so that a separated `da` survives. The [suffix guide](https://github.com/cdliai/durak/blob/main/docs/design/suffixes.md) covers custom lists and defaults.

```sh
echo "İSTANBUL'da kitaplar" | durak process --format json -
durak lemmatize kitaplar evler
```

## 0.5.0 ile gelenler / New in 0.5.0

Yazılı sözcükleri hecelerine ayırabilir, emojileri etiketleyebilir ve sık karşılaştığınız sözcüklerin sonuçlarını önbelleğe alabilirsiniz. Sözcük sınırları ve ek kurallarındaki değişiklikler için [sürüm notlarına](https://github.com/cdliai/durak/blob/v0.5.0/CHANGELOG.md) bakın.

Use written syllables, emoji labels and a configurable lemma cache with [durak-nlp 0.5.0](https://pypi.org/project/durak-nlp/0.5.0/). See the [changelog](https://github.com/cdliai/durak/blob/main/CHANGELOG.md) for changes to token boundaries and suffix rules.

```python
from durak import Lemmatizer, clean_text, syllabify

assert syllabify("Türkçe") == ["Türk", "çe"]
assert clean_text("Güzel 😊", emoji_mode="sentiment") == "güzel [HAPPY]"
lemma = Lemmatizer(cache_size=128, validate_roots=True)
assert lemma("kitaplarımda") == "kitap"
```

Heceleme yazıma dayanır. Emoji etiketleri sözlükten gelir ve cümlenin duygusunu tek başına belirleyemez. Önbelleği kapatmak için `cache_size=0` kullanın.

Syllables describe spelling. Emoji labels come from a fixed dictionary and cannot determine the sentiment of a sentence. Set `cache_size=0` to disable the per-instance lemma cache.

## Değerlendirme ve katkı / Evaluation and contributions

Bir hata düzeltmesi, test veya belgeyle katkıda bulunabilirsiniz. PR’ınız birleştirildiğinde GitHub profiliniz ve PR bağlantınız [CDLI katkı verenler listesine](https://cdli.ai/acik-kaynak/katki-verenler) otomatik olarak eklenir. Liste altı saatte bir yenilenir.

Contribute a fix, a test or a documentation change. Once your PR is merged, your GitHub profile and pull request appear in the [CDLI contributor directory](https://cdli.ai/en/open-source/contributors). The directory refreshes every six hours.

[API rehberinde](https://github.com/cdliai/durak/blob/main/docs/overview.md) kullanım alanlarını, [araştırma örneğinde](https://github.com/cdliai/durak/wiki/Research-Alignment) ölçüm yöntemini ve sınırlarını inceleyebilirsiniz. Hata bildirirken kısa bir girdi, beklediğiniz sonuç ve `durak version` çıktısını ekleyin.

- [API guide](https://github.com/cdliai/durak/blob/main/docs/overview.md) and [architecture](https://github.com/cdliai/durak/blob/main/docs/ARCHITECTURE.md) explain the processing paths and their limits.
- [Lemma regression sets](https://github.com/cdliai/durak/tree/main/resources/tr/lemmas/eval) distinguish dictionary overlap from unseen forms.
- [Turkish brand mentions](https://github.com/cdliai/durak/tree/main/benchmarks/brand_mentions) compares exact spans across three casing methods. On these synthetic examples a small Python implementation of Turkish casing matches Durak. Ambiguous names still need context.
- [Contributing](https://github.com/cdliai/durak/blob/main/CONTRIBUTING.md) · [Issues](https://github.com/cdliai/durak/issues) · [Examples](https://github.com/cdliai/durak/tree/main/examples)

Kaynak dizininde sanal ortamı etkinleştirip Rust kurulumunu tamamladıktan sonra testleri çalıştırabilirsiniz.

From a source checkout with an active virtual environment and Rust installed, run the same checks used in development.

```sh
python -m pip install -e '.[dev]'
cargo test --locked
ruff check .
mypy python
python -m pytest
```

## Atıf ve lisans / Citation and license

Araştırmalarda paket sürümü ve kaynak dosyalarının sağlama değerleriyle birlikte [atıf kaydını](https://github.com/cdliai/durak/blob/main/CITATION.cff) kullanın. Kod MIT, kök sözlüğü CC0 lisansıyla sunulur.

Cite Durak using [CITATION.cff](https://github.com/cdliai/durak/blob/main/CITATION.cff) and [Zenodo](https://doi.org/10.5281/zenodo.17477942). Record the package version, revision and resource checksums with your experiment. Code is available under the [MIT license](https://github.com/cdliai/durak/blob/main/LICENSE). See the [lemma dictionary](https://github.com/cdliai/durak/tree/main/resources/tr/lemmas) for its CC0 terms.
