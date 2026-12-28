"""
PygamePlatform: Desktop implementation of PlatformContext using pygame.

This implementation provides all platform services using pygame.
It's the default platform for the desktop game.
"""

import os
import pygame
from typing import Tuple, List, Any, Optional
from core.platform.context import PlatformContext


class PygamePlatform(PlatformContext):
    """Pygame-based implementation of PlatformContext for desktop games."""
    
    def __init__(self, width: int = 800, height: int = 600, caption: str = "Learn Fractions"):
        """
        Initialize the pygame platform.
        
        Args:
            width: Screen width in pixels
            height: Screen height in pixels
            caption: Window title
        """
        pygame.init()
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption(caption)
        self.clock = pygame.time.Clock()
        self._width = width
        self._height = height
        
        # Initialize mixer for audio
        try:
            pygame.mixer.init()
            self._audio_available = True
        except pygame.error:
            self._audio_available = False
        
        # Cache for loaded audio clips and rendered surfaces
        self._clips: dict = {}
        self._clip_id_counter = 0
        self._surfaces: dict = {}
        self._surface_id_counter = 0
        
        # Audio effects cache (loaded from data/effects/)
        self._effects: dict = {}
        self._load_effects()
    
    def _load_effects(self) -> None:
        """Load global sound effects from data/effects/."""
        effects_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'effects')
        effects_dir = os.path.abspath(effects_dir)
        
        if not os.path.isdir(effects_dir):
            return
        
        # Load correct.wav and incorrect.wav
        for effect_name in ['correct', 'incorrect']:
            effect_path = os.path.join(effects_dir, f'{effect_name}.wav')
            if os.path.isfile(effect_path):
                try:
                    self._effects[effect_name] = pygame.mixer.Sound(effect_path)
                except pygame.error:
                    # Fail-fast: if effects are missing or broken, crash
                    raise RuntimeError(f"Failed to load effect: {effect_path}")
    
    # ========== Rendering Primitives ==========
    
    def fill(self, color: Tuple[int, int, int]) -> None:
        """Fill the entire screen with a color."""
        self.screen.fill(color)
    
    def draw_rect(self, color: Tuple[int, int, int], rect: Tuple[int, int, int, int],
                  width: int = 0) -> None:
        """Draw a rectangle."""
        pygame.draw.rect(self.screen, color, rect, width)
    
    def draw_circle(self, color: Tuple[int, int, int], center: Tuple[int, int],
                    radius: int) -> None:
        """Draw a circle."""
        pygame.draw.circle(self.screen, color, center, radius)
    
    def draw_line(self, color: Tuple[int, int, int], start: Tuple[int, int],
                  end: Tuple[int, int], width: int = 1) -> None:
        """Draw a line."""
        pygame.draw.line(self.screen, color, start, end, width)
    
    def draw_text(self, text: str, font_size: int, color: Tuple[int, int, int],
                  position: Tuple[int, int]) -> Tuple[int, int]:
        """Draw text on the screen."""
        font = pygame.font.Font(None, font_size)
        text_surface = font.render(text, True, color)
        self.screen.blit(text_surface, position)
        return text_surface.get_width(), text_surface.get_height()
    
    def blit_surface(self, surface_id: str, position: Tuple[int, int]) -> None:
        """Blit a pre-rendered surface onto the screen."""
        if surface_id in self._surfaces:
            self.screen.blit(self._surfaces[surface_id], position)
    
    # ========== Input Services ==========
    
    def get_mouse_pos(self) -> Tuple[int, int]:
        """Get current mouse position."""
        return pygame.mouse.get_pos()
    
    def get_events(self) -> List[Any]:
        """Get all pending input events since last call."""
        return pygame.event.get()
    
    # ========== Timing ==========
    
    def get_delta_time(self) -> float:
        """Get time elapsed since last frame in seconds."""
        return self.clock.get_time() / 1000.0
    
    def tick(self, fps: int) -> None:
        """Cap frame rate and update timing."""
        self.clock.tick(fps)
    
    # ========== Audio Services ==========
    
    def play_effect(self, effect_name: str) -> None:
        """Play a short sound effect."""
        if not self._audio_available:
            return
        
        if effect_name in self._effects:
            self._effects[effect_name].play()
        else:
            # Fail-fast: effect not found
            raise RuntimeError(f"Effect not found: {effect_name}")
    
    def load_clip(self, clip_path: str) -> str:
        """Load an audio clip for playback."""
        if not os.path.isfile(clip_path):
            raise RuntimeError(f"Audio clip not found: {clip_path}")
        
        try:
            # Generate unique clip ID
            self._clip_id_counter += 1
            clip_id = f"clip_{self._clip_id_counter}"
            
            # Load the sound
            sound = pygame.mixer.Sound(clip_path)
            self._clips[clip_id] = sound
            
            return clip_id
        except pygame.error as e:
            raise RuntimeError(f"Failed to load audio clip {clip_path}: {e}")
    
    def play_clip(self, clip_id: str) -> None:
        """Play a previously loaded audio clip."""
        if not self._audio_available:
            return
        
        if clip_id not in self._clips:
            raise RuntimeError(f"Clip not found: {clip_id}")
        
        self._clips[clip_id].play()
    
    def is_audio_available(self) -> bool:
        """Check if audio output is available."""
        return self._audio_available
    
    # ========== Asset Services ==========
    
    def list_files(self, directory: str, pattern: str = "*") -> List[str]:
        """List files in a directory matching a pattern."""
        import glob
        search_pattern = os.path.join(directory, pattern)
        return glob.glob(search_pattern)
    
    def file_exists(self, path: str) -> bool:
        """Check if a file exists."""
        return os.path.isfile(path)
    
    # ========== Display Management ==========
    
    def get_screen_size(self) -> Tuple[int, int]:
        """Get the screen dimensions."""
        return (self._width, self._height)
    
    def set_caption(self, title: str) -> None:
        """Set the window title."""
        pygame.display.set_caption(title)
    
    def flip(self) -> None:
        """Update the display."""
        pygame.display.flip()
    
    def quit(self) -> None:
        """Clean up platform resources and exit."""
        pygame.quit()