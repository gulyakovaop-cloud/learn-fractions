# TASK 7: Russian Alphabet Reading Exercises

## Objective

Add a set of Russian-reading exercises for a Grade 3 learner whose current
instruction language is English. Begin with recognizing and saying Russian
letter names. Build the feature in small, testable phases while keeping the
learning logic independent of Pygame, microphone hardware, and model vendors so
that a web interface can be added later.

This document is an implementation task specification. Complete the phases in
order; keep each phase usable and tested before moving on.

## Learner and Teaching Decisions

- The initial curriculum covers all 33 Russian letters. Show each uppercase
  letter together with its lowercase form; they are one learning item, not two.
- Teach letter names first. Letter sounds are a separate exercise class that
  can be enabled or disabled independently; a learner can choose either class
  during practice.
- Keep child-facing instructions in simple English. Russian letters and words
  are Russian-language content.
- Russian content always uses dark blue and English content always uses dark
  orange. Also label the language; color must not be the only distinction.
- After each incorrect or unclear answer, play a correct pronunciation and allow another
  attempt. Move on after a correct answer, or after three incorrect or unclear attempts;
  in the latter case mark the letter for later practice.
- Unclear or absent speech counts as an incorrect attempt. A microphone,
  model-service, or playback failure is a system error, not a learner mistake.
- Do not retain audio recordings. Record attempt metadata and recognized text
  only.

## Exercise Modes

The name-speaking and sound-speaking exercise classes support these modes independently:

1. **Ordered**: practice the alphabet from first to last.
2. **Random**: practice a shuffled set without repeating a letter until the
   current set has been seen.
3. **Hard letters**: practice a caller-provided list of letters. Validate the
   list and report invalid or empty configuration clearly.

Each class can be enabled or disabled independently. The hard-letter list is explicitly provided in the initial implementation.
Deriving it automatically from progress is a later enhancement.

## Speech Interaction

For each letter, apply this flow to both name-speaking and sound-speaking exercise classes:

1. Show its uppercase and lowercase forms and a simple English instruction,
   such as “Say the letter name” or “Say the letter sound.”
2. Start a visible `3–2–1` countdown, then begin microphone capture
   automatically.
3. Show a left-to-right progress bar while recording, with a maximum duration
   of 10 seconds. Stop automatically at the limit.
4. Send the captured audio to the speech evaluator and present one of three
   outcomes: **correct**, **incorrect**, or **unclear**. Include recognized
   text and confidence when the provider supplies them.
5. For incorrect or unclear speech, play the correct pronunciation and retry.
   Incorrect or unclear results count toward the three-attempt limit.
6. On the third unsuccessful attempt, show/play the answer, record that the
   letter needs practice, and continue. On a correct answer, continue
   immediately.

Do not block the Pygame event loop while recording, playing audio, or waiting
for a model response. Show clear checking/error states. A service or device
failure must be surfaced to the learner/operator and must not consume an
answer attempt.

## Architecture and Dependency Injection

Use SOLID principles and dependency injection. Keep the exercise/use-case and
Russian alphabet data independent of Pygame, OpenAI-compatible clients,
microphone libraries, and TTS libraries. Define small typed ports/interfaces
for the dependencies needed by the use case:

- **Audio capture**: start/complete capture with a maximum duration and return
  an in-memory audio value; do not persist the recording.
- **Speech evaluation**: accept audio plus the target letter/name and return a
  validated result (`correct`, `incorrect`, or `unclear`), recognized text,
  and optional confidence.
- **Pronunciation audio**: provide a pronunciation for a target letter/name.
- **Audio playback**: play the returned audio without coupling the use case to
  a particular UI or sound library.
- **Progress storage**: record attempts and query the history needed for later
  hard-letter selection.

Use Pygame-specific adapters for the first desktop implementation. Keep the
ports usable by future browser microphone, playback, and UI adapters. The web
interface itself is out of scope for this task.

