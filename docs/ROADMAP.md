# Project scope and priorities

Durak helps Python developers and researchers turn Turkish text into reproducible tokens, source spans and lightweight linguistic features. It should be possible to explain a result from the input, options, code revision and resource files.

## Core

- Preserve Turkish spelling and distinguish raw source spans from transformed text.
- Keep cleaning, tokenization, suffix handling and stopword policy composable.
- Offer lightweight dictionary and rule-based morphology with explicit limits.
- Ship the data the package needs. Keep the default install usable offline.

Written syllables, emoji labels and Ottoman transliteration are opt-in tools. Historical spelling rules belong in `durak.ottoman` so they cannot silently change modern Turkish processing.

## Priorities

1. **Correctness.** Collect small failing examples with expected output and a counterexample. Check both tokenization paths and the installed package.
2. **Evaluation.** Track dictionary hits separately from unseen forms. Seek independently annotated, licensed samples from different domains before publishing accuracy estimates. Keep ambiguity and false positives visible.
3. **Performance.** Profile representative inputs. Report machine, interpreter, build mode, corpus, cache state and output differences before comparing timings.
4. **Interoperability.** Prefer examples with ordinary strings, token lists and offsets. Add an adapter only when it solves a repeated integration problem without adding a required model download.

## Boundaries

Model training, a hosted inference service, vector search, general-purpose vectorizers and vendor-specific data connectors are downstream applications. Integrations can live in examples or independent packages. A complete context-aware morphological analyzer would require a separate design and evaluation corpus.

An open issue records a proposal or a defect. It implies no release date. For changes to defaults, include a migration example and a regression test for the old failure. For new data, identify origin, rights, checksum and evaluation split.
