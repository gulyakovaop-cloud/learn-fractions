    # Learn Fractions

    

    An interactive educational tool to help learn fractions and decimals by estimating their positions on a number line.

    ## Intended Goal

    The goal of this project is to provide an engaging way to practice understanding fractions and decimals. Users are presented with a number line and asked to click where they think a given fraction or decimal falls. The tool provides immediate visual feedback, tracks thinking time and accuracy, and logs progress data for analysis over time. This helps build intuition for numerical values between 0 and 1.

    ## Features

    - **Interactive Number Line**: Displays a number line from 0 to 1 with ticks every 0.1 for precise estimation.
    - **Random Questions**: Generates random fractions (e.g., 1/4, 3/5) or decimals (e.g., 0.25, 0.67) for variety.
    - **Visual Feedback**: After clicking, shows your guess (blue dot) and the correct answer (red dot) with a legend.
    - **Progress Logging**: Records each attempt with:
      - Timestamp
      - Thinking time (seconds)
      - Distance from correct answer
      - Question (fraction/decimal string)
      - Correct answer (numerical value)
      - Full question text
    - **Multiple Rounds**: "Next Question" button to continue practicing without restarting.
    - **Console Output**: Prints guess, correct value, thinking time, and distance to the terminal.

    ## Development Environment Setup

    ### Virtual Environment Setup
    It is highly recommended to use a virtual environment to manage dependencies. This project includes a `.venv` directory.

    **Activate the virtual environment before running the game or tests:**

    On Windows:
    ```bash
    .venv\Scripts\activate
    ```

    On macOS/Linux:
    ```bash
    source .venv/bin/activate
    ```

    **To deactivate the virtual environment:**
    ```bash
    deactivate
    ```

    ### Installing Dependencies
    After activating the virtual environment, install required packages:
    ```bash
    pip install -r requirements.txt
    ```

    ## How to Run

    ### Matplotlib Version
    1. **Activate the virtual environment** (see above)
    2. Ensure Python and required libraries are installed (matplotlib, tkinter).
    3. Run the script:
    ```bash
    python learn_fractions.py
    ```
    4. The plot window will appear with a question.
    5. Click on the number line to make your guess.
    6. Review the feedback and click "Next Question" to continue.
    7. Close the window when done.

    ### Pygame Version
    1. **Activate the virtual environment** (see above)
    2. Ensure Python and required libraries are installed (pygame).
    3. Run the script:
    ```bash
    python learn_fractions_pygame.py
    ```
    4. The Pygame window will appear with a question.
    5. Click on the number line to make your guess.
    6. Review the feedback and click "Next Question" to continue.
    7. Close the window when done.

    ### SOLID Refactored Edition
    This is the main Pygame version with improved architecture:

    1. **Activate the virtual environment** (see above)
    2. Run the script:
    ```bash
    python learn_pygame_solid.py
    ```
    3. The game window will appear with various fraction exercises.
    4. Follow on-screen instructions for each exercise type.
    5. Click "Next" button to proceed to the next question.

    ## Running Tests
    1. **Activate the virtual environment** (see above)
    2. Run specific test files:
    ```bash
    python tests/test_double_number_line.py
    ```

    ## Requirements

    - Python 3.8 or higher
    - matplotlib (for original version)
    - tkinter (usually included with Python, for original version)
    - pygame (for Pygame version)

    All dependencies are listed in `requirements.txt`.

    ## Data Logging

    All attempts are logged to `progress.log` (matplotlib version) or `progress_pygame.log` (Pygame version) in CSV-like format. Analyze this file to track improvement in speed and accuracy over time.

    Example log entry:
    ```
    2026-01-24T13:52:02.131224, 3.30, 0.007, 1/4, 0.25, Click where you think 1/4 is
    ```

    ## Future Enhancements

    - Scoring system
    - Difficulty levels
    - Statistics dashboard
    - Export progress reports
## Task 7: Russian Alphabet Exercises (Phase 1)

### Overview

Added Russian alphabet recognition exercises with a health/progress system and audio-based learning.

### Features

- **Russian Letter Listening Exercise**: Learner hears a Russian letter name and identifies it from 4 visual options
- **Health/Progress System**: Session-level progress bar (starts at 50%, +10% correct, -10% incorrect)
- **Endgame Screens**: "Level Complete!" at 100%, "Try Again!" at 0% with review hints
- **Audio Integration**: Plays letter-name recordings (placeholder tones included for testing)
- **Visual Feedback**: Colorblind-safe progress bar with numeric percentage label

### Data Requirements

The exercise requires audio files for all 33 Russian letters:

```
data/
├── effects/
│   ├── correct.wav          # Success sound effect
│   └── incorrect.wav        # Error sound effect
└── exercises/
    └── russian_listening/
        └── audio/
            ├── letter_a_1.wav    # At least one file per letter
            ├── letter_b_1.wav
            └── ...               # 33 files total
```

**File naming convention**: `letter_{letter_id}_{variant}.wav`
- Letter IDs: `a`, `b`, `v`, `g`, `d`, `e`, `zh`, `z`, `i`, `invest`, `k`, `l`, `m`, `n`, `o`, `p`, `r`, `s`, `t`, `u`, `f`, `kh`, `ts`, `ch`, `sh`, `shch`, `hard`, `y`, `soft`, `e_ery`, `yu`, `ya`, `yo`
- Variants: `_1`, `_2`, `_female`, `_male`, etc.

See `data/README.md` for detailed requirements.

### Generating Placeholder Audio

For testing without real recordings:

```bash
python generate_placeholder_audio.py
```

This generates simple sine wave tones for each letter. Replace these with real recordings or TTS-generated audio for production use.

### Running the Game

```bash
# Activate virtual environment
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate     # Windows

# Run the game
python learn_pygame_solid.py
```

The Russian listening exercise is included in the exercise list. Toggle it by commenting/uncommenting in `learn_pygame_solid.py`.

### Architecture Notes

**Platform Abstraction (Task 8 groundwork)**:
- `core/platform/context.py`: Abstract `PlatformContext` interface for platform services
- `core/platform/pygame_platform.py`: Pygame implementation (desktop)
- Enables future web UI support without rewriting exercise content

**Exercise Design**:
- Tuple-based layout (x, y, w, h) instead of pygame.Rect for cross-platform compatibility
- Content separated into data modules (`exercises/russian_alphabet_data.py`)
- Exercise logic independent of rendering details

**Health System**:
- Owned by `GameManager`, not exercises
- Exercise-agnostic: reacts to `validate_guess()` results only
- Ends sessions at 0% or 100% with gentle framing ("Try again!" / "Level complete!")

### Testing

```bash
# Run all tests
python -m unittest discover tests

# Run specific test suites
python -m unittest tests.test_russian_alphabet -v
python -m unittest tests.test_health_system -v
python tests/test_double_number_line.py
```

### Future Phases

- **Phase 2**: Gamified feedback polish (sounds, animations, flash effects)
- **Phase 3**: Sequence modes (ordered, random, hard letters)
- **Phase 4**: Russian-to-English sound matching
- **Phase 5**: Picture matching and short-word reading
- **Task 8**: Web UI support via platform abstraction layer
