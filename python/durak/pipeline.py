"""Pipeline module for composing text processing steps."""

from __future__ import annotations

import re
import warnings
from functools import partial
from typing import Any, Callable, Union

from durak.cleaning import (
    _PRESERVE_CASE_STEPS,
    clean_text,
)
from durak.cleaning import (
    normalize_case as normalize_case_fn,
)
from durak.cleaning import (
    normalize_unicode as normalize_unicode_fn,
)
from durak.exceptions import ConfigurationError, PipelineError
from durak.normalizer import Normalizer
from durak.stopwords import remove_stopwords as remove_stopwords_fn
from durak.suffixes import attach_detached_suffixes
from durak.tokenizer import PUNCT_TOKEN, tokenize

STEP_REGISTRY: dict[str, Callable[..., Any]] = {
    "clean": clean_text,
    "normalize": Normalizer(),
    "tokenize": tokenize,
    "remove_stopwords": remove_stopwords_fn,
    "attach_suffixes": attach_detached_suffixes,
}

StepType = Union[str, Callable[..., Any]]


class Pipeline:
    """
    Composable text processing pipeline.

    Args:
        steps: List of step names (strings) or callable functions

    Raises:
        ConfigurationError: If steps list is empty or contains unknown step names

    Examples:
        >>> pipeline = Pipeline(["clean", "tokenize"])
        >>> tokens = pipeline("Hello world!")
        ['Hello', 'world', '!']

        >>> # With custom callable
        >>> pipeline = Pipeline(["clean", "tokenize", lambda t: [x.upper() for x in t]])
        >>> pipeline("hello")
        ['HELLO']
    """

    def __init__(
        self,
        steps: list[StepType] | None = None,
        *,
        normalize_case: bool = False,
        normalize_unicode: bool = False,
        clean_text: bool = False,
        tokenize: bool = False,
        remove_stopwords: bool = False,
        attach_suffixes: bool = False,
    ):
        """Create a pipeline.

        New API:
            Pipeline(steps)

        Legacy compatibility:
            Pipeline(
                normalize_case=True,
                normalize_unicode=True,
                clean_text=True,
                tokenize=True,
                remove_stopwords=False,
                attach_suffixes=False,
            )
        """

        if steps is None:
            legacy_steps: list[StepType] = []

            if clean_text:
                # Canonical cleaning step that already includes normalization.
                legacy_steps.append("clean")
            else:
                if normalize_unicode:
                    legacy_steps.append(normalize_unicode_fn)
                if normalize_case:
                    legacy_steps.append(partial(normalize_case_fn, mode="lower"))

            if tokenize:
                legacy_steps.append("tokenize")
            if attach_suffixes:
                legacy_steps.append("attach_suffixes")
            if remove_stopwords:
                legacy_steps.append("remove_stopwords")

            steps = legacy_steps

        if not steps:
            raise ConfigurationError("Pipeline must have at least one step")

        self.step_names: list[str] = []
        self.steps: list[Callable[..., Any]] = []

        for step in steps:
            if callable(step):
                self.step_names.append(getattr(step, "__name__", repr(step)))
                self.steps.append(step)
            elif isinstance(step, str):
                if step not in STEP_REGISTRY:
                    raise ConfigurationError(
                        f"Unknown pipeline step: '{step}'. "
                        f"Available steps: {', '.join(STEP_REGISTRY.keys())}"
                    )
                self.step_names.append(step)
                self.steps.append(STEP_REGISTRY[step])
            else:
                raise ConfigurationError(
                    f"Pipeline step must be a string or callable, "
                    f"got {type(step).__name__}"
                )

    def __call__(self, text: str) -> str | list[str]:
        """
        Process text through the pipeline.

        Args:
            text: Input text to process

        Returns:
            Processed result (type depends on pipeline steps)

        Raises:
            PipelineError: If input is not a string or step execution fails
        """
        if not isinstance(text, str):
            raise PipelineError(
                f"Pipeline input must be a string, got {type(text).__name__}"
            )

        doc: Any = text
        for step_name, step in zip(self.step_names, self.steps):
            try:
                if isinstance(doc, str) and (
                    step is remove_stopwords_fn or step is attach_detached_suffixes
                ):
                    raise TypeError("Expected tokens. Add a tokenize step first.")
                doc = step(doc)
            except Exception as e:
                raise PipelineError(f"Pipeline step '{step_name}' failed: {e}") from e
        return doc

    def process(self, text: str) -> str | list[str]:
        """Backward-compatible alias for :meth:`__call__`."""

        return self(text)

    def __repr__(self) -> str:
        return f"Pipeline([{', '.join(repr(name) for name in self.step_names)}])"


