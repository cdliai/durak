"""Text cleaning utilities for Durak."""

from __future__ import annotations

import html
import json
import re
import unicodedata
from collections.abc import Iterable
from functools import lru_cache, partial
from typing import Callable, TypedDict

from durak import _resources
from durak.exceptions import ConfigurationError

# Common stylistic variants mapped to ASCII or Turkish canonical characters.
UNICODE_REPLACEMENTS = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2014": "-",
    "\u2013": "-",
    "\u00a0": " ",
}

# Replace script/style blocks before stripping tags to avoid leaking JS/CSS.
SCRIPT_STYLE_PATTERN = re.compile(
    r"<(script|style).*?>.*?</\1>", flags=re.IGNORECASE | re.DOTALL
)
TAG_PATTERN = re.compile(r"<[^>]+>")
URL_PATTERN = re.compile(r"(?P<url>(https?://|www\.)[^\s]+)", flags=re.IGNORECASE)
MENTION_PATTERN = re.compile(r"(?<!\w)@[^\s#@]+", flags=re.UNICODE)
HASHTAG_PATTERN = re.compile(r"(?<!\w)#[^\s#@]+", flags=re.UNICODE)
WHITESPACE_PATTERN = re.compile(r"\s+")

TRAILING_PUNCTUATION = {".", ",", "!", "?", ";", ":"}

# Keep flags, skin tones and zero-width-joiner sequences together. The old
# U+24C2..U+1F251 range also matched ordinary CJK text and punctuation.
_EMOJI_UNIT = (
    r"[\u24c2\u25aa\u25ab\u25b6\u25c0\u25fb-\u25fe\u2600-\u27bf"
    r"\u2934\u2935\u2b05-\u2b07\u2b1b\u2b1c\u2b50\u2b55\u3030\u303d\u3297\u3299"
    r"\U0001f004\U0001f0cf\U0001f170\U0001f171\U0001f17e\U0001f17f"
    r"\U0001f18e\U0001f191-\U0001f19a\U0001f201\U0001f202\U0001f21a\U0001f22f"
    r"\U0001f232-\U0001f23a\U0001f250\U0001f251\U0001f300-\U0001f64f"
    r"\U0001f680-\U0001f6ff\U0001f900-\U0001faff]"
    r"\ufe0f?[\U0001f3fb-\U0001f3ff]?"
)
EMOJI_PATTERN = re.compile(
    r"[\U0001f1e6-\U0001f1ff]{2}|[0-9#*]\ufe0f?\u20e3|"
    rf"{_EMOJI_UNIT}(?:\u200d{_EMOJI_UNIT})*"
)


