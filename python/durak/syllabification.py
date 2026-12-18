"""Rule-based Turkish syllabification, preserving original spelling."""

from __future__ import annotations

from dataclasses import dataclass
from typing import overload

from . import _durak_core


@dataclass
class SyllableInfo:
    """Detailed syllable information for a word.

    Attributes:
        word: Original word
        syllables: List of syllables
        count: Number of syllables
        structure: Syllable structure patterns (e.g., ['CV', 'CVC', 'CV'])
        stress_pattern: Stress pattern (0=unstressed, 1=primary stress)
                       In Turkish, primary stress is typically on final syllable
    """

    word: str
    syllables: list[str]
    count: int
    structure: list[str]
    stress_pattern: list[int]


@overload
def syllabify(word: str, separator: None = None) -> list[str]: ...


@overload
def syllabify(word: str, separator: str) -> str: ...


def syllabify(word: str, separator: str | None = None) -> list[str] | str:
    """Split one word, optionally joining its syllables with a separator.

    Apostrophes are preserved. A vowel-less token stays in one piece.
    """
    if not word:
        raise ValueError("Word cannot be empty")
    if separator is None:
        return _durak_core.syllabify(word)
    return _durak_core.syllabify_with_separator(word, separator)


def count_syllables(word: str) -> int:
    """Count syllable units without building a list. Empty input returns zero."""
    return _durak_core.syllable_count(word)


class Syllabifier:
    """Report syllables, structure and a final-stress heuristic."""

    def analyze(self, word: str) -> SyllableInfo:
        """Analyze syllable structure of a Turkish word.

        Args:
            word: Turkish word to analyze

        Returns:
            SyllableInfo object with detailed analysis

        Examples:
            >>> syl = Syllabifier()
            >>> info = syl.analyze("kitap")
            >>> info.syllables
            ['ki', 'tap']
            >>> info.structure
            ['CV', 'CVC']
            >>> info.stress_pattern
            [0, 1]
        """
        syllables = syllabify(word)
        count = len(syllables)

        # Determine syllable structure (CV, CVC, V, VC, etc.)
        structure = [self._get_structure(syl) for syl in syllables]

        # Turkish stress pattern: typically final syllable (exceptions exist)
        # For now, simple rule: last syllable gets primary stress
        stress_pattern = [0] * count
        if count > 0:
            stress_pattern[-1] = 1

        return SyllableInfo(
            word=word,
            syllables=syllables,
            count=count,
            structure=structure,
            stress_pattern=stress_pattern,
        )

    def count(self, word: str) -> int:
        """Count syllables in a word.

        Convenience method, equivalent to count_syllables().

        Args:
            word: Turkish word

        Returns:
            Number of syllables
        """
        return count_syllables(word)

    @staticmethod
    def _get_structure(syllable: str) -> str:
        """Determine the structure pattern of a syllable.

        Args:
            syllable: Single syllable

        Returns:
            Structure pattern (e.g., 'CV', 'CVC', 'V', 'VC')
        """
        vowels = "aeıioöuüâîûAEIİOÖUÜÂÎÛ"
        pattern = []

        for char in syllable:
            if char in vowels:
                pattern.append("V")
            elif char.isalpha():
                pattern.append("C")

        return "".join(pattern)


# Convenience exports
__all__ = [
    "syllabify",
    "count_syllables",
    "Syllabifier",
    "SyllableInfo",
]
