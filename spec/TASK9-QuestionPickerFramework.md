# TASK9: Question Picker Framework

## Motivation

Currently randomness is spread across every exercise: each exercise picks its
own random question internally (`random.randint`, `random.sample`, etc.), and
`GameManager.next_question()` picks a random exercise with `random.choice()`.

This causes two problems:

1. **Repetition.** With small question pools (e.g. `MultiplicationExerciseNum(3)`
   has only 4 facts: 2×2, 2×3, 3×2, 3×3), pure uniform randomness repeats the
   same facts quickly. Today's log shows 3×3 asked 10 times in one session.
2. **No learning-awareness.** The framework cannot weight question selection
   toward facts the learner got wrong, because it knows nothing about which
   questions exist or which were asked before.

## Proposed Design

Move question selection to the **framework level** as a pluggable strategy.
Exercises stop choosing their own random question and instead:

1. **Declare their universe** — the list of all questions they can ask
   (e.g. `[(2,2), (2,3), (3,2), (3,3)]` or the 33 letter ids).
2. **Accept a chosen item** — when asked to generate a question for a given
   item, produce exactly that question.

The framework's **PickerStrategy** then decides *which* item comes next,
and future strategies (round-robin, adaptive/repeat-incorrect) can be added
without touching any exercise code.

## Architecture

```
core/picker.py
├── QuestionItem          # hashable question identity, e.g. QuestionItem((2, 3))
├── PickerStrategy (ABC)  # .pick(universe) -> QuestionItem
└── RandomStrategy        # uniform random (STEP 1 — default behavior)

core/exercise.py
└── Exercise.get_question_universe() -> Optional[List[QuestionItem]]
    (new optional method; default returns None)

core/game_manager.py
└── next_question() chooses:
    1. exercise (random for now — see Out of Scope)
    2. if exercise declares a universe -> picker.pick(universe),
       then exercise.generate_question(item)
    3. else -> exercise.generate_question()  (legacy behavior, unchanged)

exercises/multiplication_exercise_num.py   # first adopter (STEP 1)
├── get_question_universe()  -> [(a,b) for a in 2..max for b in 2..max]
└── generate_question(item=None) -> uses item when given
```

## QuestionItem

A hashable wrapper so the framework can track "what was picked/answered"
in later strategies:

```python
class QuestionItem:
    def __init__(self, key: tuple): ...   # e.g. (2, 3) or ('letter', 'a')
    def __hash__(self): ...
    def __eq__(self, other): ...
```

The key is a plain tuple chosen by the exercise. Convention:

| Exercise type        | Key example      | Meaning            |
|----------------------|------------------|--------------------|
| multiplication_choice| `(2, 3)`         | factors a, b       |
| russian_letter_listening | `('letter', 'a')` | letter id       |

Keys must be stable across runs (they are the tracking identity).

## Exercise contract change

New optional method on the `Exercise` base class:

```python
def get_question_universe(self) -> Optional[List[QuestionItem]]:
    """Return all questions this exercise can ask, or None (legacy)."""
    return None
```

`generate_question` gains an optional parameter:

```python
def generate_question(self, item: Optional[QuestionItem] = None):
```

- If `item` is given, the exercise **must** produce that exact question.
- If `item` is None, behavior is unchanged (backward compatible for
  exercises that don't declare a universe).

Note: existing signatures stay compatible — callers that pass no argument
work everywhere.

## GameManager change

```python
def next_question(self):
    self.current_exercise = random.choice(self.exercises)  # unchanged (step 1)
    universe = self.current_exercise.get_question_universe()
    if universe:
        item = self.picker.pick(universe)
        self.question_text, self.correct_answer = \
            self.current_exercise.generate_question(item)
    else:
        self.question_text, self.correct_answer = \
            self.current_exercise.generate_question()
```

`self.picker` is injected (defaults to `RandomStrategy`), so it can be
configured or replaced later without changing GameManager logic.

## STEP 1 scope (this task — clean refactor only)

Deliverables:

1. `core/picker.py` with `QuestionItem`, `PickerStrategy` ABC, `RandomStrategy`.
2. `Exercise.get_question_universe()` optional method + optional `item`
   parameter on `generate_question` (documented in base class docstrings).
3. `GameManager` wiring as above, with injectable picker defaulting to
   `RandomStrategy`.
4. `MultiplicationExerciseNum` as the first adopter:
   - universe = all `(a, b)` pairs, `2 <= a, b <= max_number`
   - `generate_question(item)` builds the question from the item; option
     generation (±1,2,3,5 distractors) stays as-is.
5. Tests: universe contents, generate_question(item) determinism,
   GameManager passes picker selection through, legacy exercises unaffected.

**Behavior with STEP 1 must be equivalent to today** (uniform random), so
this is a pure structural refactor that is easy to review.

## Step 2 — RoundRobinStrategy (DONE)

- `RoundRobinStrategy` in `core/picker.py`: shuffles the universe into a
  queue keyed by an order-independent signature of item keys; pops one item
  per pick; reshuffles when the queue empties. Different exercises keep
  independent queues, so interleaving exercises does not reset progress.
- **Made the default**: `GameManager` now defaults to `RoundRobinStrategy`
  (inject `RandomStrategy` explicitly to get old behavior).
- Tests: no repeats within a full cycle, shuffled (not fixed) order,
  independent queues per universe, GameManager default verified.

## Step 2.5 — Alphabet exercise adopts the picker (DONE)

`RussianLetterListeningExercise` now declares its universe
(`('letter', letter_id)` for all 33 letters) and accepts the picked item in
`generate_question(item)` (legacy random path kept when item is None).
Result: every letter is asked exactly once per cycle before any repeats.
Tests: universe size/uniqueness, item-driven generation, legacy fallback.

## Future steps (NOT in this task, for review & approval)

- **Step 3 — `AdaptiveStrategy`**: in-session history of correct/incorrect
  per `QuestionItem`; weight pick probability toward recently-missed items,
  blended with randomness (e.g. 50% weighted / 50% uniform).
- **Step 4 (optional) — strategy configuration**: per-exercise-type mapping,
  e.g. multiplication -> RoundRobin, alphabet -> Adaptive, chosen at startup
  or via CLI flag.

## Out of scope (explicitly)

- Exercise-level selection randomness (which exercise comes next) — stays
  `random.choice` in GameManager for now; could become a strategy later.
- Cross-session history (log-file-based) — agreed to keep in-memory only.
- Changes to any other exercise (fraction comparison, number line, etc.).

## Files touched (Step 1)

| File | Change |
|------|--------|
| `core/picker.py` | NEW — QuestionItem, PickerStrategy, RandomStrategy |
| `core/exercise.py` | add optional `get_question_universe()` |
| `core/game_manager.py` | picker wiring in `next_question()` |
| `exercises/multiplication_exercise_num.py` | declare universe; accept item |
| `tests/test_picker.py` | NEW — focused tests for step 1 |
