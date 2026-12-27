"""Event Translation: platform input to Normalized Events.

Normalized Events are plain tuples, free of platform types, that exercises
can act on without knowing which physical key or pointer produced them:

- ("click", x, y)        - a pointer press at (x, y)
- ("select", n)          - n is a 1-based option index (1-4)
- ("confirm",)           - the learner wants to proceed

Everything else translates to None (silently ignored by callers).
"""

from typing import Any, Optional, Tuple

NormalizedEvent = Tuple

# Option keys fold into one select action: digits and letters both name
# the option index (A/D -> 1, B/E -> 2, ...).
_SELECT_KEYS = {
    '1': 1, '2': 2, '3': 3, '4': 4,
    'a': 1, 'b': 2, 'c': 3, 'd': 4,
}

_CONFIRM_KEYS = {'space', 'return', 'kp_enter'}


def translate(event: Any) -> Optional[NormalizedEvent]:
    """
    Translate a platform-native input event into a Normalized Event.

    Args:
        event: A pygame event (the only event source today).

    Returns:
        A Normalized Event tuple, or None if the input is not something
        exercises act on.
    """
    import pygame

    if event.type == pygame.MOUSEBUTTONDOWN:
        pos = getattr(event, 'pos', None)
        if pos is None:
            return None
        return ("click", int(pos[0]), int(pos[1]))

    if event.type == pygame.KEYDOWN:
        key = getattr(event, 'key', None)
        if key is None:
            return None
        name = pygame.key.name(key).lower()
        if name in _SELECT_KEYS:
            return ("select", _SELECT_KEYS[name])
        if name in _CONFIRM_KEYS:
            return ("confirm",)
        return None

    return None
