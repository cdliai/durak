"""Bundled resources must be readable without the repo's resources/ folder.

Wheels and sdists don't ship resources/, so installed copies of durak read
the files embedded in the Rust extension instead.
"""

from pathlib import Path

import pytest
from durak import _resources

EMBEDDED = [
    "tr/config/apostrophes.txt",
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


def test_lemma_inventory():
    from hashlib import sha256

    from durak import get_resource_info
    from durak._durak_core import lookup_lemma

    path = _resources.RESOURCES_DIR / "tr/lemmas/turkish_lemma_dict.txt"
    rows = path.read_text(encoding="utf-8").splitlines()
    info = get_resource_info()["lemma_dictionary"]
    assert info["checksum"] == sha256(path.read_bytes()).hexdigest()
    assert info["item_count"] == len(rows)
    forms = dict(line.split("\t") for line in rows)
    assert len(forms) == len(rows)
    for word, root in forms.items():
        assert word.isalpha() and root.isalpha()
        assert lookup_lemma(word) == root
    for word in ["arabaa", "öğrencii", "anlaiyor", "gelmak", "okullар"]:
        assert lookup_lemma(word) is None
    for word, root in [
        ("öğrenciyi", "öğrenci"),
        ("okullar", "okul"),
        ("şehre", "şehir"),
        ("gidiyoruz", "git"),
        ("yürüyeceğiz", "yürü"),
        ("başlıyor", "başla"),
    ]:
        assert lookup_lemma(word) == root


def test_unseen_fixture_is_outside_lookup():
    from durak._durak_core import lookup_lemma

    path = _resources.RESOURCES_DIR / "tr/lemmas/eval/unseen.tsv"
    words = [
        line.split("\t")[0]
        for line in path.read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    ]
    assert len(set(words)) == len(words) > 0
    assert all(lookup_lemma(word) is None for word in words)
