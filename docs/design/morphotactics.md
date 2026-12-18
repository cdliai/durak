# Suffix order in Turkish

Stripping a plausible ending can produce a plausible but incorrect stem. The optional [Rust classifier](../../src/morphotactics.rs) checks whether a proposed sequence can occupy successive grammatical slots.

| Reading | Order from the stem | Example |
| --- | --- | --- |
| Nominal | plural → possessive → case | `kitap + lar + ım + da` |
| Verbal | voice → negation → tense/aspect → person | `yaz + mış + lar` |

The stripper encounters `da` first, then `ım` and finally `lar`. For each candidate it prepends the new inner suffix to previously removed endings in reverse removal order. This reconstructs the sequence from the stem outwards. In the nominal reading, `da + lar` cannot replace `lar + da`.

Ambiguous endings can have nominal and verbal readings. After a tense marker, `lar` and `ler` can mark verbal agreement. Otherwise a nominal plural normally ends stripping. A possible aorist before plural needs additional evidence from known roots. This protects words such as `defter`. The classifier is shared across calls.

```python
from durak import Lemmatizer

lemma = Lemmatizer(validate_roots=True)
assert lemma("kitaplarımda") == "kitap"
assert lemma("yazmışlar") == "yaz"
assert lemma("kitapdalar") != "kitap"
```

Slot validation covers part of Turkish morphology. Some unknown endings pass through permissively and compound suffixes can be treated as a unit. The algorithm chooses a path greedily and cannot disambiguate a sentence. See [strategy selection](lemmatizer.md) and the [native tests](../../src/lib.rs).
