# TASK 12: Exercise Settings — Enable/Disable Exercises from the UI

## Objective

Let the child/parent choose **which exercises are active** in a game session.
A settings screen lists every known exercise with a tick box (`[✓]` / `[ ]`);
clicking a row toggles it. The selection is saved to a small JSON config file
and only enabled exercises are played.

Design goals (why this spec is shaped this way):

- **Tiny, reviewable diff.** New code lives in 2–3 new files; `GameManager`,
  `core/exercise.py` and all exercise classes stay untouched.
- **No new frameworks.** Plain JSON, plain pygame rectangles — the same
  patterns already used by the game.
- **Reversible.** Git revert removes wiring without rewriting existing logic.

## Current situation

- The exercise list is hard-coded in `learn_pygame_solid.py::main()`; today
  "disabling" an exercise means commenting out a line.
- Every `Exercise` subclass already returns a stable id from `get_type()`
  (e.g. `"number_line"`, `"russian_sentence_words"`). Some ids embed a
  difficulty (`multiplication_easy`, `advanced_fraction_comparison_hard`).
- `GameManager.__init__` simply receives `List[Exercise]` — it does not care
  where the list comes from.

## Design

Three small pieces, wired together in `main()` only.

### 1. Exercise registry — `core/registry.py`

A single list of `(config_key, factory)` pairs covering **every** exercise the
project knows about, including variants that are currently commented out in
`main()`:

```python
# core/registry.py
from typing import Callable, List
from core.exercise import Exercise

def _catalog() -> List[tuple[str, Callable[[], Exercise]]]:
    return [
        ("number_line",              NumberLineExercise),
        ("fraction_comparison",      FractionComparisonExercise),
        ("adv_comparison_easy",      lambda: AdvancedFractionComparisonExercise("easy")),
        ("adv_comparison_medium",    lambda: AdvancedFractionComparisonExercise("medium")),
        ("adv_comparison_hard",      lambda: AdvancedFractionComparisonExercise("hard")),
        ("multiplication_easy",      lambda: MultiplicationExercise("easy")),
        ("multiplication_medium",    lambda: MultiplicationExercise("medium")),
        ("multiplication_hard",      lambda: MultiplicationExercise("hard")),
        ("mult_times_table_4",       lambda: MultiplicationExerciseNum(4)),
        ("mult_times_table_5",       lambda: MultiplicationExerciseNum(5)),
        ("mult_times_table_6",       lambda: MultiplicationExerciseNum(6)),
        ("mult_times_table_7",       lambda: MultiplicationExerciseNum(7)),
        ("double_number_line_easy",  lambda: DoubleNumberLineExercise("easy")),
        ("double_number_line_medium", lambda: DoubleNumberLineExercise("medium")),
        ("double_number_line_hard",  lambda: DoubleNumberLineExercise("hard")),
        ("russian_letter_listening", RussianLetterListeningExercise),
        ("russian_missing_letter",   RussianMissingLetterExercise),
        ("russian_sentence_words",   RussianSentenceWordsExercise),
    ]

def build_all() -> List[Exercise]:
    """Instantiate every exercise in the catalog."""
    return [factory() for _key, factory in _catalog()]

def catalog_keys() -> List[str]:
    """Stable config keys, in catalog order (used by the settings UI)."""
    return [key for key, _ in _catalog()]
```

Rules:

- `config_key` is **stable forever** — it is persisted in the config file.
  Renaming a key breaks saved configs, so keys are versioned content, not
  refactoring fodder.
- Adding a new exercise = one new line in `_catalog()`. Nothing else changes.
- Factories (lambdas) are used so exercises with constructor arguments are
  instantiated only when needed.

### 2. Config load/save — `core/exercise_config.py`

Plain JSON at `data/config.json`:

```json
{
  "enabled": [
    "russian_letter_listening",
    "russian_missing_letter",
    "russian_sentence_words"
  ]
}
```

Module surface (~20 lines):

```python
DEFAULT_CONFIG_PATH = "data/config.json"

def load(path: str = DEFAULT_CONFIG_PATH) -> set[str]:
    """Return the set of enabled config keys.

    - File missing / unreadable / invalid JSON  -> all keys enabled.
    - Unknown ids in the file are ignored silently
      (forward/backward compatible across versions).
    - Empty result after filtering is allowed here;
      main() decides what to do (see 'Edge cases').
    """

def save(enabled: set[str], path: str = DEFAULT_CONFIG_PATH) -> None:
    """Write the enabled set as sorted JSON for easy diffing/review."""
```

