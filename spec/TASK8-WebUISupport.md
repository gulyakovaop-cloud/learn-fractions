# TASK 8: Web UI Support

## Objective

Enable a browser-based UI for the learning games (math exercises and the
Task7 Russian alphabet games) without rewriting exercise content or learning
rules. This task defines the decoupling boundaries that make a web frontend
possible, then demonstrates one alternate adapter pair end-to-end.

Depends on: TASK 7 v2 (Russian alphabet games) being implemented, because the
health bar, audio, and feedback effects add the coupling this task removes.

## Current Coupling (as of v2)

The desktop game is Pygame-bound in three places:

1. **Exercise classes** use `pygame.Rect` for layout/hit-testing,
   `pygame.mouse.get_pos()` for hover effects, and `pygame.draw` for
   rendering. Every exercise subclass assumes a `pygame.Surface` screen and
   a `fonts` dict of `pygame.font.Font` objects.
2. **GameManager** owns the event loop, Pygame event dispatch, button
   hit-testing, health rendering, and feedback sound playback via
   `pygame.mixer`.
3. **Entry point** (`learn_pygame_solid.py`) wires Pygame init, the clock,
   and `pygame.display.flip()` directly.

The learning *content* is already decoupled: alphabet data, question
generation math, validation rules, and progress logging are plain Python
with no UI dependencies. The coupling is confined to presentation, input,
and the event loop — which is exactly what a web UI needs to replace.

## Decoupling Strategy: Platform Boundary, Not Enterprise Abstraction

Do **not** introduce a full renderer/input/storage interface hierarchy
everywhere. The pragmatic boundary is a thin **platform contract** that the
Pygame implementation and a web implementation both satisfy:

```
core/
├── platform/
│   ├── __init__.py
│   ├── context.py        # PlatformContext: screen/sound/time services
│   └── pygame_platform.py  # Desktop implementation
├── adapters/
│   └── web/              # Web implementation (Phase 2)
```

### PlatformContext (the seam)

A small service object handed to the game/session layer, exposing only what
the game needs — not a mirror of Pygame:

```python
class PlatformContext(ABC):
    # Rendering primitives the exercises actually use:
    #   draw_rect, draw_circle, draw_line, draw_text, blit, fill
    # Input:
    #   mouse position polling, click/keyboard event stream
    # Timing:
    #   delta time per frame
    # Audio (fire-and-forget):
    #   play_effect(name)  — success/error sounds
    #   load_clip(path) / play_clip(clip_id) — letter-name audio
    # Assets:
    #   list_files(directory) — for the {stem}_{variant} convention
```

Rules:

- The context exposes **intent-level services**, not Pygame types. Exercises
  must not receive `pygame.Surface` or `pygame.Rect` across the boundary —
  layout is expressed as plain tuples/dicts that each platform renders.
- One implementation per platform: `PygamePlatform` (desktop, shipped now in
  spirit — extracted during this task) and `WebPlatform` (Phase 2).
- Health bar, endgame screens, and feedback effects live in the shared game
  layer and call context services; they are written once and work on both
  platforms.

### Exercise refactoring scope

Exercises change in a bounded way:

- Replace `pygame.Rect` with plain layout tuples produced by a shared layout
  helper (e.g. `option_rects()` returns `(x, y, w, h)` tuples).
- Replace direct `pygame.draw` calls with context drawing primitives.
- Keep `generate_question()`, `validate_guess()`, and all content/data
  modules **untouched** — they are already platform-free.

The existing `hasattr`-based input dispatch may be cleaned up to a standard
`handle_input(event)` on `Exercise` as part of this work, since the web
adapter will emit a normalized event object anyway.

## Phased Implementation

### Phase 1: Extract the platform boundary (desktop stays Pygame)

- Define `PlatformContext` and `PygamePlatform`.
- Move event-loop concerns (clock, display flip, event pump) behind the
  context.
- Refactor exercises to use context primitives and tuple-based layout.
- Move audio playback (effects + letter clips) behind the context.
- Tests: existing exercise tests pass unchanged; a fake context proves
  exercises contain no direct Pygame imports.

Acceptance: the desktop game runs identically, but no exercise module imports
`pygame` except through the platform layer.

### Phase 2: Web adapter (demonstration)

- Implement `WebPlatform` against a minimal browser frontend (e.g. a small
  HTML/JS canvas + Web Audio page; a Python-to-browser bridge such as
  pywebview or a local server is acceptable — choose the simplest option and
  record the decision).
- Port the Russian listening exercise and the health bar first (they exercise
  audio, images, and the health system — the hardest cases).
- Accept a microphone-free scope: listening and clicking work in-browser.

Acceptance: the letter-listening game is playable in a browser with real
audio and the health bar, with zero changes to exercise content or learning
rules.

### Phase 3: Parity and documentation

- Remaining exercises ported or explicitly deferred with rationale.
- Document the platform contract for future adapters (touch, CLI, testing
  harness).

## What Must NOT Change

- Exercise content modules (`russian_alphabet_data.py`, future
  `*_data.py`) — platform-free by design.
- `ProgressLogger` format and file layout.
- Learning rules: health deltas, endgame transitions, feedback semantics.
- The `data/` folder layout and file naming convention — the web platform
  serves these assets over HTTP; the `{stem}_{variant}` resolution logic is
  shared, not reimplemented.

## Testing

- Phase 1: exercise tests run against a fake `PlatformContext` with no
  Pygame initialization (proves the decoupling).
- Phase 2: web adapter smoke test (page loads, exercise renders, click
  resolves to a guess) — automation choice recorded as an open decision.
- Existing desktop tests must pass throughout.

## Open Decisions

- Browser bridge technology (pywebview vs. local HTTP server vs. other) —
  decide in Phase 2 with a spike.
- How audio assets are served to the browser (static file serving vs.
  base64 inlining).
- Whether the web frontend is a static page or a small SPA.
- Font strategy: bundling a Cyrillic webfont vs. system fonts.