Use asynchronous/background work or an equivalent non-blocking mechanism for
long-running capture, playback, and model calls. Define result/error types
explicitly; do not convert provider failures into incorrect answers or hide
them behind success-shaped fallbacks.

## Model and Pronunciation Providers

- Speech recognition/checking uses a locally running OpenAI-compatible API
  with Gemma 4 12B and audio input.
- Correct-pronunciation audio comes from curated recordings or Qwen3-TTS, selected through dependency injection.
- Keep endpoint, model identifiers, and provider configuration outside the
  exercise logic. Do not hard-code secrets.
- Validate the model response against the typed result contract before using
  it. Treat malformed responses and service failures as explicit system
  errors.
- Do not send audio to a hosted third party or save it to disk as part of this
  task.

## Progress Data

Record an attempt-level event with at least:

- timestamp;
- exercise and sequence mode;
- letter identity and displayed uppercase/lowercase forms;
- attempt number;
- result (`correct`, `incorrect`, `unclear`, or system error);
- recognized text and confidence when available;
- capture/evaluation duration when available.

Do not record raw audio. Keep this data separate from the existing numeric
math-attempt format unless the existing logger/reporting code is deliberately
extended to support text-valued answers without breaking its current format.
Progress storage must make it possible to build the hard-letter mode from
history in a later phase.

## Visual and Accessibility Requirements

- Use dark blue for Russian content and dark orange for English content,
  consistently across exercises.
- Include visible language labels wherever Russian and English appear together.
- Do not rely on color alone: retain labels and clear typographic hierarchy.
- Keep correctness/error feedback visually distinct from the language colors.
- Ensure the Cyrillic font renders all uppercase and lowercase Russian letters.
- The countdown and recording progress bar must be visually distinct and
  understandable without relying only on color.

## Phased Implementation

### Phase 1: Alphabet Data and Static Exercise

- Add a Russian alphabet data source containing all 33 letters, each with
  uppercase form, lowercase form, and its Russian letter name.
- Keep content data separate from rendering and model code.
- Implement an ordered letter-name exercise with a simple Pygame rendering
  path. No microphone or model call is required in this phase.
- Add focused tests for the alphabet inventory, case pairing, and ordered
  sequence.
- Establish the port/interface boundaries for future audio capture, evaluation,
  pronunciation, playback, and progress storage, even though Phase 1 does not
  implement them.

**Acceptance criteria**

- Every Russian letter appears exactly once in the 33-item ordered sequence.
- Each item displays the correct uppercase/lowercase pair and its target name.
- Russian content uses the Russian color; simple English instructions use the
  English color.

### Phase 2: Audio Ports and First Speaking Flow

- Define and inject the audio capture, speech evaluation, pronunciation, and
  playback ports.
- Implement the Pygame microphone adapter and local OpenAI-compatible Gemma
  adapter.
- Add the 3–2–1 countdown, 10-second maximum recording, visible recording-time progress bar,
  checking state, and three-way evaluation result.
- Keep capture and network/model work off the Pygame event loop.

**Acceptance criteria**

- The child can record a letter name and receive a validated evaluation result.
- The UI remains responsive during capture and model evaluation.
- System errors are visible and do not count as incorrect answers.
- No audio recording is written to disk.

### Phase 3: Feedback, Retry Limit, and Pronunciation

- Play a correct pronunciation after every incorrect or unclear answer.
- Support curated recorded clips and an injected Qwen3-TTS provider.
- Allow at most three incorrect/unclear attempts per letter.
- Continue after success; after three unsuccessful attempts, mark the letter
  for later practice and continue.
- Add structured attempt logging.

**Acceptance criteria**

- Correct answers advance immediately.
- Wrong/unclear answers play the expected pronunciation and allow another try.
- The third unsuccessful attempt advances without losing the practice-needed
  outcome.
- Provider failures are not logged as learner mistakes.

