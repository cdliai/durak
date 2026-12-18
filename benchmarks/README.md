# Benchmarks

Performance benchmarks for the Durak NLP toolkit.

## Running Benchmarks

### Rust vs Python Performance

Compare Rust-accelerated functions against pure Python implementations:

```bash
python benchmarks/benchmark_rust_vs_python.py
```

### Dataset Quality + Throughput Benchmark

Run a real corpus benchmark on Hugging Face datasets:

```bash
python benchmarks/benchmark_dataset_quality.py \
  --dataset fatihburakkaragoz/old-nogay-turkish-ocr-corpus \
  --splits train validation test
```

Optional flags:

```bash
python benchmarks/benchmark_dataset_quality.py \
  --dataset <hf_dataset_id> \
  --text-column <column_name> \
  --max-rows-per-split <n>
```

This script checks:
- Character-offset mapping correctness for normalized token offsets
- Token shape parity (Python regex baseline vs Rust implementation)
- Throughput and error ratio per split

## Interpreting results

The Python baseline uses regex matches with character spans. The Rust path
uses the compiled extension. Both must produce identical outputs on the timed
input. Stopword timings compare reading and parsing the file on each iteration
with retrieving the embedded list. OS file caches may be warm.

The lemma benchmark clears the cache between passes through repeated and unique
synthetic inputs. The pipeline timing measures one complete pipeline. Record
the Python and Durak versions, hardware, build mode and corpus with your
results. Ratios vary by workload.

- Run `python benchmarks/benchmark_offsets.py` to check offset scaling.
- Run `python benchmarks/benchmark_suffixes.py` to compare rule output hashes.
- See [brand mentions](brand_mentions/README.md) for an annotated synthetic case study.
