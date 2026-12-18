"""Read Durak's bundled resource files.

In a source checkout the files live in ``<repo>/resources``. Wheels and
sdists don't ship that folder; instead the Rust extension embeds the files
the Python side needs at compile time (``include_str!`` in ``src/lib.rs``).
Prefer the on-disk copy when it exists, so edits in a checkout take effect
without a rebuild, and fall back to the embedded copy otherwise.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

RESOURCES_DIR = Path(__file__).resolve().parent.parent.parent / "resources"


def _embedded_getters() -> dict[str, Callable[[], str]]:
    from durak import _durak_core as core

    return {
        "tr/config/apostrophes.txt": core.get_apostrophes,
        "tr/emoji_sentiment.json": core.get_emoji_sentiment,
        "tr/stopwords/metadata.json": core.get_stopwords_metadata,
        "tr/stopwords/base/turkish.txt": lambda: "\n".join(core.get_stopwords_base()),
        "tr/stopwords/domains/social_media.txt": lambda: "\n".join(
            core.get_stopwords_social_media()
        ),
        "tr/labels/DETACHED_SUFFIXES.txt": lambda: "\n".join(
            core.get_detached_suffixes()
        ),
    }


def _embedded_name(path: Path) -> str | None:
    try:
        return path.resolve().relative_to(RESOURCES_DIR).as_posix()
    except ValueError:
        return None


def exists(path: Path) -> bool:
    """True if ``path`` is on disk or is a bundled resource with an embedded copy."""
    if path.is_file():
        return True
    name = _embedded_name(path)
    if name is None:
        return False
    try:
        return name in _embedded_getters()
    except ImportError:
        return False


def read_text(path: Path) -> str:
    """Read ``path``; if it's a missing bundled resource, use the embedded copy.

    Raises FileNotFoundError for anything else that doesn't exist, so callers
    keep their existing error handling for user-supplied paths.
    """
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        relative = _embedded_name(path)
        if relative is None:
            raise
        try:
            getter = _embedded_getters().get(relative)
        except ImportError:  # extension not built
            getter = None
        if getter is None:
            raise
        return getter()
