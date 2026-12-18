from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache, partial
from time import perf_counter
from typing import Literal, NamedTuple

from durak.exceptions import ConfigurationError, LemmatizerError, RustExtensionError

try:
    from durak._durak_core import lookup_lemma, strip_suffixes, strip_suffixes_validated
except ImportError:

    def lookup_lemma(word: str) -> str | None:
        raise RustExtensionError("Rust extension not installed. Run: maturin develop")

    def strip_suffixes(word: str) -> str:
        raise RustExtensionError("Rust extension not installed. Run: maturin develop")

    def strip_suffixes_validated(
        word: str,
        strict: bool = False,
        min_root_length: int = 2,
        check_harmony: bool = True,
    ) -> str:
        raise RustExtensionError("Rust extension not installed. Run: maturin develop")


Strategy = Literal["lookup", "heuristic", "hybrid"]


@dataclass
class LemmatizerMetrics:
    """Performance metrics for lemmatization strategies.

    Tracks call counts, timing, and cache efficiency to enable:
    - Data-driven strategy selection
    - Performance debugging
    - Research reproducibility
    - Production monitoring

    Attributes:
        total_calls: Total number of lemmatization calls
        lookup_hits: Number of successful dictionary lookups
        lookup_misses: Number of failed dictionary lookups
        heuristic_calls: Number of heuristic suffix stripping calls
        total_time: Total time spent in lemmatization (seconds)
        lookup_time: Time spent in dictionary lookup (seconds)
        heuristic_time: Time spent in heuristic processing (seconds)
        cache_hit_rate: Percentage of successful lookups (0.0-1.0)
        avg_call_time_ms: Average time per call in milliseconds
    """

    total_calls: int = 0
    lookup_hits: int = 0
    lookup_misses: int = 0
    heuristic_calls: int = 0

    total_time: float = 0.0
    lookup_time: float = 0.0
    heuristic_time: float = 0.0

    cache_hit_rate: float = field(init=False)
    avg_call_time_ms: float = field(init=False)

    def __post_init__(self) -> None:
        """Compute derived metrics."""
        self.cache_hit_rate = (
            self.lookup_hits / self.total_calls if self.total_calls > 0 else 0.0
        )
        self.avg_call_time_ms = (
            (self.total_time / self.total_calls) * 1000 if self.total_calls > 0 else 0.0
        )

    def __str__(self) -> str:
        """Human-readable metrics summary."""
        return f"""
Lemmatizer Metrics:
  Total Calls: {self.total_calls:,}
  Lookup Hits: {self.lookup_hits:,} ({self.cache_hit_rate:.1%})
  Lookup Misses: {self.lookup_misses:,}
  Heuristic Fallbacks: {self.heuristic_calls:,}
  Avg Call Time: {self.avg_call_time_ms:.3f}ms
  Lookup Time: {self.lookup_time:.3f}s
  Heuristic Time: {self.heuristic_time:.3f}s
        """.strip()

    def to_dict(self) -> dict[str, float | int]:
        """Export metrics as dictionary for logging/analysis."""
        return {
            "total_calls": self.total_calls,
            "lookup_hits": self.lookup_hits,
            "lookup_misses": self.lookup_misses,
            "heuristic_calls": self.heuristic_calls,
            "cache_hit_rate": self.cache_hit_rate,
            "avg_call_time_ms": self.avg_call_time_ms,
            "total_time": self.total_time,
            "lookup_time": self.lookup_time,
            "heuristic_time": self.heuristic_time,
        }


class CacheInfo(NamedTuple):
    """Statistics for one lemmatizer's result cache."""

    hits: int
    misses: int
    maxsize: int
    currsize: int


def _resolve(
    metrics: LemmatizerMetrics | None,
    word: str,
    strategy: Strategy,
    validate_roots: bool,
    strict_validation: bool,
    min_root_length: int,
) -> tuple[str, bool]:
    """Return the lemma and lookup outcome. Time only actual backend work."""
    if strategy != "heuristic":
        if metrics is not None:
            start = perf_counter()
        lemma = lookup_lemma(word)
        if metrics is not None:
            metrics.lookup_time += perf_counter() - start
        if lemma is not None:
            return lemma, True
        if strategy == "lookup":
            return word, False

    if metrics is not None:
        start = perf_counter()
    if validate_roots:
        result = strip_suffixes_validated(
            word, strict=strict_validation, min_root_length=min_root_length
        )
    else:
        result = strip_suffixes(word)
    if metrics is not None:
        metrics.heuristic_time += perf_counter() - start
    return result, False


