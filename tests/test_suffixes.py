from durak.suffixes import attach_detached_suffixes


def test_attach_detached_suffixes_with_apostrophe() -> None:
    tokens = ["ankara", "'", "da"]
    assert attach_detached_suffixes(tokens) == ["ankara'da"]


def test_attach_detached_suffixes_without_apostrophe() -> None:
    tokens = ["ankara", "da", "kaldım"]
    assert attach_detached_suffixes(tokens) == ["ankarada", "kaldım"]


def test_attach_detached_suffixes_requires_alpha_base() -> None:
    tokens = ["123", "'", "da", "ankara"]
    assert attach_detached_suffixes(tokens) == ["123", "'", "da", "ankara"]


def test_attach_detached_suffixes_disable_without_apostrophe() -> None:
    tokens = ["ankara", "da"]
    assert attach_detached_suffixes(tokens, allow_without_apostrophe=False) == tokens


def test_curly_apostrophe_and_uppercase_suffix():
    assert attach_detached_suffixes(["İzmir", "’", "İN"]) == ["İzmir’İN"]


def test_empty_suffixes_disable_attachment():
    tokens = ["Ankara", "'", "da"]
    assert attach_detached_suffixes(tokens, suffixes=[]) == tokens