Note: `load()` needs the catalog to know the "all enabled" default and to
filter unknown ids, so it imports `catalog_keys()` from `core/registry.py`.
Keep the import direction one-way: `registry` knows nothing about config.

### 3. Settings screen — inside `GameManager` (small, self-contained)

State: one boolean plus the toggles.

```python
self.settings_open = False
self.settings_state: dict[str, bool] = {}   # key -> enabled
```

Behavior:

- A **"Settings" button** next to the existing Exit button opens the screen.
  While `settings_open` is True, normal game input is ignored and
  `render_settings()` / `_handle_settings_input()` take over.
- The screen lists one row per catalog entry, in catalog order:
  - Tick box drawn as `[✓]` (enabled) / `[ ]` (disabled) plus a human label.
  - Rows are `pygame.Rect`s; clicking toggles `settings_state[key]`
    (same collision pattern as existing buttons — no widget classes).
- Labels: short human-readable names kept in a small dict
  `SETTINGS_LABELS: dict[str, str]` in the same module (English labels,
  e.g. `"russian_letter_listening" -> "Russian: listen and pick the letter"`).
  Russian exercise content itself stays Russian; only UI labels are English.
- A **"Done" button** closes the screen and calls `exercise_config.save(...)`.
- Scroll is **not needed** for ~18 rows at 28 px row height (18 × 28 = 504 px
  fits the 600 px screen with title + Done button). If the catalog grows past
  ~18 entries, add keyboard PgUp/PgDn offset — do not build a scroll widget.

### 4. Wiring in `main()` — the only change to existing code

Replace the hard-coded/commented-out list with:

```python
enabled = exercise_config.load()
exercises = [ex for ex in build_all()
             if <key of ex> in enabled]
```

Because config keys are catalog keys (not `get_type()`), `build_all()` should
return pairs or the filter should run on keys directly:

```python
exercises = [factory() for key, factory in registry._catalog()
             if key in enabled]
```

(Prefer exposing a public `registry.build(enabled_keys: set[str]) -> List[Exercise]`
so `main()` stays a one-liner and `_catalog` stays private.)

## Edge cases

| Case | Behavior |
|---|---|
| `data/config.json` missing or corrupt | All exercises enabled (default). |
| Unknown key inside `enabled` | Ignored on load; never written back unless toggled via UI (save rewrites from catalog state). |
| All exercises disabled / saved session has empty list | Do not start a game. Show a message ("No exercises selected — open Settings") and keep the settings screen open. |
| New exercise added later, absent from old config | Treated as **enabled** by default (missing key → default True when the UI builds `settings_state`). |
| Exercise constructor raises (e.g. missing data file) | Fail fast with the exercise key in the error message — settings UI must not swallow errors. |

## Testing (no pygame window needed except the render smoke test)

`tests/test_exercise_config.py`:

1. Missing file → all catalog keys returned.
2. Round-trip: `save({"a","b"})` then `load()` returns the same set.
3. Unknown id in JSON is ignored.
4. Invalid JSON → all enabled.
5. `registry.build({"russian_missing_letter"})` returns exactly one exercise
   with the expected `get_type()`.
6. `registry.build(set())` returns an empty list.

Settings screen: unit-test the toggle logic by extracting
`_settings_row_rects()` (pure geometry, returns key + Rect per row) and testing
that a click in row N flips key N — no pygame surface required.

## Out of scope

- Persisting health/progress per exercise.
- Per-difficulty statistics or adaptive difficulty.
- Drag-and-drop reordering of exercises (session order stays random via
  `GameManager.next_question`).
- Translating the settings UI into Russian.

## Files touched

| File | Change |
|---|---|
| `core/registry.py` | **New** — catalog + build |
| `core/exercise_config.py` | **New** — load/save JSON |
| `core/game_manager.py` | Settings state, render, input, Done/Settings buttons |
| `learn_pygame_solid.py` | Replace hard-coded list with `registry.build(enabled)` |
| `data/config.json` | Created on first save (not committed) |
| `tests/test_exercise_config.py` | **New** — tests above |
| `spec/TODO.md` | Mark idea as specced |