class Lemmatizer:
    """
    Tiered Lemmatizer backed by Rust.

    Strategies:
    - lookup: Use only the exact dictionary
      (fastest, high precision, low recall on OOV).
    - heuristic: Use only suffix stripping (fast, works on OOV, lower precision).
    - hybrid: Try lookup first, fallback to heuristic (default).

    Args:
        strategy: Lemmatization strategy (lookup, heuristic, hybrid)
        validate_roots: Enable root validity checking for heuristic mode
        strict_validation: Require roots to be in lemma dictionary
        min_root_length: Minimum acceptable root length (characters)
        collect_metrics: Enable performance metrics collection
        cache_size: Maximum cached results per instance (0 disables caching).
    """

    def __init__(
        self,
        strategy: Strategy = "hybrid",
        validate_roots: bool = False,
        strict_validation: bool = False,
        min_root_length: int = 2,
        collect_metrics: bool = False,
        cache_size: int = 10_000,
    ):
        valid_strategies = ("lookup", "heuristic", "hybrid")
        if strategy not in valid_strategies:
            raise ConfigurationError(
                f"Unknown strategy: '{strategy}'. "
                f"Valid options: {', '.join(valid_strategies)}"
            )

        if min_root_length < 1:
            raise ConfigurationError("min_root_length must be at least 1")

        if type(cache_size) is not int or cache_size < 0:
            raise ConfigurationError("cache_size must be a non-negative integer")

        self.cache_size = cache_size
        self.strategy: Strategy = strategy
        self.validate_roots: bool = validate_roots
        self.strict_validation: bool = strict_validation
        self.min_root_length: int = min_root_length
        self.collect_metrics: bool = collect_metrics
        self._metrics: LemmatizerMetrics | None = (
            LemmatizerMetrics() if collect_metrics else None
        )

        self._init_cache()

    def _init_cache(self) -> None:
        # Do not capture self in the wrapper. A discarded instance can release
        # its cached text immediately without waiting for cyclic GC.
        self._cached = (
            lru_cache(maxsize=self.cache_size)(partial(_resolve, self._metrics))
            if self.cache_size
            else None
        )

    def __getstate__(self) -> dict:
        """Exclude cached text and the non-picklable LRU wrapper."""
        return {k: v for k, v in vars(self).items() if k != "_cached"}

    def __setstate__(self, state: dict) -> None:
        self.cache_size = 10_000
        vars(self).update(state)
        self._init_cache()

    def get_cache_info(self) -> CacheInfo | None:
        """Return LRU statistics separately from dictionary lookup metrics."""
        if self._cached is None:
            return None
        info = self._cached.cache_info()
        return CacheInfo(info.hits, info.misses, self.cache_size, info.currsize)

    def clear_cache(self) -> None:
        """Clear cached results and LRU statistics for this instance."""
        if self._cached is not None:
            self._cached.cache_clear()

    def __call__(self, word: str) -> str:
        """Lemmatize a word.

        Args:
            word: Input word to lemmatize

        Returns:
            Lemmatized form of the word

        Raises:
            LemmatizerError: If input is not a string
            RustExtensionError: If Rust extension is not available
        """
        if not isinstance(word, str):
            raise LemmatizerError(f"Input must be a string, got {type(word).__name__}")

        if not word:
            return ""

        try:
            return self._lemmatize(word)
        except RustExtensionError:
            raise
        except Exception as e:
            raise LemmatizerError(f"Lemmatization failed: {e}") from e

    def _lemmatize(self, word: str) -> str:
        metrics = self._metrics
        if metrics is not None:
            start = perf_counter()
        key = (
            word,
            self.strategy,
            self.validate_roots,
            self.strict_validation,
            self.min_root_length,
        )
        if self._cached is None:
            result, lookup_hit = _resolve(metrics, *key)
        else:
            result, lookup_hit = self._cached(*key)

        # Count logical outcomes even when the LRU avoids a backend call.
        if metrics is not None:
            metrics.total_calls += 1
            if lookup_hit:
                metrics.lookup_hits += 1
            elif self.strategy != "heuristic":
                metrics.lookup_misses += 1
            if not lookup_hit and self.strategy != "lookup":
                metrics.heuristic_calls += 1
            metrics.total_time += perf_counter() - start
        return result

    def get_metrics(self) -> LemmatizerMetrics:
        """Return collected metrics.

        Returns:
            LemmatizerMetrics: Performance metrics snapshot

        Raises:
            ConfigurationError: If metrics collection is not enabled
        """
        if self._metrics is None:
            raise ConfigurationError(
                "Metrics not enabled. Initialize with collect_metrics=True."
            )
        return replace(self._metrics)

    def reset_metrics(self) -> None:
        """Reset all metrics to zero.

        Useful for:
        - Benchmarking specific corpus segments
        - Measuring performance after warmup
        - Isolating evaluation phases

        Raises:
            ConfigurationError: If metrics collection is not enabled
        """
        if not self.collect_metrics:
            raise ConfigurationError(
                "Metrics not enabled. Initialize with collect_metrics=True."
            )
        assert self._metrics is not None
        # Keep the object referenced by the cache's timing callback.
        vars(self._metrics).update(vars(LemmatizerMetrics()))

    def __repr__(self) -> str:
        parts = [f"strategy='{self.strategy}'"]
        if self.validate_roots:
            parts.append("validate_roots=True")
            if self.strict_validation:
                parts.append("strict_validation=True")
            if self.min_root_length != 2:
                parts.append(f"min_root_length={self.min_root_length}")
        if self.collect_metrics:
            parts.append("collect_metrics=True")
        if self.cache_size != 10_000:
            parts.append(f"cache_size={self.cache_size}")
        return f"Lemmatizer({', '.join(parts)})"
