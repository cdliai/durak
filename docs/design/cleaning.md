# Cleaning and emoji labels

`clean_text` applies Unicode normalization, HTML stripping, URL removal, Turkish lowercasing, mention and hashtag removal, repetition reduction and whitespace cleanup. The optional `steps` parameter replaces the default sequence. Cleaning can change string length. Compute [source offsets](../TOKENIZATION.md) on the original first.

In 0.5.0, `emoji_mode` supports `keep`, `remove`, `extract`, `sentiment` and `sentiment_extract`. The last two use a [bundled mapping](../../resources/tr/emoji_sentiment.json). `sentiment_fmt` selects `label` or `polarity`. The direct mapping function calls the option `fmt`. Unknown emoji are preserved by default.

```python
from durak import clean_text, map_emoji_sentiment

assert map_emoji_sentiment("😊🔥") == "[HAPPY] [HOT]"
assert clean_text("Güzel 😊", emoji_mode="sentiment") == "güzel [HAPPY]"
text, records = clean_text("Güzel 😊", emoji_mode="sentiment_extract")
assert len(records) == 1
```

These labels describe dictionary entries. A sarcastic, negative or mixed message can contain a happy emoji. Evaluate message sentiment separately. See the [example](../../examples/emoji_sentiment_analysis.py) and [implementation](../../python/durak/cleaning.py).
