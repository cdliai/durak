//! Turkish spelling rules for syllable boundaries between vowels.
use pyo3::prelude::*;

fn is_vowel(c: char) -> bool {
    matches!(
        c,
        'a' | 'e'
            | 'ı'
            | 'i'
            | 'o'
            | 'ö'
            | 'u'
            | 'ü'
            | 'â'
            | 'î'
            | 'û'
            | 'A'
            | 'E'
            | 'I'
            | 'İ'
            | 'O'
            | 'Ö'
            | 'U'
            | 'Ü'
            | 'Â'
            | 'Î'
            | 'Û'
    )
}

/// Keep the last intervening consonant with the next vowel. Apostrophes
/// remain in the original spelling and do not count as consonants.
#[pyfunction]
pub fn syllabify(word: &str) -> Vec<String> {
    let mut syllables = Vec::new();
    let mut start = 0;
    let mut seen_vowel = false;
    let mut last_consonant = None;
    for (i, c) in word.char_indices() {
        if is_vowel(c) {
            if seen_vowel {
                let boundary = last_consonant.unwrap_or(i);
                syllables.push(word[start..boundary].to_owned());
                start = boundary;
            }
            seen_vowel = true;
            last_consonant = None;
        } else if c.is_alphabetic() {
            last_consonant = Some(i);
        }
    }
    if !word.is_empty() {
        syllables.push(word[start..].to_owned());
    }
    syllables
}

#[pyfunction]
pub fn syllabify_with_separator(word: &str, separator: &str) -> String {
    syllabify(word).join(separator)
}

#[pyfunction]
pub fn syllable_count(word: &str) -> usize {
    let vowels = word.chars().filter(|&c| is_vowel(c)).count();
    // Preserve vowel-less tokens as one unsplit unit.
    vowels.max(usize::from(!word.is_empty()))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn boundaries_preserve_input() {
        for word in [
            "",
            "k",
            "su",
            "aile",
            "İstanbul",
            "Türkçe",
            "Türkiye'nin",
            "ÂLÎ",
        ] {
            let parts = syllabify(word);
            assert_eq!(parts.concat(), word);
            assert_eq!(parts.len(), syllable_count(word));
        }
        assert_eq!(syllabify("Türkçe"), ["Türk", "çe"]);
        assert_eq!(syllabify("kontrol"), ["kont", "rol"]);
    }
}
