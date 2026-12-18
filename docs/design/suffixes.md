# Detached Turkish suffixes

## Purpose

Tokenizers sometimes separate the suffix in `Ankara'da` into three tokens. Joining them before removing stopwords preserves the location marker `da`. In `Ali de geldi`, `de` is a separate word. When the input is ordinary prose, require an apostrophe to avoid joining it to `Ali`.

```python
from durak import attach_detached_suffixes

join = attach_detached_suffixes
assert join(["Ankara", "'", "da"]) == ["Ankara'da"]
assert join(["Ali", "de", "geldi"], allow_without_apostrophe=False) == ["Ali", "de", "geldi"]
assert join(["İzmir", "’", "İN"], suffixes=["in"]) == ["İzmir’İN"]
assert join(["ev", "de"], suffixes=[]) == ["ev", "de"]
```

## Algorithm and options

[The implementation](../../python/durak/suffixes.py) scans left to right. A base needs at least one alphabetic character. It tries base + apostrophe + suffix first. If `allow_without_apostrophe=True` (the compatibility default), it also tries base + suffix. It advances past all consumed tokens. The result preserves the input token spelling.

`suffixes=None` selects the [bundled list](../../resources/tr/labels/DETACHED_SUFFIXES.txt). Matching uses Turkish lowercasing. `apostrophes=None` selects the [configured punctuation](../../resources/tr/config/apostrophes.txt). An explicit iterable replaces either default. `clean_text` can convert a curly apostrophe to a straight one before this step.

## Limits

This operation joins strings. It cannot distinguish every conjunction, check the intended meaning or preserve offsets automatically. For source alignment keep [raw spans](../TOKENIZATION.md). See [suffix tests](../../tests/test_suffixes.py).
