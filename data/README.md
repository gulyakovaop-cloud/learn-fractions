# Data Assets for Learn Fractions

This directory contains audio and image assets used by the learning exercises.

## Structure

```
data/
├── effects/                          # Global effects (used by GameManager)
│   ├── correct.wav                   # Success sound (~200-400 ms)
│   └── incorrect.wav                 # Error sound
└── exercises/
    └── russian_listening/            # Russian letter listening exercise
        ├── audio/                    # Letter-name recordings
        │   ├── letter_a_1.wav        # Recording variation 1 of letter А
        │   ├── letter_a_2.wav        # Recording variation 2 (different speaker)
        │   └── ...                   # At least one file per letter (33 total)
        └── pictures/                 # Picture-matching images (Phase 5)
            └── letter_zh_1.png       # Picture variation 1 for letter Ж
```

## File Naming Convention

Exercise-level assets follow the `{stem}_{variant}.{ext}` format:

- `{stem}`: Learning item identifier (e.g., letter ID like `a`, `zh`, `ya`)
- `{variant}`: Numeric (`_1`, `_2`) or named (`_female`, `_male`, `_bright`) variant
- `{ext}`: `.wav` for audio, `.png`/`.jpg` for pictures

Examples:
- `letter_a_1.wav` - First recording of letter А
- `letter_a_female.wav` - Female voice recording of letter А
- `letter_zh_bright.png` - Bright style picture for letter Ж

## Asset Requirements

### Russian Listening Exercise (Phase 1)

**Required:** 33 letter-name audio files in `data/exercises/russian_listening/audio/`

Each of the 33 Russian letters must have at least one audio file. The file naming
uses the letter's `letter_id` from `exercises/russian_alphabet_data.py`:

- `letter_a_1.wav` (or `letter_a_2.wav`, `letter_a_female.wav`, etc.)
- `letter_b_1.wav`
- ...
- `letter_ya_1.wav`
- `letter_yo_1.wav`

**Minimum:** One file per letter (33 files total)
**Preferred:** 2-3 variations per letter for variety (66-99 files)

### Global Effects

**Required:** 2 sound files in `data/effects/`

- `correct.wav` - Success sound (200-400 ms, pleasant)
- `incorrect.wav` - Error sound (200-400 ms, distinct from correct)

## Audio Source

Options for sourcing letter-name recordings:

1. **Recorded clips** (preferred): Curated recordings of native speakers saying
   each letter name. Licensing must be verified.

2. **TTS-generated** (fallback): Use local TTS (e.g., Qwen3-TTS, espeak) to generate
   letter names. Must be deterministic and bundled with the repo.

3. **Public domain**: Source from educational resources with compatible licensing.

**Important:** No runtime network dependency. All assets must be bundled or
generated deterministically at build time.

## Fail-Fast Behavior

The game will crash with a clear error message at startup if:
- Required folders don't exist
- Required audio files are missing
- Audio mixer initialization fails (no sound card)
- Asset files are corrupted or unreadable

This ensures problems are caught immediately, not during gameplay.

## Adding New Exercise Assets

For future exercises (Task 7 Phases 3-5):

1. Create a new subdirectory: `data/exercises/<exercise_name>/`
2. Follow the same naming convention: `{stem}_{variant}.{ext}`
3. Add startup validation in the exercise or GameManager
4. Document requirements in this README

Example:
```
data/exercises/russian_word_reading/
├── audio/
│   ├── word_mama_1.wav
│   └── word_papa_1.wav
└── pictures/
    ├── word_mama_1.png
    └── word_papa_1.png
```
