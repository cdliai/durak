"""Bundled resources must be readable without the repo's resources/ folder.

Wheels and sdists don't ship resources/, so installed copies of durak read
the files embedded in the Rust extension instead.
"""

from pathlib import Path

import pytest
from durak import _resources

EMBEDDED = [
    "tr/emoji_sentiment.json",
    "tr/stopwords/metadata.json",
    "tr/stopwords/base/turkish.txt",
    "tr/stopwords/domains/social_media.txt",
    "tr/labels/DETACHED_SUFFIXES.txt",
]


def _content_lines(text: str) -> list[str]:
    return [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


@pytest.mark.parametrize("name", EMBEDDED)
def test_embedded_copy_matches_checkout(name, tmp_path, monkeypatch):
    checkout_resources = Path(__file__).resolve().parents[1] / "resources"
    on_disk = (checkout_resources / name).read_text(encoding="utf-8")

    # pretend we're installed: the resources folder isn't there
    monkeypatch.setattr(_resources, "RESOURCES_DIR", tmp_path)
    missing = tmp_path / name
    assert _resources.exists(missing)
    embedded = _resources.read_text(missing)

    if name.endswith(".json"):
        assert embedded == on_disk
    else:
        assert _content_lines(embedded) == _content_lines(on_disk)


def test_unknown_missing_file_still_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(_resources, "RESOURCES_DIR", tmp_path)
    assert not _resources.exists(tmp_path / "tr" / "nope.txt")
    with pytest.raises(FileNotFoundError):
        _resources.read_text(tmp_path / "tr" / "nope.txt")
    with pytest.raises(FileNotFoundError):
        _resources.read_text(Path("/definitely/not/here.txt"))
