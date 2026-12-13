"""Benchmark Rust suffix stripping over the bundled Turkish dictionary."""

from functools import partial
from hashlib import sha256
from pathlib import Path
from statistics import median
from timeit import repeat

from durak._durak_core import strip_suffixes, strip_suffixes_validated


def main():
    root = Path(__file__).resolve().parents[1]
    data = root / "resources/tr/lemmas/turkish_lemma_dict.txt"
    words = [line.split("\t")[0] for line in data.read_text("utf-8").splitlines()]
    print(f"{len(words)} forms")
    for name, fn in [
        ("heuristic", strip_suffixes),
        ("validated", strip_suffixes_validated),
        ("strict", partial(strip_suffixes_validated, strict=True)),
    ]:

        def run(fn=fn):
            return [fn(word) for word in words]

        outputs = run()
        digest = sha256("\n".join(outputs).encode()).hexdigest()
        samples = repeat(run, number=5, repeat=7)
        print(name, f"{median(samples) / 5 * 1000:.3f}", "ms", digest)


if __name__ == "__main__":
    main()