def process_text_with_steps(text: str, steps: list[StepType]) -> str | list[str]:
    """
    Convenience function for one-off pipeline processing with custom steps.

    Args:
        text: Input text
        steps: List of step names or callables

    Returns:
        Processed result

    Examples:
        >>> result = process_text_with_steps("Hello world!", ["clean", "tokenize"])
        ['Hello', 'world', '!']
    """
    pipeline = Pipeline(steps)
    return pipeline(text)


def process_text(
    text: str,
    *,
    remove_stopwords: bool = False,
    rejoin_suffixes: bool = False,
    lowercase: bool = True,
    strip_punct: bool = False,
) -> list[str]:
    """
    Simple one-off text processing with common options.

    .. deprecated:: 0.5.0
        Use :class:`Pipeline` for production code.
        This function will be removed in v1.0.

    Executes: clean → tokenize → [rejoin suffixes] → [remove stopwords]

    Args:
        text: Input text to process
        remove_stopwords: Whether to remove stopwords (default: False)
        rejoin_suffixes: Whether to reattach detached suffixes like "ankara ' da"
                         into "ankara'da" (default: False)
        lowercase: Whether to lowercase text during cleaning (default: True)
        strip_punct: Whether to strip punctuation from tokens (default: False)

    Returns:
        List of processed tokens

    Examples:
        >>> from durak import process_text
        >>> tokens = process_text("Türkiye'de NLP zor!")
        >>> tokens
        ["türkiye'de", "nlp", "zor", "!"]

        >>> tokens = process_text("Ankara ' da kaldım.", rejoin_suffixes=True)
        >>> tokens
        ["ankara'da", "kaldım", "."]

        >>> tokens = process_text("Bu bir test", remove_stopwords=True)
        >>> tokens
        ['test']
    """
    warnings.warn(
        "process_text() is deprecated and will be removed in v1.0. "
        "Use Pipeline(['clean', 'tokenize', ...]) instead.",
        DeprecationWarning,
        stacklevel=2,
    )

    if not isinstance(text, str):
        raise PipelineError(f"Input must be a string, got {type(text).__name__}")

    if not text:
        return []

    return _process_tokens(
        text,
        lowercase=lowercase,
        rejoin_suffixes=rejoin_suffixes,
        strip_punct=strip_punct,
        remove_stopwords=remove_stopwords,
    )


def _process_tokens(
    text: str,
    *,
    lowercase: bool = True,
    rejoin_suffixes: bool = False,
    strip_punct: bool = False,
    remove_stopwords: bool = False,
    keep_emoji: bool = True,
) -> list[str]:
    """Shared path for CLI commands and the legacy process_text API."""
    cleaned_result = clean_text(
        text,
        steps=None if lowercase else _PRESERVE_CASE_STEPS,
        emoji_mode="keep" if keep_emoji else "remove",
    )
    if isinstance(cleaned_result, tuple):
        cleaned = cleaned_result[0]
    else:
        cleaned = cleaned_result

    tokens = tokenize(cleaned)

    if rejoin_suffixes:
        tokens = attach_detached_suffixes(tokens)

    if strip_punct:
        tokens = [t for t in tokens if not re.fullmatch(PUNCT_TOKEN, t)]

    if remove_stopwords:
        tokens = remove_stopwords_fn(tokens)

    return tokens
