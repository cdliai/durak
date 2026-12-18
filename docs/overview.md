# Durak at a glance

[Durak](https://github.com/cdliai/durak) is [CDLI](https://cdli.ai)'s open-source toolkit for preparing Turkish text in Python. The Rust extension ships with the Python package. Processing runs locally.

| If you need to… | Start with | What to keep |
| --- | --- | --- |
| Highlight a match in a document | [Raw or normalized offsets](TOKENIZATION.md) | The original string and half-open span |
| Prepare searchable tokens | [Cleaning](design/cleaning.md) and [tokenization](design/tokenizer.md) | The cleaning steps and casing policy |
| Rejoin separated suffixes | [Attachment](design/suffixes.md) | The apostrophe and suffix policy |
| Reduce vocabulary variation | [Lemmatizer](design/lemmatizer.md) | Strategy, validation flags and resource version |
| Count written syllables | [Syllabification](design/syllabification.md) | Original spelling and punctuation policy |

For installation and examples see the [Wiki](https://github.com/cdliai/durak/wiki) or [Türkçe başlangıç](https://github.com/cdliai/durak/wiki/Turkce). See the [scope](ROADMAP.md) and [architecture](ARCHITECTURE.md) before proposing a new module.
