"""Measure both offset APIs on progressively longer Turkish inputs."""

from statistics import median
from timeit import repeat

from durak.tokenizer import tokenize_with_normalized_offsets, tokenize_with_offsets


def main() -> None:
    sentence = "İstanbul'da hâlâ yağmur var. IĞDIR çok güzel! 🙂\n"
    for tokenize in (tokenize_with_offsets, tokenize_with_normalized_offsets):
        print(tokenize.__name__)
        for copies in (100, 500, 1000, 2000):
            text = sentence * copies
            count = len(tokenize(text))
            samples = repeat(
                lambda text=text, fn=tokenize: fn(text), number=1, repeat=5
            )
            print(f"{count:6d} tokens  {median(samples) * 1000:9.3f} ms")


if __name__ == "__main__":
    main()
