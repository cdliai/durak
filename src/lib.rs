mod morphotactics;
mod root_validator;
mod syllabification;
mod vowel_harmony;

use pyo3::prelude::*;
use regex::Regex;
use serde::{Deserialize, Serialize};
use root_validator::RootValidator;
use std::collections::HashMap;
use std::sync::OnceLock;


// Embedded resources using include_str! for zero-overhead loading
// Resources are compiled directly into the binary at build time
static DETACHED_SUFFIXES_DATA: &str = include_str!("../resources/tr/labels/DETACHED_SUFFIXES.txt");
static STOPWORDS_TR_DATA: &str = include_str!("../resources/tr/stopwords/base/turkish.txt");
static STOPWORDS_METADATA_DATA: &str = include_str!("../resources/tr/stopwords/metadata.json");
static STOPWORDS_SOCIAL_MEDIA_DATA: &str = include_str!("../resources/tr/stopwords/domains/social_media.txt");
static RESOURCE_METADATA: &str = include_str!("../resources/metadata.json");
static LEMMA_DICT_DATA: &str = include_str!("../resources/tr/lemmas/turkish_lemma_dict.txt");

static LEMMA_DICT: OnceLock<HashMap<&'static str, &'static str>> = OnceLock::new();
static TOKEN_REGEX: OnceLock<Regex> = OnceLock::new();
static DETACHED_SUFFIXES: OnceLock<Vec<&'static str>> = OnceLock::new();
static STOPWORDS_BASE: OnceLock<Vec<&'static str>> = OnceLock::new();

fn get_lemma_dict() -> &'static HashMap<&'static str, &'static str> {
    LEMMA_DICT.get_or_init(|| {
        // Load Turkish lemma dictionary from embedded TSV resource
        // Format: inflected_form<TAB>lemma
        let mut m = HashMap::new();

        for line in LEMMA_DICT_DATA.lines() {
            let line = line.trim();
            if line.is_empty() || line.starts_with('#') {
                continue;
            }

            if let Some((inflected, lemma)) = line.split_once('\t') {
                m.insert(inflected.trim(), lemma.trim());
            }
        }

        m
    })
}

/// Check if a word is a known lemma (root form) in the dictionary
fn is_known_lemma(word: &str) -> bool {
    root_validator::get_valid_roots().contains(word)
}

