# Turkish Lemma Dictionary

## Overview

This directory contains lemma dictionaries for Turkish language processing. The dictionary maps inflected word forms to their base lemmas (dictionary forms).

## Format

**File:** `turkish_lemma_dict.txt`  
**Format:** Tab-separated values (TSV)
```
inflected_form<TAB>lemma
```

Example:
```
kitaplar	kitap
evler	ev
geliyorum	gel
```

## Coverage and limits

The current table maps 1,329 distinct forms to 105 lemmas. It mixes curated
entries with generated inflection paradigms. It has no measured corpus coverage.
Forms such as `yazar` have multiple readings. The lookup stores one answer per
form and cannot select a reading from sentence context.

Review additions for vowel harmony, buffer consonants, stem changes and
homographs. Preserve UTF-8 and LF, check duplicate keys and update
`resources/metadata.json` with `python scripts/generate_resource_metadata.py`.
Rebuild the extension and run the [evaluation](eval/README.md).

## License

CC0 1.0 Universal (Public Domain Dedication)

This work is curated for the Durak project and is freely available for research and commercial use.
