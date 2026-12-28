"""Exercise registry (TASK12): one catalog of every known exercise.

The config key of each entry is stable content — it is persisted in
data/config.json, so renaming a key breaks saved configs. Adding a new
exercise means adding one line to _catalog().
"""

from typing import Callable, List, Optional, Set, Tuple

from core.exercise import Exercise
from exercises.number_line_exercise import NumberLineExercise
from exercises.fraction_comparison_exercise import FractionComparisonExercise
from exercises.advanced_fraction_comparison_exercise import AdvancedFractionComparisonExercise
from exercises.multiplication_exercise import MultiplicationExercise
from exercises.multiplication_exercise_num import MultiplicationExerciseNum
from exercises.double_number_line_exercise import DoubleNumberLineExercise
from exercises.russian_letter_listening_exercise import RussianLetterListeningExercise
from exercises.russian_missing_letter_exercise import RussianMissingLetterExercise
from exercises.russian_sentence_words_exercise import RussianSentenceWordsExercise


def _catalog() -> List[Tuple[str, Callable[[], Exercise]]]:
    """All known exercises as (config_key, factory) pairs, in display order."""
    return [
        ("number_line", NumberLineExercise),
        ("fraction_comparison", FractionComparisonExercise),
        ("adv_comparison_easy", lambda: AdvancedFractionComparisonExercise("easy")),
        ("adv_comparison_medium", lambda: AdvancedFractionComparisonExercise("medium")),
        ("adv_comparison_hard", lambda: AdvancedFractionComparisonExercise("hard")),
        ("multiplication_easy", lambda: MultiplicationExercise("easy")),
        ("multiplication_medium", lambda: MultiplicationExercise("medium")),
        ("multiplication_hard", lambda: MultiplicationExercise("hard")),
        ("mult_times_table_4", lambda: MultiplicationExerciseNum(4)),
        ("mult_times_table_5", lambda: MultiplicationExerciseNum(5)),
        ("mult_times_table_6", lambda: MultiplicationExerciseNum(6)),
        ("mult_times_table_7", lambda: MultiplicationExerciseNum(7)),
        ("double_number_line_easy", lambda: DoubleNumberLineExercise("easy")),
        ("double_number_line_medium", lambda: DoubleNumberLineExercise("medium")),
        ("double_number_line_hard", lambda: DoubleNumberLineExercise("hard")),
        ("russian_letter_listening", RussianLetterListeningExercise),
        ("russian_missing_letter", RussianMissingLetterExercise),
        ("russian_sentence_words", RussianSentenceWordsExercise),
    ]


def catalog_keys() -> List[str]:
    """Stable config keys, in catalog order (used by the settings UI)."""
    return [key for key, _ in _catalog()]


def build(enabled_keys: Optional[Set[str]] = None) -> List[Exercise]:
    """Instantiate exercises; when enabled_keys is None, build them all.

    An exercise whose constructor fails (e.g. a broken data file) is
    skipped with a warning instead of crashing the whole game.
    """
    exercises: List[Exercise] = []
    for key, factory in _catalog():
        if enabled_keys is not None and key not in enabled_keys:
            continue
        try:
            exercises.append(factory())
        except Exception as e:
            print(f"Warning: skipping exercise '{key}': {e}")
    return exercises


def build_all() -> List[Exercise]:
    """Instantiate every exercise in the catalog."""
    return build()