fn get_token_regex() -> &'static Regex {
    TOKEN_REGEX.get_or_init(|| {
        // Regex patterns tuned for Turkish tokenization (ported from Python)
        // URL, Emoticon, Apostrophe, Number, Word, Punctuation
        let pattern = r"(?x)
            (https?://[^\s]+|www\.[^\s]+) |          # URL
            ([:;=8][-^']?[)DPOo(\[/\\]) |            # Emoticon
            (\d+(?:[.,]\d+)*(?:[-–]\d+)?) |          # Number
            ([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+(?:-[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)*(?:['’][A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)?) | # Word
            ([^\w\s])                                # Punctuation
        ";
        Regex::new(pattern).expect("Invalid regex pattern")
    })
}

/// Fast normalization for Turkish text.
/// Handles I/ı and İ/i conversion correctly and optionally lowercases the rest.
/// 
/// # Arguments
/// * `text` - Input text to normalize
/// * `lowercase` - If true, convert text to lowercase
/// * `handle_turkish_i` - If true, handle Turkish İ/I conversion (İ→i, I→ı)
#[pyfunction]
#[pyo3(signature = (text, lowercase = true, handle_turkish_i = true))]
fn fast_normalize(text: &str, lowercase: bool, handle_turkish_i: bool) -> String {
    if !lowercase {
        return text.to_owned();
    }
    text.chars()
        .map(|c| match c {
            'İ' if handle_turkish_i => 'i',
            'I' if handle_turkish_i => 'ı',
            _ => c.to_lowercase().next().unwrap_or(c),
        })
        .collect()
}

/// Regex matches use byte offsets. Count each gap and token once to produce
/// Python character offsets in the original text, even when normalizing.
fn token_spans(text: &str, transform: fn(&str) -> String) -> Vec<(String, usize, usize)> {
    let mut byte_end = 0;
    let mut char_end = 0;
    get_token_regex()
        .find_iter(text)
        .map(|m| {
            let start = char_end + text[byte_end..m.start()].chars().count();
            char_end = start + m.as_str().chars().count();
            byte_end = m.end();
            (transform(m.as_str()), start, char_end)
        })
        .collect()
}

/// Tokenize text and return tokens with their start and end character offsets.
#[pyfunction]
fn tokenize_with_offsets(text: &str) -> Vec<(String, usize, usize)> {
    token_spans(text, str::to_owned)
}

/// Tokenize text and return normalized tokens with offsets pointing to original text.
/// This is the NER-friendly version: tokens are normalized but offsets reference the raw input.
/// 
/// # Example
/// ```rust
/// let text = "İstanbul'a gittim";
/// let tokens = tokenize_with_normalized_offsets(text);
/// // Returns: [("istanbul'a", 0, 10), ("gittim", 11, 17)]
/// // Note: tokens are lowercased but offsets still point to "İstanbul'a" in original
/// ```
#[pyfunction]
fn tokenize_with_normalized_offsets(text: &str) -> Vec<(String, usize, usize)> {
    token_spans(text, |token| fast_normalize(token, true, true))
}

/// Tier 1: Exact Lookup
#[pyfunction]
fn lookup_lemma(word: &str) -> Option<String> {
    let dict = get_lemma_dict();
    dict.get(word).map(|s| s.to_string())
}

/// Turkish suffix categories for morphological analysis
///
/// Turkish is an agglutinative language with complex suffix chains.
/// Suffixes must be applied in a specific order (slot system).
mod suffixes {
    /// Compound suffixes that should be stripped as a unit before individual suffixes
    /// These are morphological combinations that occur frequently
    pub const COMPOUND_SUFFIXES: &[&str] = &[
        // Without doing (negation + ablative): gel-meden = without coming
        "meden",
        "madan",
        // Plural + Possessive combinations
        "larımız",
        "lerimiz",
        "ların",
        "lerin",
        "larımızdan",
        "lerimizden",
        // Plural + Case combinations
        "lardan",
        "lerden",
        "lara",
        "lere",
        // Possessive + Case combinations
        "ımızdan",
        "imizden",
        // Verbal compound: gel-me-di-m = didn't come
        "medim",
        "madım",
        "medin",
        "madın",
        "medi",
        "madı",
        "medik",
        "madık",
        "mişim",
        "mışım",
        "mişiz",
        "mışız",
        // Continuous + person: geliyorum
        "yorum",
        "yorsun",
        "yor",
        "yoruz",
        "yorsunuz",
        "yorlar",
        // Future + person
        "eceğim",
        "acağım",
        "eceğiz",
        "acağız",
        "eceksin",
        "acaksın",
        // Ability
        "yebilmek",
        "yabilmek",
        "ebilirim",
        "abilirim",
    ];

    /// Nominal suffixes (attached to nouns, adjectives)
    /// Order: Plural → Possessive → Case
    pub const NOMINAL_SUFFIXES: &[&str] = &[
        // Plural (Slot 1)
        "lar", "ler", // Possessive (Slot 2) - 1st person
        "ım", "im", "um", "üm", "ımız", "imiz", "umuz", "ümüz",
        // Possessive (Slot 2) - 2nd person
        "ın", "in", "un", "ün", "ınız", "iniz", "unuz", "ünüz",
        // Possessive (Slot 2) - 3rd person
        "ı", "i", "u", "ü", "sı", "si", "su", "sü", // Case (Slot 3) - Accusative
        "ı", "i", "u", "ü", // Case (Slot 3) - Dative
        "a", "e", "ya", "ye", // Case (Slot 3) - Locative
        "da", "de", "ta", "te", // Case (Slot 3) - Ablative
        "dan", "den", "tan", "ten", // Case (Slot 3) - Genitive
        "ın", "in", "un", "ün", "nın", "nin", "nun", "nün",
    ];

    /// Verbal suffixes (attached to verbs)
    /// Order: Voice → Negation → Tense/Aspect → Person
    pub const VERBAL_SUFFIXES: &[&str] = &[
        // Voice (Slot 1) - Passive, Causative, Reflexive, Reciprocal
        "ıl", "il", "ul", "ül", "n", "ın", "in", "un", "ün", "dir", "dır", "dur", "dür", "tir",
        "tır", "tur", "tür", "ş", "ış", "iş", "uş", "üş", // Negation (Slot 2)
        "me", "ma", // Tense/Aspect (Slot 3)
        "di", "dı", "du", "dü", "ti", "tı", "tu", "tü", // Definite past
        "miş", "mış", "muş", "müş", // Evidential/Indefinite past
        "ecek", "acak", // Future
        "iyor", // Present continuous (fixed form - always "iyor")
        "er", "ar", // Aorist
        "mekte", "makta", // Progressive
        // Person (Slot 4)
        "m", "n", "k", "z", "ım", "im", "um", "üm", "ın", "in", "un", "ün", "ız", "iz", "uz", "üz",
        "sın", "sin", "sun", "sün", "sınız", "siniz", "sunuz", "sünüz", "lar",
        "ler", // 3rd person plural
        // Infinitive
        "mek", "mak",
    ];

    /// Fixed morphemes that don't follow standard vowel harmony
    /// These should be handled specially in harmony checking
    pub const FIXED_MORPHEMES: &[&str] = &[
        "iyor",  // Present continuous - always "iyor" regardless of root
        "ken",   // While - always "ken"
        "ki",    // Relative - always "ki"
        "leyin", // Time - always "leyin"
    ];
}

// Keep the original stable byte-length order. Root limits use character counts.
fn sorted_suffixes(compounds: &[&'static str]) -> Vec<(&'static str, usize)> {
    let mut entries: Vec<_> = compounds
        .iter()
        .chain(suffixes::NOMINAL_SUFFIXES)
        .chain(suffixes::VERBAL_SUFFIXES)
        .map(|&s| (s, s.chars().count()))
        .filter(|&(_, len)| len > 1)
        .collect();
    entries.sort_by_key(|(s, _)| std::cmp::Reverse(s.len()));
    entries.dedup();
    entries
}

/// A plural is the innermost nominal slot. A bare -lar/-ler can also
/// mark verbal agreement. Continue only for a plausible tense marker,
/// requiring lexical support for the ambiguous aorist (defter vs. sever).
fn stop_after_plural(stem: &str, suffix: &str) -> bool {
    if !suffix.starts_with("lar") && !suffix.starts_with("ler") {
        return false;
    }
    if suffix != "lar" && suffix != "ler" {
        return true;
    }
    if let Some(root) = stem.strip_suffix("ar").or_else(|| stem.strip_suffix("er")) {
        return !is_known_lemma(root);
    }
    !morphotactic_classifier().has_tense_ending(stem)
}

fn morphotactic_classifier() -> &'static morphotactics::MorphotacticClassifier {
    static INSTANCE: OnceLock<morphotactics::MorphotacticClassifier> = OnceLock::new();
    INSTANCE.get_or_init(morphotactics::MorphotacticClassifier::new)
}

fn harmonic_ending(candidate: &str, suffix: &str) -> bool {
    suffixes::FIXED_MORPHEMES.contains(&suffix)
        || vowel_harmony::check_vowel_harmony(candidate, suffix)
}

/// Tier 2: Heuristic suffix stripping
#[pyfunction]
fn strip_suffixes(word: &str) -> String {
    static ALL: OnceLock<Vec<(&str, usize)>> = OnceLock::new();
    let sorted = ALL.get_or_init(|| sorted_suffixes(suffixes::COMPOUND_SUFFIXES));
    let mut current = word;
    let mut changed = true;
    while changed && !is_known_lemma(current) {
        changed = false;
        let current_len = current.chars().count();
        for &(suffix, suffix_len) in sorted {
            if let Some(candidate) = current.strip_suffix(suffix) {
                // Avoid stripping very short two-letter suffixes from short tokens:
                // this prevents common over-stripping such as `kiler` -> `kil`.
                if suffix_len <= 2 && current_len <= 5
                    && (current == word || !is_known_lemma(candidate))
                {
                    continue;
                }

                // Keep at least two-character root margin, and allow equal length when
                // we need to preserve known short roots (e.g. "evler" -> "ev").
                if current_len < suffix_len + 2 {
                    continue;
                }

                if candidate.chars().count() <= 2 && !is_known_lemma(candidate) {
                    continue;
                }

                // Do not reinterpret a rejected plural as a shorter verbal
                // ending (e.g. kitap-ler as kitapl-er).
                if !harmonic_ending(candidate, suffix) {
                    return current.to_owned();
                }
                if stop_after_plural(candidate, suffix) {
                    return candidate.to_owned();
                }
                current = candidate;
                changed = true;
                break;
            }
        }
    }
    current.to_owned()
}

/// Strip suffixes with root validity checking, vowel harmony, and morphotactic validation
/// Prevents over-stripping by validating candidate roots, checking vowel harmony,
/// and ensuring morphologically valid suffix ordering
///
/// # Arguments
/// * `word` - The word to process
/// * `strict` - If true, check dictionary first, then validate; if false, use phonotactic rules only
/// * `min_root_length` - Minimum acceptable root length (default: 2)
/// * `check_harmony` - If true, validate vowel harmony before stripping (default: true)
///
/// # Returns
/// The word with suffixes stripped, validated to prevent over-stripping
#[pyfunction]
#[pyo3(signature = (word, strict=false, min_root_length=2, check_harmony=true))]
fn strip_suffixes_validated(
    word: &str,
    strict: bool,
    min_root_length: usize,
    check_harmony: bool,
) -> String {
    // In strict mode, first check if the word is in the lemma dictionary
    if strict {
        if let Some(lemma) = lookup_lemma(word) {
            return lemma;
        }
    }

    if is_known_lemma(word) {
        return word.to_owned();
    }

    let validator = RootValidator::new(min_root_length, strict);
    let morphotactics = morphotactic_classifier();
    let mut current = word.to_string();
    let mut stripped_suffixes: Vec<&str> = Vec::new();

    // Phase 1: Try compound suffixes first (longest match)
    for suffix in suffixes::COMPOUND_SUFFIXES {
        if current.ends_with(suffix) {
            let candidate = &current[..current.len() - suffix.len()];
            let is_valid_root = validator.is_valid_root(candidate);
            let has_harmony =
                !check_harmony || harmonic_ending(candidate, suffix);
            let valid_morphotactics = morphotactics.validate_sequence(&[suffix]);

            if is_valid_root && !has_harmony {
                return current;
            }
            if is_valid_root && has_harmony && valid_morphotactics && !candidate.is_empty() {
                if stop_after_plural(candidate, suffix) {
                    return candidate.to_owned();
                }
                current = candidate.to_string();
                stripped_suffixes.push(suffix);
                break;
            }
        }
    }

    // Phase 2: Strip individual suffixes with validation
    static SINGLE: OnceLock<Vec<(&str, usize)>> = OnceLock::new();
    let singles = SINGLE.get_or_init(|| sorted_suffixes(&[]));

    let mut changed = true;
    let mut iterations = 0;
    const MAX_ITERATIONS: usize = 10;

    while changed && iterations < MAX_ITERATIONS && !is_known_lemma(&current) {
        changed = false;
        iterations += 1;

        let current_len = current.chars().count();
        for &(suffix, suffix_len) in singles {
            if current.ends_with(suffix) {
                // Match the behavior of the non-validated stripper for short suffixes:
                // keep conservative stripping for very short words.
                if suffix_len <= 2 && current_len <= 5
                    && (stripped_suffixes.is_empty()
                        || !is_known_lemma(&current[..current.len() - suffix.len()]))
                {
                    continue;
                }

                // Keep at least a two-character root margin.
                if current_len < suffix_len + 2 {
                    continue;
                }

                let candidate = &current[..current.len() - suffix.len()];

                // Skip if candidate would be too short
                if candidate.chars().count() < min_root_length {
                    continue;
                }

                if candidate.chars().count() <= 2 && !is_known_lemma(candidate) {
                    continue;
                }

                // Build hypothetical suffix sequence for morphotactic validation
                let mut test_sequence = vec![suffix];
                test_sequence.extend(stripped_suffixes.iter().rev());
                // Removals run outside-in. Validation runs from the root out.

                // Validate all conditions
                let is_valid_root = validator.is_valid_root(candidate);
                let has_harmony = !check_harmony || harmonic_ending(candidate, suffix);
                if !has_harmony && matches!(suffix, "lar" | "ler") {
                    return current;
                }
                let valid_morphotactics = morphotactics.validate_sequence(&test_sequence);

                // Only strip if ALL conditions are met
                if is_valid_root && has_harmony && valid_morphotactics {
                    if stop_after_plural(candidate, suffix) {
                        return candidate.to_owned();
                    }
                    current = candidate.to_string();
                    stripped_suffixes.push(suffix);
                    changed = true;
                    break;
                }
            }
        }
    }

    current
}

#[pyfunction]
fn get_apostrophes() -> &'static str {
    include_str!("../resources/tr/config/apostrophes.txt")
}

/// Load the same sentiment data in wheels and source installs.
#[pyfunction]
fn get_emoji_sentiment() -> &'static str {
    include_str!("../resources/tr/emoji_sentiment.json")
}

/// Get embedded detached suffixes list
/// Returns suffixes compiled into the binary from resources/tr/labels/DETACHED_SUFFIXES.txt
#[pyfunction]
fn get_detached_suffixes() -> Vec<String> {
    let suffixes = DETACHED_SUFFIXES.get_or_init(|| {
        DETACHED_SUFFIXES_DATA
            .lines()
            .map(|line| line.trim())
            .filter(|line| !line.is_empty())
            .collect()
    });
    suffixes.iter().map(|s| s.to_string()).collect()
}

/// Get embedded Turkish stopwords list
/// Returns base Turkish stopwords compiled into the binary from resources/tr/stopwords/base/turkish.txt
#[pyfunction]
fn get_stopwords_base() -> Vec<String> {
    let stopwords = STOPWORDS_BASE.get_or_init(|| {
        STOPWORDS_TR_DATA
            .lines()
            .map(|line| line.trim())
            .filter(|line| !line.is_empty() && !line.starts_with('#'))
            .collect()
    });
    stopwords.iter().map(|s| s.to_string()).collect()
}

/// Get embedded stopwords metadata JSON
/// Returns metadata compiled into the binary from resources/tr/stopwords/metadata.json
#[pyfunction]
fn get_stopwords_metadata() -> String {
    STOPWORDS_METADATA_DATA.to_string()
}

/// Get embedded social media stopwords
/// Returns social media stopwords compiled into the binary from resources/tr/stopwords/domains/social_media.txt
#[pyfunction]
fn get_stopwords_social_media() -> Vec<String> {
    STOPWORDS_SOCIAL_MEDIA_DATA
        .lines()
        .map(|line| line.trim())
        .filter(|line| !line.is_empty() && !line.starts_with('#'))
        .map(|s| s.to_string())
        .collect()
}

/// Check if a suffix harmonizes with a root (Python binding)
///
/// # Arguments
/// * `root` - The root word
/// * `suffix` - The suffix to check
///
/// # Returns
/// True if the suffix harmonizes with the root, False otherwise
#[pyfunction]
fn check_vowel_harmony_py(root: &str, suffix: &str) -> bool {
    vowel_harmony::check_vowel_harmony(root, suffix)
}

// ============================================================================
// REPRODUCIBILITY & RESOURCE METADATA
// ============================================================================

#[derive(Debug, Serialize, Deserialize, Clone)]
struct ResourceInfo {
    name: String,
    version: String,
    source: String,
    checksum: String,
    item_count: usize,
    last_updated: String,
}

#[derive(Debug, Serialize, Deserialize)]
struct ResourceMetadata {
    version: String,
    build_date: String,
    resources: HashMap<String, ResourceInfo>,
}

/// Get build information for reproducibility tracking.
/// Return package version, resource manifest time and Cargo minimum Rust version.
///
/// # Example
/// ```python
/// from durak import get_build_info
/// info = get_build_info()
/// print(info['durak_version'])  # '0.4.0'
/// ```
#[pyfunction]
fn get_build_info() -> HashMap<String, String> {
    let mut info = HashMap::new();
    info.insert("durak_version".to_string(), env!("CARGO_PKG_VERSION").to_string());
    info.insert("package_name".to_string(), env!("CARGO_PKG_NAME").to_string());
    
    // Build date would need to be set via build.rs or env vars
    // For now, we'll use the embedded metadata's build_date
    if let Ok(metadata) = serde_json::from_str::<ResourceMetadata>(RESOURCE_METADATA) {
        info.insert("build_date".to_string(), metadata.build_date);
    }
    
    // Minimum compiler declared in Cargo.toml.
    let rust_version = env!("CARGO_PKG_RUST_VERSION");
    info.insert("rust_version".to_string(), rust_version.to_string());
    
    info
}

/// Get embedded resource versions and checksums for reproducibility.
/// Returns a dictionary mapping resource names to their metadata (version, checksum, item count, etc.)
///
/// # Example
/// ```python
/// from durak import get_resource_info
/// resources = get_resource_info()
/// print(resources['stopwords_base']['checksum'])  # 'a3f5b8c9d2e1f4a7...'
/// print(resources['stopwords_base']['item_count'])  # 442
/// ```
#[pyfunction]
fn get_resource_info(py: Python) -> PyResult<HashMap<String, Py<pyo3::types::PyAny>>> {
    let metadata: ResourceMetadata = serde_json::from_str(RESOURCE_METADATA)
        .expect("Failed to parse embedded resource metadata");
    
    // Convert to Python dicts with proper types
    let mut result = HashMap::new();
    for (key, info) in metadata.resources {
        let resource_dict = pyo3::types::PyDict::new(py);
        resource_dict.set_item("name", info.name)?;
        resource_dict.set_item("version", info.version)?;
        resource_dict.set_item("source", info.source)?;
        resource_dict.set_item("checksum", info.checksum)?;
        resource_dict.set_item("item_count", info.item_count)?;  // Keep as int
        resource_dict.set_item("last_updated", info.last_updated)?;
        result.insert(key, resource_dict.into());
    }
    Ok(result)
}

/// The internal Rust part of the Durak library.
/// High-performance Turkish NLP operations with embedded resources.
#[pymodule]
fn _durak_core(_py: Python, m: &Bound<'_, PyModule>) -> PyResult<()> {
    // Core text processing functions
    m.add_function(wrap_pyfunction!(fast_normalize, m)?)?;
    m.add_function(wrap_pyfunction!(tokenize_with_offsets, m)?)?;
    m.add_function(wrap_pyfunction!(tokenize_with_normalized_offsets, m)?)?;

    // Lemmatization functions
    m.add_function(wrap_pyfunction!(lookup_lemma, m)?)?;
    m.add_function(wrap_pyfunction!(strip_suffixes, m)?)?;
    m.add_function(wrap_pyfunction!(strip_suffixes_validated, m)?)?;

    // Vowel harmony checker
    m.add_function(wrap_pyfunction!(check_vowel_harmony_py, m)?)?;

    m.add_function(wrap_pyfunction!(syllabification::syllabify, m)?)?;
    m.add_function(wrap_pyfunction!(syllabification::syllabify_with_separator, m)?)?;
    m.add_function(wrap_pyfunction!(syllabification::syllable_count, m)?)?;

    // Embedded resource accessors
    m.add_function(wrap_pyfunction!(get_apostrophes, m)?)?;
    m.add_function(wrap_pyfunction!(get_emoji_sentiment, m)?)?;
    m.add_function(wrap_pyfunction!(get_detached_suffixes, m)?)?;
    m.add_function(wrap_pyfunction!(get_stopwords_base, m)?)?;
    m.add_function(wrap_pyfunction!(get_stopwords_metadata, m)?)?;
    m.add_function(wrap_pyfunction!(get_stopwords_social_media, m)?)?;

    // Reproducibility & versioning API
    m.add_function(wrap_pyfunction!(get_build_info, m)?)?;
    m.add_function(wrap_pyfunction!(get_resource_info, m)?)?;

    Ok(())
}

// ============================================================================
// UNIT TESTS
// ============================================================================

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_suffix_tables_preserve_priority() {
        for compounds in [suffixes::COMPOUND_SUFFIXES, &[][..]] {
            let mut expected: Vec<_> = compounds
                .iter()
                .chain(suffixes::NOMINAL_SUFFIXES)
                .chain(suffixes::VERBAL_SUFFIXES)
                .copied()
                .filter(|s| s.chars().count() > 1)
                .collect();
            expected.sort_by(|a, b| b.len().cmp(&a.len()));
            expected.dedup();

            let actual = sorted_suffixes(compounds);
            assert_eq!(actual.len(), expected.len());
            for (entry, suffix) in actual.into_iter().zip(expected) {
                assert_eq!(entry, (suffix, suffix.chars().count()));
            }
        }
    }

    #[test]
    fn test_token_regex_keeps_circumflex_vowels() {
        let tokens: Vec<String> = tokenize_with_offsets("Hâlâ kâr etmedi, dinî ÂLÎ")
            .into_iter()
            .map(|(tok, _, _)| tok)
            .collect();
        assert_eq!(tokens, vec!["Hâlâ", "kâr", "etmedi", ",", "dinî", "ÂLÎ"]);
    }

    #[test]
    fn test_lemma_dict_loading() {
        let dict = get_lemma_dict();

        // Verify dictionary is not empty
        assert!(!dict.is_empty(), "Lemma dictionary should not be empty");

        // Verify we have more than mock data (original had 3 entries)
        assert!(
            dict.len() > 100,
            "Dictionary should contain more than 100 entries, got {}",
            dict.len()
        );

        println!("✓ Loaded {} lemma entries", dict.len());
    }

    #[test]
    fn test_lookup_lemma_high_frequency_nouns() {
        // Test common noun inflections
        let test_cases = vec![
            ("kitaplar", Some("kitap")),
            ("evler", Some("ev")),
            ("insanlar", Some("insan")),
            ("arabalar", Some("araba")),
            ("çocuklar", Some("çocuk")),
            ("adamlar", Some("adam")),
            ("şehirler", Some("şehir")),
        ];

        for (inflected, expected) in test_cases {
            let result = lookup_lemma(inflected);
            let expected_str = expected.map(|s| s.to_string());
            assert_eq!(
                result, expected_str,
                "Failed: {} -> {:?} (expected: {:?})",
                inflected, result, expected_str
            );
        }
    }

    #[test]
    fn test_lookup_lemma_high_frequency_verbs() {
        // Test common verb inflections
        let test_cases = vec![
            ("geliyorum", Some("gel")),
            ("gittim", Some("git")),
            ("yapıyorum", Some("yap")),
            ("söyledi", Some("söyle")),
        ];

        for (inflected, expected) in test_cases {
            let result = lookup_lemma(inflected);
            let expected_str = expected.map(|s| s.to_string());
            assert_eq!(
                result, expected_str,
                "Failed: {} -> {:?} (expected: {:?})",
                inflected, result, expected_str
            );
        }
    }

    #[test]
    fn test_lookup_lemma_with_resource_dict() {
        // Test lookups from embedded turkish_lemma_dict.txt
        let test_cases = vec![
            ("kitaplar", "kitap"),
            ("evler", "ev"),
            ("geliyorum", "gel"),
            ("aldım", "al"),
            ("adamlar", "adam"),
            ("anaları", "ana"),
        ];

        for (inflected, expected_lemma) in test_cases {
            let result = lookup_lemma(inflected);
            assert_eq!(result, Some(expected_lemma.to_string()),
                "lookup_lemma('{}') should return '{}', got: {:?}",
                inflected, expected_lemma, result
            );
        }
    }

    #[test]
    fn test_lookup_lemma_oov_words() {
        // Out-of-vocabulary words should return None
        let oov_words = vec!["bilgisayar", "internet", "xyz123", "nonexistent"];

        for word in oov_words {
            let result = lookup_lemma(word);
            assert_eq!(
                result, None,
                "OOV word '{}' should return None, got: {:?}",
                word, result
            );
        }
    }

    #[test]
    fn test_lemma_dict_format_validation() {
        let dict = get_lemma_dict();

        // Check a few entries to ensure proper format
        for (inflected, lemma) in dict.iter().take(10) {
            assert!(!inflected.is_empty(), "Inflected form should not be empty");
            assert!(!lemma.is_empty(), "Lemma should not be empty");
            assert!(
                !inflected.contains('\t'),
                "Inflected form should not contain tabs"
            );
            assert!(!lemma.contains('\t'), "Lemma should not contain tabs");
        }
    }

    #[test]
    fn test_strip_suffixes_basic() {
        // Test basic suffix stripping (heuristic fallback)
        let test_cases = vec![
            ("kitaplar", "kitap"),
            ("evler", "ev"),
            ("insanlar", "insan"),
        ];

        for (word, expected_contains) in test_cases {
            let result = strip_suffixes(word);
            assert!(
                result.contains(expected_contains),
                "strip_suffixes({}) = '{}' should contain '{}'",
                word,
                result,
                expected_contains
            );
        }
    }

    #[test]
    fn test_strip_suffixes_validated_lenient() {
        // Test validated stripping with lenient mode (phonotactic rules only)
        let test_cases = vec![
            ("kitaplar", "kitap"),
            ("evlerden", "ev"),
            ("insanların", "insan"),
        ];

        for (word, expected) in test_cases {
            let result = strip_suffixes_validated(word, false, 2, true);
            assert_eq!(
                result, expected,
                "strip_suffixes_validated({}, lenient) should be '{}'",
                word, expected
            );
        }
    }

    #[test]
    fn test_strip_suffixes_validated_strict() {
        // Test validated stripping with strict mode (dictionary only)
        let test_cases = vec![
            ("kitaplar", "kitap"),
            ("evler", "ev"),
            ("geliyorum", "gel"),
            ("gittim", "git"),
        ];

        for (word, expected) in test_cases {
            let result = strip_suffixes_validated(word, true, 2, true);
            assert_eq!(
                result, expected,
                "strip_suffixes_validated({}, strict) should be '{}'",
                word, expected
            );
        }
    }

    #[test]
    fn test_validated_prevents_overstripping() {
        // Demonstrate that validated stripping prevents over-stripping
        // where naive stripping would go too far

        // Example: "kitaplardan" -> naive might strip to "ki" or "k"
        // but validated should stop at "kitap"
        let word = "kitaplardan";
        let validated_result = strip_suffixes_validated(word, true, 2, true);

        // Should be a valid root
        assert!(
            validated_result.len() >= 2,
            "Validated result should respect min length"
        );
        assert_eq!(
            validated_result, "kitap",
            "Should stop at known root 'kitap', not overstrip"
        );
    }

    #[test]
    fn test_validated_min_length() {
        // Test that minimum root length is enforced
        let validator_strict = RootValidator::new(3, false);

        // "ev" is only 2 chars, should be rejected
        assert!(!validator_strict.is_valid_root("ev"));

        // "kitap" is 5 chars, should be accepted
        assert!(validator_strict.is_valid_root("kitap"));
    }

    #[test]
    fn test_morphotactic_validation() {
        for (word, root) in [
            ("kitaplarımda", "kitap"),
            ("telefonlarımda", "telefon"),
            ("evlerimizden", "ev"),
            ("çocuklarım", "çocuk"),
        ] {
            assert_eq!(strip_suffixes_validated(word, false, 2, true), root, "{word}");
        }
        assert_ne!(strip_suffixes_validated("kitapdalar", false, 2, true), "kitap");
    }

    #[test]
    fn plural_ends_nominal_stripping() {
        for (form, root) in [
            ("defterlerden", "defter"), ("yıldızlar", "yıldız"),
            ("biletler", "bilet"), ("haberler", "haber"),
            ("yazmışlar", "yaz"), ("severler", "sev"), ("geldiler", "gel"),
        ] {
            assert_eq!(strip_suffixes(form), root, "{form}");
            assert_eq!(strip_suffixes_validated(form, false, 2, true), root, "{form}");
        }
    }

    #[test]
    fn preserve_free_roots() {
        for root in ["veri", "yapı", "tanı", "altyapı", "renk", "kent", "girişim", "toplum"] {
            let suffix = if ["veri", "renk", "kent", "girişim"].contains(&root) { "ler" } else { "lar" };
            assert_eq!(strip_suffixes_validated(&format!("{root}{suffix}"), false, 2, true), root);
        }
        for root in ["girişim", "toplum"] {
            assert_eq!(strip_suffixes(root), root);
        }
    }

    #[test]
    fn normalize_turkish_i() {
        assert_eq!(fast_normalize("IĞDIR İZMİR", true, true), "ığdır izmir");
    }

    #[test]
    fn normalize_flags() {
        assert_eq!(fast_normalize("İIĞ", true, false), "iiğ");
        for flag in [true, false] {
            assert_eq!(fast_normalize("İIĞ", false, flag), "İIĞ");
        }
    }

    #[test]
    fn normalize_empty_and_symbols() {
        for text in ["", "123 🏠!", "şçüöğ"] {
            assert_eq!(fast_normalize(text, true, true), text);
        }
    }

    #[test]
    fn offsets_empty() {
        assert!(tokenize_with_offsets("  ").is_empty());
        assert!(tokenize_with_offsets("").is_empty());
    }

    #[test]
    fn offsets_multibyte() {
        assert_eq!(tokenize_with_offsets("şu 🏠!"), vec![
            ("şu".into(), 0, 2), ("🏠".into(), 3, 4), ("!".into(), 4, 5)
        ]);
    }

    #[test]
    fn offsets_compounds() {
        assert_eq!(tokenize_with_offsets("e-posta Ankara’da"), vec![
            ("e-posta".into(), 0, 7), ("Ankara’da".into(), 8, 17)
        ]);
    }

    #[test]
    fn offsets_normalized() {
        assert_eq!(tokenize_with_offsets("İ I ı i").last().unwrap().2, 7);
        assert_eq!(tokenize_with_normalized_offsets("  İĞNE 3,5"), vec![
            ("iğne".into(), 2, 6), ("3,5".into(), 7, 10)
        ]);
    }

    #[test]
    fn test_validated_vs_naive_comparison() {
        // Compare validated vs naive stripping to show improvements
        // Validated is SAFER - it might strip less (longer) OR more accurately (shorter)
        // The key is it won't produce invalid roots
        let test_words = vec!["kitaplardan", "evlerden", "insanların"];

        for word in test_words {
            let naive = strip_suffixes(word);
            let validated = strip_suffixes_validated(word, true, 2, true);

            println!(
                "Word: {} | Naive: {} | Validated: {}",
                word, naive, validated
            );

            // Validated should produce a valid root (length >= min)
            assert!(
                validated.len() >= 2,
                "Validated root '{}' should meet minimum length",
                validated
            );

            // Just demonstrate that both methods work (they may differ)
            // The point is validated is linguistically safer
        }
    }

    #[test]
    fn check_harmony_before_default_stripping() {
        for invalid in ["evlar", "adamler", "kitapler", "kentlar", "masalerden"] {
            assert_eq!(strip_suffixes(invalid), invalid);
            assert_eq!(strip_suffixes_validated(invalid, false, 2, true), invalid);
        }
        for (word, root) in [("evler", "ev"), ("adamlar", "adam"), ("kitaplardan", "kitap")] {
            assert_eq!(strip_suffixes(word), root);
        }
    }

    #[test]
    fn test_vowel_harmony_integration() {
        // Test that vowel harmony validation prevents invalid stripping

        // Valid harmony cases (should strip)
        let valid_cases = vec![
            ("kitaplar", "kitap"), // back + -lar (back) ✓
            ("evler", "ev"),       // front + -ler (front) ✓
            ("masalar", "masa"),   // back + -lar (back) ✓
            ("şehirler", "şehir"), // front + -ler (front) ✓
        ];

        for (word, expected) in valid_cases {
            let result = strip_suffixes_validated(word, false, 2, true);
            assert_eq!(
                result, expected,
                "Vowel harmony should allow {} -> {}",
                word, expected
            );
        }

        // Note: Testing invalid harmony cases is tricky because our suffix list
        // naturally follows harmony rules. In production, this prevents
        // accidentally accepting malformed words.
    }

    #[test]
    fn test_harmony_flag_control() {
        // Test that check_harmony flag works
        let word = "kitaplar";

        // With harmony check (default)
        let with_harmony = strip_suffixes_validated(word, false, 2, true);

        // Without harmony check
        let without_harmony = strip_suffixes_validated(word, false, 2, false);

        // Both should work for valid Turkish words
        assert_eq!(with_harmony, "kitap");
        assert_eq!(without_harmony, "kitap");

        println!(
            "Harmony check can be toggled: with={}, without={}",
            with_harmony, without_harmony
        );
    }

    #[test]
    fn test_vowel_harmony_prevents_overstripping() {
        // Demonstrate that harmony checking helps prevent over-stripping
        // by rejecting suffix candidates that violate harmony

        let test_word = "kitaplardan"; // book-PLUR-ABL

        // With harmony checking
        let with_harmony = strip_suffixes_validated(test_word, false, 2, true);

        // Should strip to valid root
        assert!(with_harmony.len() >= 2);
        assert_eq!(with_harmony, "kitap");

        println!("Harmony validation: {} -> {}", test_word, with_harmony);
    }
}
