# Tokenizer design

[Python](../../python/durak/tokenizer.py) provides the regex tokenizer, sentence splitting, registration and optional punctuation removal. [Rust](../../src/lib.rs) implements offset matching. The compiled regular expressions are reused across calls.

The word pattern consumes a letter run, zero or more hyphenated runs and an optional apostrophe suffix. A separate shorter alternative with an optional apostrophe would consume the prefix of `e-posta`. Match URLs and emoticons before punctuation. Keep decimals and numeric ranges together.

Run [offset tests](../../tests/test_tokenizer_offsets.py) against both paths when changing the grammar. Exercise punctuation, multibyte characters, gaps and original spelling. Sentence splitting uses a limited abbreviation list. Custom strategies have their own semantics.

See [usage and limits](../TOKENIZATION.md).
