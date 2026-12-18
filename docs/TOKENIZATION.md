# Tokenization and character offsets

Use `tokenize` for tokens alone. For highlighting or annotation, pass the untouched string to an offset function. Each span starts at the first character of a match and ends just after the last character. Indices count Python characters, so `text[start:end]` recovers the original spelling. Byte positions and grapheme counts can differ.

```python
from durak import tokenize, tokenize_with_offsets, tokenize_with_normalized_offsets

raw = "İğne  IĞDIR!"
assert tokenize(raw) == ["İğne", "IĞDIR", "!"]
assert tokenize_with_offsets(raw)[1] == ("IĞDIR", 6, 11)
token, start, end = tokenize_with_normalized_offsets(raw)[1]
assert (token, raw[start:end]) == ("ığdır", "IĞDIR")
```

Whitespace separates matches. Punctuation normally produces separate tokens. The default regular expression targets Turkish and basic Latin spelling. Other scripts, combining marks and mixed identifiers need dedicated tests. A URL match can include trailing punctuation.

On the development branch, `e-posta`, `İstanbul'a` and `Ankara’da` each form one token. A detached apostrophe can be rejoined with [suffix attachment](design/suffixes.md). Joining or cleaning tokens changes the relationship between token positions and the source. Preserve the raw spans for annotations.

See the [matching rules](design/tokenizer.md) and [offset tests](../tests/test_tokenizer_offsets.py).
