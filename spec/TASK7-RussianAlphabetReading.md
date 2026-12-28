# TASK 7 (v2): Russian Alphabet Games — Simplified

## Objective

Add Russian-alphabet exercises that reuse the existing exercise architecture
(`Exercise` + `GameManager`) with the smallest possible refactor. The first
level is a listening game: the learner hears a Russian letter name and picks
the matching letter from 4 options. Speaking with a microphone is deferred to
later phases.

This revision replaces the original speech-first plan; speaking exercises
with a microphone are moved to "Later phases" at the end of this document.

## Design Decisions (agreed)

- **No retries in v2.** Each item is answered once; a wrong answer immediately
  shows feedback, then "Next". This keeps every Task7 exercise a plain
  `Exercise` subclass — no multi-attempt `Activity` state machine.
- **No microphone in v2 early stages.** The learner listens; the computer speaks. Speech
  evaluation  move to a later task (see "Later phases").
- **Health bar.** A session-level health gauge on the right side of the
  screen, owned by `GameManager`, not by exercises.
- **Gamified feedback.** Short sounds and visual flashes for correct/incorrect
  answers, played from `GameManager`.

## Exercise: Russian Letter Listening (4 options)

For one item:

1. Play the Russian letter name (recorded clip preferred; TTS as fallback).
   **Audio is the only stimulus** — the learner is pre-reading, so showing the
   name in Russian text would defeat the exercise.
2. Show 4 candidate **letters** as clickable options (distractors chosen from
   visually similar Cyrillic glyphs where they exist, e.g. И/Ш, Р/Д). The
   options display the letters themselves; the learner recognizes the sound,
   not the written name.
3. Learner clicks one option (or presses 1–4 / A–D).
4. Correct → health up, short success sound, positive flash.
   Incorrect → health down, short error sound, show the correct answer.
5. "Next" advances to a new letter.

A replay button to hear the letter name again is allowed (does not affect
health).

### Audio source

- Preferred: curated recorded clips of the 33 letter names (one file per
  letter).
- Fallback: Qwen3-TTS or any local TTS, injected via a small provider object.
- Audio assets must ship with the repo or be generated deterministically;
  no runtime network dependency for the desktop game.
- **Fail fast:** if audio initialization fails (no sound card/mixer) or a
  required asset file is missing, the game crashes with a clear error message
  at startup or at first use. No fallback paths, no silent skipping — v2
  assumes a working audio setup.

## Health Bar

Session state owned by `GameManager`:

- Starts at 50%.
- Correct answer: +10% (clamped to 100%).
- Incorrect answer: −10% (clamped to 0%).
- Rendered as a vertical bar on the right side, green fill, with a numeric
  percentage label (never color-only).
- Reached 100% → "Level complete!" screen; player presses Next or Exit to
  start/restart a session.
- Reached 0% → "Try again!" screen; same restart behavior.

### Endgame framing (learning-first)

Use the gentle framing: **"Level complete!"** and **"Try again!"** — no
winner/loser wording. For a Grade 3 learner:

- Both endings present the same restart affordance, so a loss feels like a
  round, not a failure.
- The bar is labeled "Progress" (not "Health" or "Lives"), which reads as
  momentum rather than punishment.
- On "Try again!", show the letters answered incorrectly this session (up to
  5) as a "review these" hint, reinforcing learning instead of shame.

## Data Folder Layout

Binary assets live under a top-level `data/` folder, split by scope:

```
data/
├── effects/                          # Global level: shared by all exercises
│   ├── correct.wav                   # Success sound (~200–400 ms)
│   └── incorrect.wav                 # Error sound
└── exercises/
    └── russian_listening/            # Exercise level: owned by one exercise
        ├── audio/                    # Letter-name recordings ({stem}_{variant}.wav)
        │   ├── letter_a_1.wav        # See "Exercise File Naming Convention" below
        │   └── ...                   # At least one file per letter
        └── pictures/                 # Phase 5: picture-matching images
            └── letter_zh_1.png
```

Rules:

- **Global level** (`data/effects/`): assets used across exercises
  (health-bar feedback sounds). Used by `GameManager`, not by exercises.
- **Exercise level** (`data/exercises/<exercise>/`): assets owned by a single
  exercise.
- Structured content (alphabet inventory, sound-matching pairs, curated
  associations) stays in Python data modules (`exercises/*_data.py`), not in
  `data/` — it carries invariants validated by tests.
- Fail-fast startup check: required folders and files exist, with clear error
  messages naming the missing asset.

### Exercise File Naming Convention

Exercise-level assets follow a `{stem}_{variant}.{ext}` format, where
`{stem}` identifies the learning item (usually the letter) and `{variant}`
distinguishes multiple files for the same item:

