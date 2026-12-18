"""Text normalization utilities."""

from __future__ import annotations

from durak.exceptions import NormalizerError, RustExtensionError

try:
    from durak._durak_core import fast_normalize
except ImportError:

    def fast_normalize(
        text: str,
        lowercase: bool = True,
        handle_turkish_i: bool = True,
    ) -> str:
        raise RustExtensionError("Rust extension not installed. Run: maturin develop")


class Normalizer:
    """
    A configurable Normalizer module backed by Rust.

    Args:
        lowercase (bool): If True, lowercases the text (handling Turkish I/ı).
        handle_turkish_i (bool): Use Turkish I/İ rules during lowercasing.
            With lowercase=False both forms are preserved regardless of this flag.

    Examples:
        >>> Normalizer()("IĞDIR")
        'ığdır'
        >>> Normalizer(handle_turkish_i=False)("IĞDIR")
        'iğdir'
        >>> Normalizer(lowercase=False)("İSTANBUL")
        'İSTANBUL'
    """

    def __init__(self, lowercase: bool = True, handle_turkish_i: bool = True):
        self.lowercase = lowercase
        self.handle_turkish_i = handle_turkish_i

    def __call__(self, text: str) -> str:
        """
        Normalize the input text.

        Args:
            text (str): Input string.

        Returns:
            str: Normalized string.

        Raises:
            NormalizerError: If input is not a string
            RustExtensionError: If Rust extension is not available
        """
        if not isinstance(text, str):
            raise NormalizerError(f"Input must be a string, got {type(text).__name__}")

        if not text:
            return ""

        try:
            # Pass configuration parameters to Rust core in positional form.
            # Some tests patch the backend with positional-only callables.
            return fast_normalize(
                text,
                self.lowercase,
                self.handle_turkish_i,
            )
        except RustExtensionError:
            raise
        except ImportError:
            raise
        except Exception as e:
            raise NormalizerError(f"Normalization failed: {e}") from e

    def __repr__(self) -> str:
        return (
            f"Normalizer(lowercase={self.lowercase}, "
            f"handle_turkish_i={self.handle_turkish_i})"
        )
