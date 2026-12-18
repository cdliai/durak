"""
Unit tests for Normalizer class.

Tests configuration parameters (lowercase, handle_turkish_i) to ensure they are
properly applied by the Rust core.
"""

from typing import NoReturn
from unittest.mock import patch

import pytest
from durak.exceptions import NormalizerError
from durak.normalizer import Normalizer


@pytest.fixture
def normalizer() -> Normalizer:
    return Normalizer()


@pytest.mark.parametrize(
    "input_text, expected",
    [
        ("İstanbul", "istanbul"),
        ("IŞIK", "ışık"),
        ("ışık", "ışık"),
        ("ANKARA", "ankara"),
        ("GELİYOR", "geliyor"),
        ("123İ456", "123i456"),
    ],
    ids=[
        "istanbul_case",
        "isik_upper_case",
        "isik_lower_case",
        "ankara_ascii_case",
        "mixed_case",
        "numeric_mixed_case",
    ],
)
def test_turkish_i_handling_contract(normalizer, input_text, expected) -> None:
    assert normalizer(input_text) == expected


def test_empty_string(normalizer) -> None:
    """Test that empty string return immediately without calling backend."""

    with patch("durak.normalizer.fast_normalize") as mock_fast:
        assert normalizer("") == ""
        mock_fast.assert_not_called()


def test_none_input(normalizer) -> None:
    """Test that None input raises NormalizerError."""

    with patch("durak.normalizer.fast_normalize") as mock_fast:
        with pytest.raises(NormalizerError, match="Input must be a string"):
            normalizer(None)
        mock_fast.assert_not_called()


# --- Configuration & Bug Documentation --- #
def test_configuration_flags_stored() -> None:
    """Test that flags passed to __init__ are stored correctly."""

    normalizer = Normalizer(lowercase=False, handle_turkish_i=False)
    assert not normalizer.lowercase
    assert not normalizer.handle_turkish_i


@pytest.mark.parametrize(
    "lowercase,turkish_i,expected",
    [
        (True, True, "iığ"),
        (True, False, "iiğ"),
        (False, True, "İIĞ"),
        (False, False, "İIĞ"),
    ],
)
def test_normalizer_flags(lowercase, turkish_i, expected):
    assert (
        Normalizer(lowercase=lowercase, handle_turkish_i=turkish_i)("İIĞ") == expected
    )


# --- Rust Fallback Test --- #
def test_rust_extension_missing() -> None:
    """Test graceful failure when _durak_core is missing."""

    def mock_fallback(text: str, *args) -> NoReturn:
        raise ImportError("Durak Rust extension is not installed")

    with patch("durak.normalizer.fast_normalize", mock_fallback):
        normalizer = Normalizer()
        with pytest.raises(ImportError, match="Durak Rust extension"):
            normalizer("Any Text")


# --- Representation Test --- #
def test_repr() -> None:
    normalizer = Normalizer(lowercase=True, handle_turkish_i=False)
    assert repr(normalizer) == "Normalizer(lowercase=True, handle_turkish_i=False)"


# --- Edge Cases --- #
def test_whitespace_only(normalizer) -> None:
    """Test whitespace-only strings."""

    with patch("durak.normalizer.fast_normalize") as mock_fast:
        normalizer("   ")
        # Whitespace is currently passed to the backend, so we expect a call.
        mock_fast.assert_called()


def test_long_string(normalizer) -> None:
    """Test long strings."""

    long_text = "a" * 10000
    with patch("durak.normalizer.fast_normalize") as mock_fast:
        normalizer(long_text)
        mock_fast.assert_called()
