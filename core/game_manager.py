import datetime
import os
import random
import sys
from typing import List, Any, Optional
import pygame

from core.exercise import Exercise
from core.events import translate
from core.picker import RoundRobinStrategy
from core.progress_logger import ProgressLogger
from core.registry import build, catalog_keys
from core.settings_ui import (SETTINGS_LABELS, apply_row_click, enabled_keys,
                              new_settings_state)


class GameManager:
    """Main coordinator for the fractions learning game."""

    def __init__(self, exercises: List[Exercise], screen: pygame.Surface,
                 fonts: dict, picker=None):
        """
        Initialize the game manager.

        Args:
            exercises: List of available exercises
            screen: Pygame screen surface
            fonts: Dictionary of fonts
            picker: PickerStrategy for choosing questions within an exercise
                    (defaults to RoundRobinStrategy)
        """
        self.exercises = exercises
        self.screen = screen
        self.fonts = fonts
        # Optional platform context (Task 8); defaults to direct pygame audio
        self.platform_context = None
        # Question picker strategy (Task 9); injectable for future strategies
        self.picker = picker if picker is not None else RoundRobinStrategy()

        # Game state
        self.current_exercise: Optional[Exercise] = None
        self.question_text = ""
        self.correct_answer: Any = None
        self.guess_made = False
        self.guess: Any = None
        self.start_time: Optional[datetime.datetime] = None
        self.accuracy: float = 0.0

        # Health/progress system (Task 7)
        self.health: float = 50.0  # Starts at 50%
        self.max_health: float = 100.0
        self.min_health: float = 0.0
        self.health_delta_correct: float = 10.0  # +10% for correct
        self.health_delta_incorrect: float = -10.0  # -10% for incorrect
        self.endgame_state: Optional[str] = None  # 'complete', 'try_again', or None
        self.incorrect_letters: List[str] = []  # Track incorrect answers for review

        # Dependencies
        self.logger = ProgressLogger()

        # UI constants
        self.BUTTON_WIDTH = 150
        self.BUTTON_HEIGHT = 50
        self.BUTTON_X = 600  # WIDTH - 200, assuming WIDTH=800
        self.BUTTON_Y = 530  # HEIGHT - 70, assuming HEIGHT=600 (bottom-right corner)
        self.EXIT_BUTTON_X = 50  # bottom-left corner, mirroring Next
        self.EXIT_BUTTON_Y = 530
        self.SETTINGS_BUTTON_X = 325  # bottom-center, between Exit and Next
        self.SETTINGS_BUTTON_Y = 530

        # Settings screen (TASK12): exercise enable/disable toggles
        self.config_path: Optional[str] = None  # None -> config module default
        self.settings_open = False
        self.settings_keys = catalog_keys()
        self.settings_state = {key: True for key in self.settings_keys}
        self.SETTINGS_ROW_HEIGHT = 28
        self.SETTINGS_ROW_Y = 60
        self.SETTINGS_DONE_RECT = pygame.Rect(620, 20, 150, 40)  # top-right

    def next_question(self):
        """Generate the next question."""
        if not self.exercises:
            # Nothing enabled (TASK12): open settings instead of crashing
            self.open_settings()
            return
        self.current_exercise = random.choice(self.exercises)
        # Task 9: if the exercise declares a question universe, let the
        # picker strategy choose the item; otherwise legacy behavior.
        universe = self.current_exercise.get_question_universe()
        if universe:
            item = self.picker.pick(universe)
            self.question_text, self.correct_answer = \
                self.current_exercise.generate_question(item)
        else:
            self.question_text, self.correct_answer = self.current_exercise.generate_question()
        self.guess_made = False
        self.guess = None
        self.accuracy = 0.0
        self.start_time = datetime.datetime.now()
        self._play_current_audio()

    def _play_current_audio(self) -> None:
        """Play the current question's audio, if the exercise supports it."""
        exercise = self.current_exercise
        if exercise is None:
            return
        if getattr(exercise, 'play_audio', None):
            try:
                exercise.play_audio(self.platform_context)
            except Exception as e:
                # Audio failure should not break gameplay
                print(f"Warning: failed to play question audio: {e}")

    def _play_effect(self, name: str) -> None:
        """Play a global sound effect (data/effects/<name>.wav), if mixer is initialized."""
        if not pygame.mixer.get_init():
            return
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            'data', 'effects', f'{name}.wav')
        try:
            sound = pygame.mixer.Sound(path)
            sound.play()
        except Exception as e:
            print(f"Warning: failed to play effect '{name}': {e}")

    def make_guess(self, guess: Any) -> Optional[float]:
        """
        Process a user's guess.

        Args:
            guess: The user's guess

        Returns:
            Accuracy score if guess was processed, None if already guessed or invalid guess
        """
        if self.guess_made or self.current_exercise is None:
            return None

        thinking_time = (datetime.datetime.now() - self.start_time).total_seconds()
        is_correct, self.accuracy = self.current_exercise.validate_guess(guess)

        # For advanced exercises, invalid guesses (like selecting "equal" when fractions are different)
        # should not end the question - allow the user to try again
        if guess is None and not is_correct:
            # Invalid guess - don't count it, let user try again
            return None

        # Log the attempt
        self.logger.log_attempt(
            exercise_type=self.current_exercise.get_type(),
            question=self.question_text,
            correct=self.correct_answer,
            guess=guess,
            thinking_time=thinking_time,
            accuracy=self.accuracy
        )

        # Play correct/incorrect sound effect (Task 7)
        self._play_effect('correct' if is_correct else 'incorrect')

        # Update health based on answer (Task 7)
        self._update_health(is_correct, guess)

        self.guess_made = True
        self.guess = guess
        return self.accuracy

    def _update_health(self, is_correct: bool, guess: Any) -> None:
        """
        Update health based on answer correctness.
        
        Args:
            is_correct: Whether the answer was correct
            guess: The user's guess (for tracking incorrect answers)
        """
        if is_correct:
            self.health += self.health_delta_correct
            self.health = min(self.health, self.max_health)
        else:
            self.health += self.health_delta_incorrect
            self.health = max(self.health, self.min_health)
            
            # Track incorrect answers for review (up to 5)
            if len(self.incorrect_letters) < 5:
                # Store the correct answer or guess for review
                review_item = str(self.correct_answer) if self.correct_answer else str(guess)
                if review_item not in self.incorrect_letters:
                    self.incorrect_letters.append(review_item)
        
        # Check for endgame conditions
        self._check_endgame()

    def _check_endgame(self) -> None:
        """Check if health has reached endgame conditions."""
        if self.health >= self.max_health:
            self.endgame_state = 'complete'
        elif self.health <= self.min_health:
            self.endgame_state = 'try_again'
        else:
            self.endgame_state = None

    def reset_session(self) -> None:
        """Reset health and endgame state for a new session."""
        self.health = 50.0
        self.endgame_state = None
        self.incorrect_letters = []

    def render(self):
        """Render the current game state."""
        # Clear screen
        self.screen.fill((255, 255, 255))

        # Settings screen takes over the whole frame (TASK12)
        if self.settings_open:
            self._render_settings_screen()
            return

        # Check for endgame state
        if self.endgame_state:
            self._render_endgame_screen()
            return

        if self.current_exercise:
            # Render the exercise
            self.current_exercise.render_question(self.screen, self.fonts)

            # Small title of the current exercise type (top-left corner)
            self._draw_exercise_type_title(self.current_exercise.get_type())

            # Render feedback if guess was made
            if self.guess_made:
                self.current_exercise.render_feedback(
                    self.screen, self.guess, self.correct_answer, self.fonts
                )

        # Draw health bar (Task 7)
        self._draw_health_bar()

        # Draw settings, next and exit buttons
        self._draw_button("Settings", self.SETTINGS_BUTTON_X, self.SETTINGS_BUTTON_Y,
                         self.BUTTON_WIDTH, self.BUTTON_HEIGHT)
        self._draw_button("Next", self.BUTTON_X, self.BUTTON_Y,
                         self.BUTTON_WIDTH, self.BUTTON_HEIGHT)
        self._draw_button("Exit", self.EXIT_BUTTON_X, self.EXIT_BUTTON_Y,
                         self.BUTTON_WIDTH, self.BUTTON_HEIGHT)

    def handle_input(self, event) -> bool:
        """
        Handle input events (mouse and keyboard).

        Platform events are translated to Normalized Events at this edge
        (see core/events.py); exercises only ever see Normalized Events.

        Args:
            event: Platform-native event

        Returns:
            True if the event was handled
        """
        if isinstance(event, tuple):
            # Already a Normalized Event (tests drive input directly)
            normalized = event
        else:
            normalized = translate(event)
        if normalized is None:
            # Only learner input that exercises could not act on is worth
            # a warning; platform noise (device/window events) is ignored.
            if getattr(event, 'type', None) in (pygame.MOUSEBUTTONDOWN,
                                                pygame.KEYDOWN):
                self.logger.log_warning(f"unrecognized input: {event}")
            return False

        if self.settings_open:
            # Settings screen owns all input while it is open (TASK12)
            if normalized[0] == "click":
                return self._handle_settings_click(normalized[1], normalized[2])
            if normalized[0] == "confirm":
                return self._close_settings()
            return False

        if normalized[0] == "click":
            return self._handle_click(normalized[1], normalized[2])
        if normalized[0] == "confirm":
            return self._handle_confirm()
        if normalized[0] == "select" and not self.guess_made:
            if self.current_exercise is not None:
                guess = self.current_exercise.handle_input(normalized)
                if guess is not None:
                    self.make_guess(guess)
                    return True
        return False

    def _handle_click(self, mouse_x: int, mouse_y: int) -> bool:
        """
        Handle a click Normalized Event.

        Args:
            mouse_x, mouse_y: Mouse coordinates

        Returns:
            True if the click was handled
        """
        # Check if exit button clicked
        if (self.EXIT_BUTTON_X <= mouse_x <= self.EXIT_BUTTON_X + self.BUTTON_WIDTH and
            self.EXIT_BUTTON_Y <= mouse_y <= self.EXIT_BUTTON_Y + self.BUTTON_HEIGHT):
            pygame.quit()
            sys.exit()

        # Check if settings button clicked
        if (self.SETTINGS_BUTTON_X <= mouse_x <= self.SETTINGS_BUTTON_X + self.BUTTON_WIDTH and
            self.SETTINGS_BUTTON_Y <= mouse_y <= self.SETTINGS_BUTTON_Y + self.BUTTON_HEIGHT):
            self.open_settings()
            return True

        # Check if next button clicked
        if (self.BUTTON_X <= mouse_x <= self.BUTTON_X + self.BUTTON_WIDTH and
            self.BUTTON_Y <= mouse_y <= self.BUTTON_Y + self.BUTTON_HEIGHT):
            # Handle endgame restart
            if self.endgame_state:
                self.reset_session()
                self.next_question()
                return True
            # Normal next question
            if self.guess_made:
                self.next_question()
                return True

        # Delegate to the current exercise's single input interface
        if not self.guess_made and self.current_exercise:
            guess = self.current_exercise.handle_input(("click", mouse_x, mouse_y))
            if guess is not None:
                self.make_guess(guess)
                return True

        return False

    # ------------------------------------------------------------------
    # Settings screen (TASK12)
    # ------------------------------------------------------------------

    def open_settings(self) -> None:
        """Open the settings screen with the current toggle state."""
        from core import exercise_config
        path = self.config_path or exercise_config.DEFAULT_CONFIG_PATH
        saved = exercise_config.load(path) if os.path.exists(path) else None
        self.settings_state = new_settings_state(self.settings_keys, saved)
        self.settings_open = True

    def close_settings(self) -> None:
        """Save the current toggles, rebuild the exercise list and close."""
        from core import exercise_config
        from core.registry import build
        path = self.config_path or exercise_config.DEFAULT_CONFIG_PATH
        enabled = enabled_keys(self.settings_state)
        exercise_config.save(enabled, path)
        if not enabled:
            # Keep settings open: an empty exercise list has nothing to play
            return
        # Apply the new selection to the running session immediately
        self.exercises = build(enabled)
        self.settings_open = False
        if not self.guess_made:
            self.next_question()


    def _close_settings(self) -> bool:
        self.close_settings()
        return True

    def _settings_done_click_pos(self):
        """Center of the Done button, for tests driving clicks."""
        rect = self.SETTINGS_DONE_RECT
        return (rect.centerx, rect.centery)

    def _settings_row_rect(self, row: int) -> pygame.Rect:
        """The clickable rect of one settings row."""
        return pygame.Rect(100, self.SETTINGS_ROW_Y + row * self.SETTINGS_ROW_HEIGHT,
                           600, self.SETTINGS_ROW_HEIGHT)

    def _settings_row_for_click(self, mouse_x: int, mouse_y: int) -> Optional[int]:
        """Return the row index at a click position, or None."""
        for row in range(len(self.settings_keys)):
            if self._settings_row_rect(row).collidepoint(mouse_x, mouse_y):
                return row
        return None

    def _handle_settings_click(self, mouse_x: int, mouse_y: int) -> bool:
        if self.SETTINGS_DONE_RECT.collidepoint(mouse_x, mouse_y):
            return self._close_settings()
        row = self._settings_row_for_click(mouse_x, mouse_y)
        if row is not None:
            self.settings_state = apply_row_click(
                self.settings_state, self.settings_keys, row)
            return True
        return False

    def _render_settings_screen(self) -> None:
        """Render the exercise enable/disable settings screen."""
        main_font = self.fonts.get('main', self.fonts.get('font'))
        small_font = self.fonts.get('small', self.fonts.get('font'))

        if main_font:
            title = main_font.render("Settings: pick your exercises", True, (0, 0, 0))
            self.screen.blit(title, (100, 20))

        for row, key in enumerate(self.settings_keys):
            rect = self._settings_row_rect(row)
            pygame.draw.rect(self.screen, (240, 240, 240), rect)
            pygame.draw.rect(self.screen, (200, 200, 200), rect, 1)
            tick = "[✓]" if self.settings_state.get(key) else "[ ]"
            label = SETTINGS_LABELS.get(key, key)
            if small_font:
                text = small_font.render(f"{tick}  {label}", True, (0, 0, 0))
                self.screen.blit(text, (rect.x + 10, rect.y + 2))

        self._draw_button("Done", self.SETTINGS_DONE_RECT.x, self.SETTINGS_DONE_RECT.y,
                         self.SETTINGS_DONE_RECT.width, self.SETTINGS_DONE_RECT.height)

    def _handle_confirm(self) -> bool:
        """Handle a confirm (Space/Enter) Normalized Event."""
        if self.endgame_state:
            self.reset_session()
            self.next_question()
            return True

        if self.guess_made:
            self.next_question()
            return True

        return False

    def _draw_exercise_type_title(self, exercise_type: str):
        """Draw a small title with the current exercise type in the corner."""
        small_font = self.fonts.get('small', self.fonts.get('font'))
        if not small_font or not exercise_type:
            return
        title = exercise_type.replace('_', ' ').title()
        text_surf = small_font.render(title, True, (128, 128, 128))
        self.screen.blit(text_surf, (10, 10))

    def _draw_button(self, text: str, x: int, y: int, width: int, height: int,
                    color: tuple = (200, 200, 200)):
        """Draw a button on the screen."""
        pygame.draw.rect(self.screen, color, (x, y, width, height))
        pygame.draw.rect(self.screen, (0, 0, 0), (x, y, width, height), 2)

        font = self.fonts.get('main', self.fonts.get('font'))
        if font:
            text_surf = font.render(text, True, (0, 0, 0))
            text_x = x + (width - text_surf.get_width()) // 2
            text_y = y + (height - text_surf.get_height()) // 2
            self.screen.blit(text_surf, (text_x, text_y))

    def _draw_health_bar(self) -> None:
        """Draw the health/progress bar on the right side of the screen."""
        # Bar dimensions and position (right side)
        bar_width = 40
        bar_height = 400
        bar_x = 740  # Right side, leaving some margin
        bar_y = 100

        # Draw bar background (gray)
        pygame.draw.rect(self.screen, (200, 200, 200), (bar_x, bar_y, bar_width, bar_height))
        pygame.draw.rect(self.screen, (0, 0, 0), (bar_x, bar_y, bar_width, bar_height), 2)

        # Draw health fill (green, from bottom up)
        fill_height = int(bar_height * (self.health / self.max_health))
        fill_y = bar_y + bar_height - fill_height
        pygame.draw.rect(self.screen, (0, 255, 0), (bar_x, fill_y, bar_width, fill_height))

        # Draw percentage label (colorblind-safe: text, not just color)
        small_font = self.fonts.get('small', self.fonts.get('font'))
        if small_font:
            # Label above the bar
            label_text = "Progress"
            label_surf = small_font.render(label_text, True, (0, 0, 0))
            self.screen.blit(label_surf, (bar_x + bar_width//2 - label_surf.get_width()//2, bar_y - 25))

            # Percentage inside or below the bar
            percent_text = f"{int(self.health)}%"
            percent_surf = small_font.render(percent_text, True, (0, 0, 0))
            self.screen.blit(percent_surf, (bar_x + bar_width//2 - percent_surf.get_width()//2, 
                                           bar_y + bar_height + 10))

    def _render_endgame_screen(self) -> None:
        """Render the endgame screen (complete or try_again)."""
        # Clear screen with a light background
        self.screen.fill((240, 240, 240))

        main_font = self.fonts.get('main', self.fonts.get('font'))
        small_font = self.fonts.get('small', self.fonts.get('font'))

        if self.endgame_state == 'complete':
            # "Level complete!" screen
            if main_font:
                title_surf = main_font.render("Level Complete!", True, (0, 128, 0))
                self.screen.blit(title_surf, (400 - title_surf.get_width()//2, 150))

            if small_font:
                subtitle_surf = small_font.render("Great job! Press Next to start a new session.", 
                                                 True, (0, 0, 0))
                self.screen.blit(subtitle_surf, (400 - subtitle_surf.get_width()//2, 250))

        elif self.endgame_state == 'try_again':
            # "Try again!" screen with gentle framing
            if main_font:
                title_surf = main_font.render("Try Again!", True, (255, 128, 0))
                self.screen.blit(title_surf, (400 - title_surf.get_width()//2, 100))

            if small_font:
                # Encouraging message
                subtitle_surf = small_font.render("Press Next to restart the session.", 
                                                 True, (0, 0, 0))
                self.screen.blit(subtitle_surf, (400 - subtitle_surf.get_width()//2, 180))

                # Review hint (show up to 5 incorrect answers)
                if self.incorrect_letters:
                    review_title = small_font.render("Review these:", True, (0, 0, 0))
                    self.screen.blit(review_title, (400 - review_title.get_width()//2, 250))

                    for i, item in enumerate(self.incorrect_letters[:5]):
                        item_surf = small_font.render(f"• {item}", True, (0, 0, 0))
                        self.screen.blit(item_surf, (300, 280 + i * 30))

        # Draw Next and Exit buttons
        self._draw_button("Next", self.BUTTON_X, self.BUTTON_Y,
                         self.BUTTON_WIDTH, self.BUTTON_HEIGHT)
        self._draw_button("Exit", self.EXIT_BUTTON_X, self.EXIT_BUTTON_Y,
                         self.BUTTON_WIDTH, self.BUTTON_HEIGHT)