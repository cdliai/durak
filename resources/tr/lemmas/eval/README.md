# Lemmatization evaluation

The 150 rows in [gold_standard.tsv](gold_standard.tsv) contain a word form,
an expected lemma and a source label. The set includes dictionary entries
and regression examples, so the result measures agreement with these cases.
It is unsuitable for estimating accuracy on unseen text.

Run from an environment with Durak installed.

    python scripts/evaluate_lemmatizer.py
    python scripts/evaluate_lemmatizer.py --strategy hybrid --verbose
    python scripts/evaluate_lemmatizer.py --strategy hybrid --min-accuracy 0.80

The default check requires 80% accuracy for the hybrid strategy. With
`--strategy all` the threshold applies separately to each strategy. Custom TSV files
use UTF-8, with one word and expected lemma per line and an optional source
column. Lines starting with # are comments.

## Unseen surface forms

[unseen.tsv](unseen.tsv) covers 25 hand-written examples outside the exact
lookup table, including words that should pass through unchanged. Keep the
sets disjoint when expanding lookup coverage. The cases were selected during
debugging and cannot estimate accuracy on a representative corpus.

    python scripts/evaluate_lemmatizer.py --test-set resources/tr/lemmas/eval/unseen.tsv --verbose

Inspect the individual errors, especially stems ending like verbal suffixes.
