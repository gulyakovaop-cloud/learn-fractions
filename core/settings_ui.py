"""Settings screen state logic (TASK12): pygame-free so it stays testable.

The toggle state is a plain dict of config_key -> enabled. GameManager owns
the on-screen row geometry; this module owns only the state transitions.
"""

from typing import Dict, List, Optional, Set

# Short English UI labels per config key (exercise content stays Russian).
SETTINGS_LABELS: Dict[str, str] = {
    "number_line": "Number line",
    "fraction_comparison": "Compare fractions",
    "adv_comparison_easy": "Advanced comparison (easy)",
    "adv_comparison_medium": "Advanced comparison (medium)",
    "adv_comparison_hard": "Advanced comparison (hard)",
    "multiplication_easy": "Multiplication (easy)",
    "multiplication_medium": "Multiplication (medium)",
    "multiplication_hard": "Multiplication (hard)",
    "mult_times_table_4": "Times table up to 4",
    "mult_times_table_5": "Times table up to 5",
    "mult_times_table_6": "Times table up to 6",
    "mult_times_table_7": "Times table up to 7",
    "double_number_line_easy": "Two number lines (easy)",
    "double_number_line_medium": "Two number lines (medium)",
    "double_number_line_hard": "Two number lines (hard)",
    "russian_letter_listening": "Russian: listen and pick the letter",
    "russian_missing_letter": "Russian: missing letter",
    "russian_sentence_words": "Russian: which word is missing?",
}


def new_settings_state(keys: List[str],
                       saved_enabled: Optional[Set[str]] = None,
                       known_when_saved: Optional[Set[str]] = None) -> Dict[str, bool]:
    """Build the initial toggle state.

    - saved_enabled is None (no config file yet): everything on.
    - saved_enabled is a set: keys in it are on, others off. Keys the
      config could not have known about (not in known_when_saved, e.g. an
      exercise added after the config was written) default to on.
    """
    if saved_enabled is None:
        return {key: True for key in keys}
    if known_when_saved is None:
        return {key: key in saved_enabled for key in keys}
    return {key: (key in saved_enabled
                  or key not in known_when_saved)
            for key in keys}


def apply_row_click(state: Dict[str, bool], keys: List[str],
                    row: int) -> Dict[str, bool]:
    """Return a new state with the row's exercise toggled."""
    if not 0 <= row < len(keys):
        return state
    updated = dict(state)
    key = keys[row]
    updated[key] = not updated[key]
    return updated


def enabled_keys(state: Dict[str, bool]) -> Set[str]:
    """The config keys currently ticked in the settings state."""
    return {key for key, on in state.items() if on}