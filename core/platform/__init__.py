"""
Platform abstraction layer for cross-platform game support.

This module defines the PlatformContext interface that abstracts platform-specific
services (rendering, audio, input, timing) from the game logic. This enables
Task 8's web UI support by providing a clean seam between game logic and platform.

Design principles (from Task 8):
- Intent-level services, not platform type mirrors
- No pygame types across the boundary (use tuples/dicts)
- One implementation per platform (PygamePlatform, WebPlatform)
- Shared game layer calls context services (written once, works everywhere)
"""

from core.platform.context import PlatformContext

__all__ = ['PlatformContext']
