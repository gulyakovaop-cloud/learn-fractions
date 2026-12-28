"""Sliding-window helpers for the Russian MissingLetter exercise (TASK7 Phase 6).

Keeps the window/picker logic out of the exercise class, per the
forward-compatible design constraints in spec/TASK7-RussianAlphabetReading.md.
"""

import random
from typing import List, Optional, Tuple

from exercises.russian_alphabet_data import RussianLetter, get_all_letters

WINDOW_SIZE = 5


def letter_index(letter_id: str) -> int:
    """Return the position of a letter in the ordered alphabet.

    Raises:
        KeyError: If letter_id is not a known letter.
    """
    letters = get_all_letters()
    for i, letter in enumerate(letters):
        if letter.letter_id == letter_id:
            return i
    raise KeyError(f"Unknown letter_id: {letter_id}")


def window_start(letter_id: str, shift: int = 0) -> int:
    """Compute the clamped start index of a window containing the letter.

    The window is WINDOW_SIZE consecutive letters that include the given
    letter. ``shift`` nudges the window left/right (in steps of one letter)
    so a wrong answer can be re-asked with a freshly generated layout.

    Raises:
        KeyError: If letter_id is not a known letter.
    """
    n = len(get_all_letters())
    index = letter_index(letter_id)

    # Latest start position such that index falls inside [start, start + WINDOW_SIZE - 1]
    start = index - (WINDOW_SIZE - 1)
    start = max(0, min(start, n - WINDOW_SIZE))
    # Shift the window without losing the target letter
    start = max(0, min(start + shift, n - WINDOW_SIZE))
    return start


def generate_window(letter_id: str, shift: int = 0) -> Tuple[List[RussianLetter], str]:
    """Build the 5-letter window for a target letter.

    Returns:
        Tuple of (window_letters, missing_letter_id), where
        window_letters are the letters shown in order with exactly one
        slot empty (represented as None) and missing_letter_id is the
        letter that was removed.
    """
    letters = get_all_letters()
    start = window_start(letter_id, shift)
    window = letters[start:start + WINDOW_SIZE]

    # Pad at the alphabet edges so all WINDOW_SIZE slots are always filled
    if start + WINDOW_SIZE > len(letters):
        window = window + [None] * (WINDOW_SIZE - len(window))

    # The target letter is the one removed; its slot position is random
    target_index = window.index(next(l for l in window
                                     if l is not None and l.letter_id == letter_id))
    display = list(window)
    display[target_index] = None
    return display, letter_id


def pick_distractors(missing_letter_id: str, count: int = 3) -> List[RussianLetter]:
    """Pick distractor letters from outside the target letter's window.

    Uses a window centered on the target letter so distractors never come
    from the letters being practiced.
    """
    letters = get_all_letters()
    index = letter_index(missing_letter_id)
    lo = max(0, index - (WINDOW_SIZE // 2))
    hi = min(len(letters), lo + WINDOW_SIZE)
    candidates = [l for i, l in enumerate(letters)
                  if (i < lo or i >= hi) and l.letter_id != missing_letter_id]
    return random.sample(candidates, count)