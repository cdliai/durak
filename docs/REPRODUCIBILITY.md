# Reproducing a Durak result

Record the installed package version, wheel hash or source revision, Python version, platform, inputs and preprocessing options. Pin the exact dataset and keep its license and annotations with the experiment.

```python
import json
import platform
from durak import get_build_info, get_resource_info

record = {
    "python": platform.python_version(),
    "platform": platform.platform(),
    "package": get_build_info(),
    "resources": get_resource_info(),
}
print(json.dumps(record, ensure_ascii=False, sort_keys=True))
```

The legacy `build_date` field is the resource manifest timestamp. `rust_version` is the minimum declared in Cargo.toml. Record `rustc --version` separately for a source build. A development checkout may have the same package version as a published wheel, so include `git rev-parse HEAD`.

The resource manifest contains SHA256 digests and integer counts. In 0.5.0, `lemma_dictionary` identifies the lookup table. The `lemma_suffixes` key identifies an older example file. Runtime suffix tables are code. If you supply custom stopwords, hash those files separately.

See [resource changes](../resources/CHANGELOG.md), [evaluation notes](../resources/tr/lemmas/eval/README.md) and [citation metadata](../CITATION.cff).