```
data/exercises/russian_listening/
├── audio/
│   ├── letter_a_1.wav          # Recording variation 1 of letter А
│   ├── letter_a_2.wav          # Recording variation 2 (different speaker)
│   ├── letter_a_female.wav     # Named variant (e.g. female voice)
│   ├── letter_a_male.wav       # Named variant (e.g. male voice)
│   └── letter_b_1.wav
└── pictures/
    ├── letter_zh_1.png         # Picture variation 1 for letter Ж
    ├── letter_zh_2.png         # Picture variation 2 (different image)
    └── letter_zh_bright.png    # Named variant (e.g. bright style)
```

Rules for `{variant}`:

- Numeric variants (`_1`, `_2`, …): interchangeable alternatives; the exercise
  may pick randomly or cycle through them.
- Named variants (`_female`, `_male`, `_bright`, …): meaningful differences
  referenced explicitly by the data module.
- The suffix after the last underscore is always the variant; the stem before
  it is always the learning item ID.
- `{ext}` is `wav` for audio, `png`/`jpg` for pictures.

How the exercise resolves variants:

- The Python data module (`russian_alphabet_data.py`) holds the canonical
  list per letter (e.g. `letter_id="a"`), optionally with an explicit variant
  preference.
- If a letter has multiple files, the exercise selects one at random (or via
  the data module's preference) when generating a question — so repeating the
  same letter can use a different recording or picture, keeping practice
  fresh.
- The fail-fast startup check validates that **at least one** file exists per
  letter (globs `{stem}_*.{ext}`), and reports which letters have no assets.

This convention applies to all future exercise folders under
`data/exercises/` (e.g. `data/exercises/russian_word_reading/` for Phase 5
word pictures), so the convention is documented here once and reused.

## Gamified Feedback

- Short success/error sounds (`data/effects/`, ~200–400 ms) via
  `pygame.mixer`, played by `GameManager` — exercises stay audio-free.
- Correct: green flash on the option + rising bar animation.
- Incorrect: brief red border flash on the option + falling bar animation.
- Effect sounds must be distinct from letter-name audio (no overlap).
- Per the fail-fast rule: missing sound files or a broken mixer raise a clear
  error instead of being skipped.

## Architecture Impact (the only refactor needed)

`GameManager` gains:

1. Health state (`health: float`, update on answer, reset on session start).
2. Endgame screens (complete / try-again) and restart handling.
3. Feedback sound/effect playback.

Exercises (`RussianLetterListeningExercise` and any later Task7 exercise) are
plain `Exercise` subclasses:

- `generate_question()` → new letter + 4 options
- `validate_guess()` → correctness
- `handle_click()` / `handle_input()` → option selection
- `render_question()` / `render_feedback()` → letter display and feedback

No `Activity` abstraction, no input port, no speech ports, no changes to
`hasattr`-based dispatch. The optional `Activity` support added in the
activity-branch stays out of this branch.

## Progress Logging

Reuse the existing `ProgressLogger` format:

- `exercise_type` = `russian_letter_listening`
- `question` = letter identity (e.g. `А/а (а)`)
- `correct` / `guess` = option text
- numeric distance/accuracy per existing semantics

No raw audio is ever recorded.

## Visual and Accessibility Requirements

- Russian content: dark blue. English instruction text: dark orange.
  Always include a language label ("Russian", "English"); color is not the
  only distinction.
- Health bar: fill height + numeric label; colorblind-safe (green fill with
  percentage text).
- Option highlight for the correct answer must differ from the Russian/
  English content colors.
- Ensure the bundled font renders all 33 uppercase and lowercase Cyrillic
  letters (verify during Phase 1).

## Phased Implementation

### Phase 1: Alphabet data + audio + listening exercise

- Record or source the 33 letter-name clips into
  `data/exercises/russian_listening/audio/` using the file naming convention
  (`letter_a_1.wav`, one or more per letter; TTS is an injectable alternative
  if recording is not available).
- Add `data/effects/` with the success/error sound files.
- Add `exercises/russian_alphabet_data.py`: 33 letters with uppercase,
  lowercase, and Russian letter name.
- Add `RussianLetterListeningExercise`: plays the recorded letter name, shows
  4 letter options. Replay button included.
- Add `GameManager` health handling (health updates, endgame screens,
  restart).
- Tests: alphabet inventory (33 unique letters), case pairing, option
  generation includes the correct answer, health clamping and endgame
  transitions; provider selection tested with a fake provider.

Acceptance: learner hears a real recorded letter name and identifies the
matching letter in the running game. Fail fast with a clear error if audio or
assets are unavailable.

### Phase 2: Gamified feedback polish

- Success/error sounds, bar animations, flash effects.
- "Review these" hint on the try-again screen.
- Tests: health-driven effect selection (pure logic).

Acceptance: session feels interactive; effects never interfere with the
exercise loop.

## Exercise Roadmap (after Phase 2)

These exercises are out of the initial implementation but are part of the
Task7 curriculum. The Phase 1–2 design must account for them (see
"Forward-Compatible Design Constraints"), so adding them later does not
require reworking `GameManager`, the health system, or the exercise base
contract.

### Phase 3: Sequence modes for the listening exercise

The original plan defined three modes; v2 keeps them all as plain
`Exercise` subclasses (no retries, so no state machine is needed):

- **Ordered**: practice letters А→Я in order (one item per "Next").
- **Random**: shuffled set with no repeats until the set is exhausted.
- **Hard letters**: caller-provided list of letters to practice; invalid or
  empty configuration raises a clear error. Initially provided manually;
  history-derived selection comes later.

Each mode is a constructor parameter or subclass of the listening exercise —
the health bar, feedback, and logging work unchanged.

### Phase 4: Russian-to-English sound matching

- Show a Russian letter next to an English word whose sound matches (e.g.
  Р / "red"); emphasize the relevant English letter.
- Only reviewed, curated mappings — no automatic one-to-one assumption
  between Cyrillic and Latin sounds.
- Uses the dark-blue Russian / dark-orange English palette with explicit
  language labels; visually similar glyphs (P/R, S/5, H/N) stay
  distinguishable by layout and labels.
- Stimulus stays audio-based where the letter is the target; English word
  text is readable by the learner.

### Phase 5: Picture matching and short-word reading

- **Picture matching**: a Russian letter paired with a picture of a Russian
  word starting with that letter (e.g. Ж → жук). Pictures and word examples
  live in curated data, separate from exercise logic.
- **Short-word reading**: a 4–5 letter Russian word with the target letter
  highlighted; the learner finds/highlights it. Requires the target letter to
  be locatable without confusing it with feedback colors.
- Both reuse the health bar, feedback effects, and progress logging.

## Forward-Compatible Design Constraints (from the roadmap)

Phase 1–2 implementation must respect these so future exercises slot in:

1. **Exercise selection is data-driven**: the exercise list in
   `learn_pygame_solid.py` already composes instances; health and feedback
   must work for any `Exercise` in the list, not just the listening one.
2. **Health is exercise-agnostic**: `GameManager` reacts to
   `validate_guess()` results only — no Task7-specific logic in the health
   code path.
3. **Content stays in data modules**: alphabet, word lists, picture
   mappings, and sound-matching pairs live in `exercises/*_data.py` style
   modules, never hard-coded inside exercise classes.
4. **Sequence modes are constructor parameters**: ordered/random/hard-letter
   behavior must be expressible without subclassing the whole exercise
   hierarchy.
5. **Logging uses `get_type()`**: every future exercise gets its own
   `exercise_type` string so history can later feed hard-letter selection.

### Phase 6: MissingLetter (next slot after Phase 5)

Recall-the-alphabet exercise built on windows of the ordered letter list.

**Mechanics:**

- Keep the ordered list of the 33 correct Russian letters (А→Я) from
  `russian_alphabet_data.py`.
- Pick a **sliding window** of 5 consecutive letters: a starting index
  chooses the window (e.g. start at 1 → letters 1–5, start at 2 → letters
  2–6, start at 3 → letters 3–7, ...).
- Show the 5 letters in order with exactly one letter removed; the learner
  answers which letter is missing.
- Answer options: 1 correct (the missing letter) + 3 distractor letters
  chosen from outside the current 5-letter window.

**Question universe:**

- The question universe is **just the list of letters** (the picker
  framework picks a letter, not a window). The window is only a temporary
  presentation detail generated for that letter and is not part of the
  universe.
- After a correct answer, move on to a different letter — in whichever
  window it happens to appear.
- If the answer is wrong, the same letter is asked again, but with a
  freshly generated, different window (slightly shifted left or right), so
  the learner practices the letter rather than memorizing one layout.

**Design notes:**

- Follows the existing forward-compatible constraints: the window/picker
  logic lives in a data/helper module, not hard-coded in the exercise
  class; `get_type()` returns its own `exercise_type` string so history can
  later drive letter selection; health bar, feedback, and logging are
  reused unchanged.
- Window generation must tolerate letters near the alphabet edges (first/
  last positions) by clamping or wrapping the window start so all 5 slots
  are always filled.

## Later Phases (beyond the roadmap)

- **Speaking exercises with microphone** (original Task7 Phase 2): countdown,
  capture, evaluation port, async work — designed with the ports described in
  the original document, but no retry limit; one attempt per item. This is
  the first feature that may require lifecycle work beyond a plain `Exercise`.
- **History-derived hard letters** from progress data (depends on constraint
  5 above).
- **Letter-sound exercises** distinct from letter names (context-sensitive
  Russian consonant sounds must be curated).
- **Web-ready adapter boundary** (original Phase 8): alternate browser audio
  adapters, only if a web interface becomes a real requirement.

## Testing

- Unit-test alphabet data and option generation without Pygame services.
- Unit-test health clamping, endgame transitions, and restart with a fake
  exercise.
- Run existing tests (`tests/test_double_number_line.py`,
  `tests/test_activity_port.py` if present on this branch) to verify math
  exercises still pass.

## Open Decisions

- Source and licensing of the 33 recorded letter-name clips.
- Whether health deltas differ per difficulty (letter vs. similar-glyph sets).
- Curation process and review criteria for sound-matching pairs (Phase 4)
  and picture/word associations (Phase 5).