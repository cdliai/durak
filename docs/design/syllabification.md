# Turkish syllabification

[Durak](../../python/durak/syllabification.py) splits written words. The [Rust implementation](../../src/syllabification.rs) scans vowel nuclei from left to right. Adjacent vowels split. A single intervening consonant joins the next vowel. For clusters the final consonant starts the next syllable. Compare `a-i-le`, `ki-tap` and `Türk-çe` with the [Turkish Language Association spelling guide](https://tdk.gov.tr/icerik/yazim-kurallari/hece-yapisi-ve-satir-sonunda-kelimelerin-bolunmesi/).

```python
from durak import Syllabifier, count_syllables, syllabify

# Count written syllables in a verse.
line = "Bir güzel gün"
assert sum(count_syllables(w) for w in line.split()) == 4

# Mark boundaries for a speech preparation script.
assert syllabify("merhaba", separator="-") == "mer-ha-ba"
assert Syllabifier().analyze("kitap").structure == ["CV", "CVC"]

# Find candidates with the same written final syllable.
words = ["kitap", "hitap", "okul"]
assert [w for w in words if syllabify(w)[-1] == "tap"] == ["kitap", "hitap"]
```

`C` denotes a consonant and `V` a vowel. Apostrophes remain in the original spelling. A nonempty token without a vowel stays in one piece. Empty input counts as zero and `syllabify("")` raises `ValueError`.

Loanwords, abbreviations and names can differ in speech. The final-stress field is a heuristic. Verify pronunciation, rhyme and stress separately for speech or poetry applications. See [tests](../../tests/test_syllabification.py).
