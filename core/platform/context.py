"""
PlatformContext: Abstract interface for platform-specific services.

This defines the seam between game logic and platform implementation (Pygame, Web, etc).
Exercises and GameManager call these intent-level services without knowing the platform.

Task 8 design: exercises must not receive pygame.Surface or pygame.Rect across this
boundary. Layout is expressed as plain tuples/dicts that each platform renders.
"""

from abc import ABC, abstractmethod
from typing import Tuple, List, Any, Optional


class PlatformContext(ABC):
    """
    Abstract platform context providing intent-level services to the game layer.
    
    Implementations:
    - PygamePlatform: Desktop implementation using pygame
    - WebPlatform: Browser implementation (Task 8 Phase 2)
    
    Services exposed:
    - Rendering primitives (draw_rect, draw_circle, draw_line, draw_text, blit, fill)
    - Input (mouse position, click/keyboard event stream)
    - Timing (delta time per frame)
    - Audio (play_effect, load_clip, play_clip)
    - Assets (list_files for {stem}_{variant} convention)
    """
    
    # ========== Rendering Primitives ==========
    
    @abstractmethod
    def fill(self, color: Tuple[int, int, int]) -> None:
        """
        Fill the entire screen with a color.
        
        Args:
            color: RGB tuple (r, g, b) where each value is 0-255
        """
        pass
    
    @abstractmethod
    def draw_rect(self, color: Tuple[int, int, int], rect: Tuple[int, int, int, int],
                  width: int = 0) -> None:
        """
        Draw a rectangle.
        
        Args:
            color: RGB tuple
            rect: (x, y, width, height) tuple
            width: Border width (0 = filled, >0 = outline)
        """
        pass
    
    @abstractmethod
    def draw_circle(self, color: Tuple[int, int, int], center: Tuple[int, int],
                    radius: int) -> None:
        """
        Draw a circle.
        
        Args:
            color: RGB tuple
            center: (x, y) tuple for circle center
            radius: Circle radius in pixels
        """
        pass
    
    @abstractmethod
    def draw_line(self, color: Tuple[int, int, int], start: Tuple[int, int],
                  end: Tuple[int, int], width: int = 1) -> None:
        """
        Draw a line.
        
        Args:
            color: RGB tuple
            start: (x, y) start point
            end: (x, y) end point
            width: Line width in pixels
        """
        pass
    
    @abstractmethod
    def draw_text(self, text: str, font_size: int, color: Tuple[int, int, int],
                  position: Tuple[int, int]) -> Tuple[int, int]:
        """
        Draw text on the screen.
        
        Args:
            text: Text to render
            font_size: Font size in points
            color: RGB tuple
            position: (x, y) top-left corner of text
        
        Returns:
            (width, height) of the rendered text in pixels
        """
        pass
    
    @abstractmethod
    def blit_surface(self, surface_id: str, position: Tuple[int, int]) -> None:
        """
        Blit a pre-rendered surface (e.g., image, rendered text) onto the screen.
        
        Args:
            surface_id: Identifier for the surface (platform-specific)
            position: (x, y) top-left corner for blitting
        """
        pass
    
    # ========== Input Services ==========
    
    @abstractmethod
    def get_mouse_pos(self) -> Tuple[int, int]:
        """
        Get current mouse position.
        
        Returns:
            (x, y) mouse coordinates
        """
        pass
    
    @abstractmethod
    def get_events(self) -> List[Any]:
        """
        Get all pending input events since last call.
        
        Returns:
            List of normalized event objects (platform-specific structure)
        """
        pass
    
    # ========== Timing ==========
    
    @abstractmethod
    def get_delta_time(self) -> float:
        """
        Get time elapsed since last frame in seconds.
        
        Returns:
            Delta time in seconds
        """
        pass
    
    @abstractmethod
    def tick(self, fps: int) -> None:
        """
        Cap frame rate and update timing.
        
        Args:
            fps: Target frames per second
        """
        pass
    
    # ========== Audio Services ==========
    
    @abstractmethod
    def play_effect(self, effect_name: str) -> None:
        """
        Play a short sound effect (fire-and-forget).
        
        Used for: correct/incorrect feedback sounds, UI sounds.
        
        Args:
            effect_name: Name of effect (e.g., 'correct', 'incorrect')
                        Platform resolves to actual asset path
        """
        pass
    
    @abstractmethod
    def load_clip(self, clip_path: str) -> str:
        """
        Load an audio clip for playback.
        
        Used for: Russian letter names, longer audio content.
        
        Args:
            clip_path: Platform-specific path or identifier to audio file
        
        Returns:
            clip_id: Platform-specific identifier for the loaded clip
        """
        pass
    
    @abstractmethod
    def play_clip(self, clip_id: str) -> None:
        """
        Play a previously loaded audio clip.
        
        Args:
            clip_id: Identifier returned by load_clip()
        """
        pass
    
    @abstractmethod
    def is_audio_available(self) -> bool:
        """
        Check if audio output is available (sound card, mixer, etc).
        
        Returns:
            True if audio can be played, False otherwise
        """
        pass
    
    # ========== Asset Services ==========
    
    @abstractmethod
    def list_files(self, directory: str, pattern: str = "*") -> List[str]:
        """
        List files in a directory matching a pattern.
        
        Used for: resolving {stem}_{variant} asset conventions.
        
        Args:
            directory: Directory path to search
            pattern: Glob pattern (e.g., 'letter_a_*.wav')
        
        Returns:
            List of file paths matching the pattern
        """
        pass
    
    @abstractmethod
    def file_exists(self, path: str) -> bool:
        """
        Check if a file exists.
        
        Args:
            path: File path to check
        
        Returns:
            True if file exists, False otherwise
        """
        pass
    
    # ========== Display Management ==========
    
    @abstractmethod
    def get_screen_size(self) -> Tuple[int, int]:
        """
        Get the screen dimensions.
        
        Returns:
            (width, height) in pixels
        """
        pass
    
    @abstractmethod
    def set_caption(self, title: str) -> None:
        """
        Set the window title.
        
        Args:
            title: Window title text
        """
        pass
    
    @abstractmethod
    def flip(self) -> None:
        """
        Update the display (show rendered frame).
        
        Called once per frame after all rendering is complete.
        """
        pass
    
    @abstractmethod
    def quit(self) -> None:
        """
        Clean up platform resources and exit.
        """
        pass