### Phase 4: Sequence Modes and Hard-Letter History

- Add random practice without repeats within a cycle.
- Add hard-letter practice from a validated caller-provided list.
- Use progress data to support a later history-derived hard-letter selector.
- Make exercise availability configurable so name and sound classes can be
  enabled or disabled independently.

**Acceptance criteria**

- Ordered, random, and explicit hard-letter modes are deterministic under
  injected randomness and testable without Pygame or model services.
- Invalid hard-letter configuration produces a clear error.
- Turning one exercise class off does not disable the others.

### Phase 5: Separate Letter-Sound Exercise

- Add a distinct speaking exercise for letter sounds; do not ask the learner
  to provide both a letter name and sound in a single response.
- Support ordered, random, and hard-letter modes independently of the name-speaking class.
- Keep it independently configurable and reuse the audio, pronunciation, and
  progress ports.
- Curate and review sound prompts, including context-sensitive Russian
  consonant sounds.

**Acceptance criteria**

- Letter-name and letter-sound tasks have distinct prompts and expected
  answers.
- Each exercise can be enabled or disabled independently.

### Phase 6: Picture and Word Recognition Exercises

- Add a picture-matching exercise: show a Russian letter and choose the matching picture/word.
- Add a short Russian-word reading exercise: show a short Russian word (about 4–5 letters) with the target letter
  highlighted and ask the learner to read it aloud.
- Keep pictures and word examples in data, separate from exercise logic.

**Acceptance criteria**

- Picture items have a reviewed Russian word/picture association.
- The target letter is easy to locate without confusing it with feedback
  colors.

### Phase 7: Russian-to-English Sound Matching

- Show a Russian letter alongside an English word with a curated matching
  sound; emphasize the relevant English letter.
- Use the agreed dark-blue Russian / dark-orange English palette and explicit
  language labels.
- Do not assume a one-to-one correspondence between Russian and English
  sounds; include only reviewed mappings.

**Acceptance criteria**

- Every displayed pair has an explicitly defined, reviewed sound relationship.
- Visually similar Cyrillic and Latin glyphs remain distinguishable by language
  labels, color, and layout.

### Phase 8: Web-Ready Adapter Boundary

- Demonstrate that the exercise/use-case can use alternate browser audio
  capture and playback adapters without changes to Russian letter data or
  learning rules.
- A full web UI is not required in this task.

**Acceptance criteria**

- Core exercise logic has no direct dependency on Pygame or a specific
  microphone/model/TTS package.
- Provider and platform adapters can be replaced through dependency injection.

## Additional Ideas (Not in Initial Implementation)

- Automatically derive hard letters from progress history instead of only using
  a caller-provided list.
- Extend the progress reporter to visualize alphabet learning outcomes.

## Testing

- Unit-test alphabet data, sequence modes, response handling, retry limits,
  and progress event construction without microphone, network, Pygame, or model
  dependencies.
- Use fake injected ports for integration tests of countdown/record/check/
  feedback state transitions.
- Test correct, incorrect, unclear, malformed model output, microphone failure,
  and model-service failure paths.
- Run existing tests to verify that math exercises and reports continue to
  behave as before.

## Open Decisions for Implementation

- Exact OpenAI-compatible endpoint and audio request/response format.
- The reviewed canonical Russian letter-name and sound content, including
  accepted pronunciation variants.
- Which recorded pronunciation assets are available and their licensing/source.
- The precise threshold or policy for interpreting model confidence; the
  evaluator must return the three-way result and confidence where available.
- How history-derived hard letters are selected (for example, minimum attempt
  count and success-rate threshold).
- Which letter should be shown first in ordered mode.
- Exact dark-blue and dark-orange RGB or hex color values.
- What happens when a learner repeats the same letter incorrectly in the same
  practice session.
- Whether the learner can cancel or repeat a recording before the 10-second
  maximum.