def normalize_unicode(text: str) -> str:
    """Apply NFC normalization and map variants to standard characters."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFC", text)
    translation_table = str.maketrans(UNICODE_REPLACEMENTS)
    return normalized.translate(translation_table)


def strip_html(text: str) -> str:
    """Remove HTML tags, script/style content, and unescape HTML entities."""
    if not text:
        return ""
    without_blocks = SCRIPT_STYLE_PATTERN.sub(" ", text)
    without_tags = TAG_PATTERN.sub(" ", without_blocks)
    unescaped = html.unescape(without_tags)
    return collapse_whitespace(unescaped)


def collapse_whitespace(text: str) -> str:
    """Collapse consecutive whitespace characters into a single space."""
    if not text:
        return ""
    collapsed = WHITESPACE_PATTERN.sub(" ", text).strip()
    return re.sub(r"\s+([.,!?;:])", r"\1", collapsed)


def normalize_case(text: str, mode: str = "lower") -> str:
    """Normalize text casing with Turkish dotted/undotted I awareness."""
    if not text or mode == "none":
        return text

    if mode == "lower":
        adjusted = (
            text.replace("I", "ı")
            .replace("İ", "i")
            .replace("Â", "â")
            .replace("Î", "î")
            .replace("Û", "û")
        )
        return adjusted.lower()
    if mode == "upper":
        adjusted = (
            text.replace("i", "İ")
            .replace("ı", "I")
            .replace("â", "Â")
            .replace("î", "Î")
            .replace("û", "Û")
        )
        return adjusted.upper()

    raise ConfigurationError(
        f"Unsupported mode '{mode}'. Expected 'lower', 'upper', or 'none'."
    )


def _strip_trailing_punctuation(match: re.Match[str]) -> str:
    """Helper that preserves punctuation immediately following a URL."""
    url = match.group("url")
    trailing = ""
    while url and url[-1] in TRAILING_PUNCTUATION:
        trailing = url[-1] + trailing
        url = url[:-1]
    return trailing


def remove_urls(text: str) -> str:
    """Remove HTTP(S) and www-prefixed URLs while keeping trailing punctuation."""
    if not text:
        return ""
    cleaned = URL_PATTERN.sub(_strip_trailing_punctuation, text)
    return collapse_whitespace(cleaned)


def remove_mentions_hashtags(text: str, *, keep_hash: bool = False) -> str:
    """Remove @mentions and hashtags"""
    if not text:
        return ""
    without_mentions = MENTION_PATTERN.sub(" ", text)

    def hashtag_replacer(match: re.Match[str]) -> str:
        keyword = match.group(0)[1:]
        return keyword if keep_hash else " "

    without_hashtags = HASHTAG_PATTERN.sub(hashtag_replacer, without_mentions)
    return collapse_whitespace(without_hashtags)


def remove_repeated_chars(text: str, *, max_repeats: int = 2) -> str:
    """Limit elongated characters and emojis to a maximum repeat threshold."""
    if not text:
        return ""
    if max_repeats < 1:
        raise ConfigurationError("max_repeats must be >= 1")

    pattern = re.compile(rf"(.)\1{{{max_repeats},}}")

    def replacer(match: re.Match[str]) -> str:
        char = match.group(1)
        return char * max_repeats

    return pattern.sub(replacer, text)


def remove_emojis(text: str) -> str:
    """Remove all emoji characters from text.

    Useful for formal corpus processing where emojis are noise.

    Args:
        text: Input text potentially containing emojis

    Returns:
        Text with all emojis removed

    Examples:
        >>> remove_emojis("Harika! 🎉🎊 Çok güzel olmuş 😍")
        'Harika!  Çok güzel olmuş '
        >>> remove_emojis("Sade metin")
        'Sade metin'
    """
    if not text:
        return ""
    cleaned = EMOJI_PATTERN.sub(" ", text)
    return collapse_whitespace(cleaned)


def extract_emojis(text: str) -> list[str]:
    """Extract all emoji characters from text as a list.

    Useful for sentiment/emotion analysis as features before text cleaning.

    Args:
        text: Input text potentially containing emojis

    Returns:
        List of emoji characters found in the text (preserves order and duplicates)

    Examples:
        >>> extract_emojis("Müthiş gün! 🌞☀️🔥")
        ['🌞', '☀️', '🔥']
        >>> extract_emojis("Emoji yok")
        []
        >>> extract_emojis("Çok mutluyum! 😊😊😊")
        ['😊', '😊', '😊']
    """
    if not text:
        return []
    # Find all emoji matches and return as list
    return EMOJI_PATTERN.findall(text)


class EmojiSentiment(TypedDict):
    """A context-independent label and a heuristic intensity from 0 to 1."""

    polarity: str
    intensity: float
    label: str


@lru_cache(maxsize=1)
def _load_emoji_sentiment_dict() -> dict[str, EmojiSentiment]:
    path = _resources.RESOURCES_DIR / "tr" / "emoji_sentiment.json"
    return json.loads(_resources.read_text(path))


_SKIN_TONES = str.maketrans("", "", "🏻🏼🏽🏾🏿")


def _sentiment_for(emoji: str) -> EmojiSentiment | None:
    table = _load_emoji_sentiment_dict()
    # Prefer an explicit entry for the sequence, then try its base emoji.
    if emoji in table:
        return table[emoji]
    base = emoji.translate(_SKIN_TONES)
    return table.get(base) or table.get(base.removesuffix("\ufe0f"))


def map_emoji_sentiment(
    text: str, *, fmt: str = "label", unknown: str = "preserve"
) -> str:
    """Replace emojis with label or polarity tokens.

    Unknown symbols can be preserved, removed or replaced with [NEUTRAL].
    """
    if fmt not in {"label", "polarity"}:
        raise ValueError("fmt must be 'label' or 'polarity'")
    if unknown not in {"preserve", "remove", "neutral"}:
        raise ValueError("unknown must be 'preserve', 'remove', or 'neutral'")

    def replacer(match: re.Match[str]) -> str:
        emoji = match.group()
        data = _sentiment_for(emoji)
        if data is not None:
            token = data["label"] if fmt == "label" else data["polarity"].upper()
            return f" [{token}] "
        if unknown == "preserve":
            return emoji
        return " [NEUTRAL] " if unknown == "neutral" else " "

    return collapse_whitespace(EMOJI_PATTERN.sub(replacer, text))


def extract_emoji_sentiment(text: str) -> tuple[list[str], list[EmojiSentiment]]:
    """Return original emojis and independent records in occurrence order."""
    emojis = extract_emojis(text)
    sentiments: list[EmojiSentiment] = []
    for emoji in emojis:
        entry = _sentiment_for(emoji)
        if entry is None:
            entry = {"polarity": "neutral", "intensity": 0.5, "label": "UNKNOWN"}
        sentiments.append(entry.copy())
    return emojis, sentiments


_LOWERCASE_STEP = partial(normalize_case, mode="lower")
DEFAULT_CLEANING_STEPS: tuple[Callable[[str], str], ...] = (
    normalize_unicode,
    strip_html,
    remove_urls,
    _LOWERCASE_STEP,
    remove_mentions_hashtags,
    partial(remove_repeated_chars, max_repeats=2),
    collapse_whitespace,
)


_PRESERVE_CASE_STEPS = tuple(
    step for step in DEFAULT_CLEANING_STEPS if step is not _LOWERCASE_STEP
)


def clean_text(
    text: str | None,
    *,
    steps: Iterable[Callable[[str], str]] | None = None,
    emoji_mode: str = "keep",
    sentiment_fmt: str = "label",
    sentiment_unknown: str = "preserve",
) -> str | tuple[str, list[str]] | tuple[str, list[EmojiSentiment]]:
    """Apply the configured cleaning steps sequentially with emoji handling.

    Args:
        text: Input text to clean
        steps: Custom cleaning pipeline (if None, uses DEFAULT_CLEANING_STEPS)
        emoji_mode: How to handle emojis:
            - "keep": Preserve emojis in the output (default)
            - "remove": Strip all emojis from the text
            - "extract": Return tuple of (cleaned_text, emoji_list)
            - "sentiment": Replace emojis after cleaning with sentiment tokens
            - "sentiment_extract": Return cleaned text and original emoji records
        sentiment_fmt: Use labels or polarity in sentiment mode.
        sentiment_unknown: Preserve, remove or neutralize unknown emojis.

    Examples:
        >>> clean_text("Harika! 🎉", emoji_mode="extract")
        ('harika!', ['🎉'])
        >>> clean_text("Harika! 😊🔥", emoji_mode="sentiment")
        'harika! [HAPPY] [HOT]'
    """
    if emoji_mode not in {
        "keep",
        "remove",
        "extract",
        "sentiment",
        "sentiment_extract",
    }:
        raise ValueError(
            "emoji_mode must be 'keep', 'remove', 'extract', "
            "'sentiment' or 'sentiment_extract'"
        )
    if not text:
        if emoji_mode in {"extract", "sentiment_extract"}:
            return ("", [])
        return ""

    # Apply cleaning pipeline
    pipeline = tuple(steps) if steps is not None else DEFAULT_CLEANING_STEPS
    cleaned = text
    for step in pipeline:
        cleaned = step(cleaned)

    # Always collapse whitespace at the end for consistent output
    if steps is not None:
        cleaned = collapse_whitespace(cleaned)

    # Handle emoji mode
    if emoji_mode == "remove":
        cleaned = remove_emojis(cleaned)
    elif emoji_mode == "extract":
        cleaned = remove_emojis(cleaned)
        return cleaned, extract_emojis(text)
    elif emoji_mode == "sentiment_extract":
        return remove_emojis(cleaned), extract_emoji_sentiment(text)[1]
    elif emoji_mode == "sentiment":
        return map_emoji_sentiment(
            cleaned, fmt=sentiment_fmt, unknown=sentiment_unknown
        )

    return cleaned


__all__ = [
    "normalize_unicode",
    "strip_html",
    "collapse_whitespace",
    "normalize_case",
    "remove_urls",
    "remove_mentions_hashtags",
    "remove_repeated_chars",
    "remove_emojis",
    "extract_emojis",
    "extract_emoji_sentiment",
    "map_emoji_sentiment",
    "EmojiSentiment",
    "clean_text",
    "DEFAULT_CLEANING_STEPS",
]
