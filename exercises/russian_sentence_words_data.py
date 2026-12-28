"""
Russian Sentence Words data loader (TASK10).

Loads and validates data/exercises/russian_sentence_words/sentences.json.
Fails fast with a clear ValueError if the file is missing or violates the
sentence rules from spec/TASK10-RussianSentenceWords.md.
"""

import json
import os
from typing import List

DATA_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'data', 'exercises', 'russian_sentence_words', 'sentences.json',
)

# Sentence content rules (spec/TASK10-RussianSentenceWords.md).
# 3-word sentences are allowed: they are simpler and fine for young learners.
MIN_SENTENCE_WORDS = 3
MAX_SENTENCE_WORDS = 8
MIN_WORD_LEN = 1
MAX_WORD_LEN = 10
DISTRACTOR_COUNT = 3


class RussianSentence:
    """One sentence row from the data file."""

    def __init__(self, sentence_id: str, words: List[str], hide: int,
                 distractors: List[str]):
        self.sentence_id = sentence_id
        self.words = words
        self.hide = hide
        self.distractors = distractors

    @property
    def hidden_word(self) -> str:
        return self.words[self.hide]

    def display_text(self) -> str:
        """Sentence with the hidden word replaced by blanks, period appended."""
        shown = ['______' if i == self.hide else w
                 for i, w in enumerate(self.words)]
        return ' '.join(shown) + '.'

    def options(self) -> List[str]:
        """Correct word + distractors (shuffling is the exercise's job)."""
        return [self.hidden_word] + list(self.distractors)

    def __repr__(self):
        return f"RussianSentence({self.sentence_id!r}, hide={self.hide})"


def _validate_word(word, context: str) -> None:
    if not isinstance(word, str) or not word.isalpha():
        raise ValueError(f"{context}: word must be letters only, got {word!r}")
    if not all('\u0400' <= ch <= '\u04FF' for ch in word):
        raise ValueError(f"{context}: word must be Cyrillic, got {word!r}")
    if not MIN_WORD_LEN <= len(word) <= MAX_WORD_LEN:
        raise ValueError(
            f"{context}: word must be {MIN_WORD_LEN}-{MAX_WORD_LEN} letters, "
            f"got {len(word)} in {word!r}")


def _validate_sentence(entry, index: int) -> RussianSentence:
    context = f"sentence #{index}"
    if not isinstance(entry, dict):
        raise ValueError(f"{context}: entry must be an object, got {entry!r}")

    sentence_id = entry.get('id')
    if not isinstance(sentence_id, str) or not sentence_id:
        raise ValueError(f"{context}: missing or invalid 'id'")
    context = f"sentence {sentence_id!r}"

    words = entry.get('words')
    if (not isinstance(words, list)
            or not MIN_SENTENCE_WORDS <= len(words) <= MAX_SENTENCE_WORDS):
        raise ValueError(
            f"{context}: 'words' must be a list of "
            f"{MIN_SENTENCE_WORDS}-{MAX_SENTENCE_WORDS} words, got {words!r}")
    for i, w in enumerate(words):
        _validate_word(w, f"{context} word #{i}")

    hide = entry.get('hide')
    if not isinstance(hide, int) or not 0 <= hide < len(words):
        raise ValueError(f"{context}: 'hide' must be an index into words, got {hide!r}")

    distractors = entry.get('distractors')
    if (not isinstance(distractors, list)
            or len(distractors) != DISTRACTOR_COUNT):
        raise ValueError(
            f"{context}: 'distractors' must be exactly {DISTRACTOR_COUNT} words, "
            f"got {distractors!r}")
    for d in distractors:
        _validate_word(d, f"{context} distractor")

    words_lower = {w.lower() for w in words}
    distractors_lower = [d.lower() for d in distractors]
    if len(set(distractors_lower)) != DISTRACTOR_COUNT:
        raise ValueError(f"{context}: distractors must be distinct, got {distractors!r}")
    overlap = words_lower & set(distractors_lower)
    if overlap:
        raise ValueError(f"{context}: distractors overlap sentence words: {overlap!r}")

    return RussianSentence(sentence_id, list(words), hide, list(distractors))


def load_sentences(path: str = DATA_FILE) -> List[RussianSentence]:
    """Load and validate all sentences.

    Individual invalid sentences are skipped with a warning (one bad card
    must not disable the whole exercise). Raises ValueError only when the
    file is missing/malformed, or no valid sentence remains.
    """
    if not os.path.isfile(path):
        raise ValueError(f"Sentences data file not found: {path}")
    with open(path, encoding='utf-8') as f:
        data = json.load(f)

    entries = data.get('sentences')
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{path}: 'sentences' must be a non-empty list")

    sentences: List[RussianSentence] = []
    for i, entry in enumerate(entries):
        try:
            sentences.append(_validate_sentence(entry, i))
        except ValueError as e:
            print(f"Warning: skipping {e}")

    if not sentences:
        raise ValueError(f"{path}: no valid sentences left after validation")

    ids = [s.sentence_id for s in sentences]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{path}: sentence ids are not unique: {ids!r}")

    return sentences