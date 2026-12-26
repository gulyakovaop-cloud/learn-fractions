import datetime
import random
import sys
from typing import List, Any, Optional
import pygame

from core.exercise import Exercise
from core.progress_logger import ProgressLogger


class GameManager:
    """Main coordinator for the fractions learning game."""

    def __init__(self, exercises: List[Exercise], screen: pygame.Surface,
                 fonts: dict):
        """
        Initialize the game manager.

        Args:
            exercises: List of available exercises
            screen: Pygame screen surface
            fonts: Dictionary of fonts
        """
        self.exercises = exercises
        self.screen = screen
        self.fonts = fonts

        # Game state
        self.current_exercise: Optional[Exercise] = None
        self.question_text = ""
        self.correct_answer: Any = None
        self.guess_made = False
        self.guess: Any = None
        self.start_time: Optional[datetime.datetime] = None
        self.accuracy: float = 0.0

        # Dependencies
        self.logger = ProgressLogger()

        # UI constants
        self.BUTTON_WIDTH = 150
        self.BUTTON_HEIGHT = 50
        self.BUTTON_X = 600  # WIDTH - 200, assuming WIDTH=800
        self.BUTTON_Y = 530  # HEIGHT - 70, assuming HEIGHT=600 (bottom-right corner)
        self.EXIT_BUTTON_X = 50  # bottom-left corner, mirroring Next
        self.EXIT_BUTTON_Y = 530

    def next_question(self):
        """Generate the next random question."""
        self.current_exercise = random.choice(self.exercises)
        self.question_text, self.correct_answer = self.current_exercise.generate_question()
        self.guess_made = False
        self.guess = None
        self.accuracy = 0.0
        self.start_time = datetime.datetime.now()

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

        self.guess_made = True
        self.guess = guess
        return self.accuracy

    def render(self):
        """Render the current game state."""
        # Clear screen
        self.screen.fill((255, 255, 255))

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

        # Draw next and exit buttons
        self._draw_button("Next", self.BUTTON_X, self.BUTTON_Y,
                         self.BUTTON_WIDTH, self.BUTTON_HEIGHT)
        self._draw_button("Exit", self.EXIT_BUTTON_X, self.EXIT_BUTTON_Y,
                         self.BUTTON_WIDTH, self.BUTTON_HEIGHT)

    def handle_input(self, event) -> bool:
        """
        Handle input events (mouse and keyboard).

        Args:
            event: Pygame event

        Returns:
            True if the event was handled
        """
        if event.type == pygame.MOUSEBUTTONDOWN:
            return self._handle_mouse_click(event.pos[0], event.pos[1])
        elif event.type == pygame.KEYDOWN:
            return self._handle_keydown(event)
        return False

    def _handle_mouse_click(self, mouse_x: int, mouse_y: int) -> bool:
        """
        Handle mouse click events.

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

        # Check if next button clicked
        if (self.BUTTON_X <= mouse_x <= self.BUTTON_X + self.BUTTON_WIDTH and
            self.BUTTON_Y <= mouse_y <= self.BUTTON_Y + self.BUTTON_HEIGHT):
            if self.guess_made:
                self.next_question()
                return True

        # Check if click is in exercise area (delegate to current exercise if it has click handling)
        if not self.guess_made and self.current_exercise:
            # For exercises with custom click handling (like fraction comparison)
            if hasattr(self.current_exercise, 'handle_click'):
                guess = self.current_exercise.handle_click((mouse_x, mouse_y))
                if guess is not None:
                    self.make_guess(guess)
                    return True
            # For exercises with unified input handling (like advanced fraction comparison)
            elif hasattr(self.current_exercise, 'handle_input'):
                # Create a mouse event and pass it to the exercise
                mouse_event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {'pos': (mouse_x, mouse_y)})
                guess = self.current_exercise.handle_input(mouse_event)
                if guess is not None:
                    self.make_guess(guess)
                    return True
            # For number line exercise
            elif hasattr(self.current_exercise, 'get_click_position'):
                line_start_x = getattr(self.current_exercise, 'LINE_START_X', 100)
                line_end_x = getattr(self.current_exercise, 'LINE_END_X', 700)
                if line_start_x <= mouse_x <= line_end_x:
                    guess_value = self.current_exercise.get_click_position(mouse_x)
                    self.make_guess(guess_value)
                    return True

        return False

    def _handle_keydown(self, event) -> bool:
        """
        Handle keyboard input.

        Args:
            event: Pygame KEYDOWN event

        Returns:
            True if the key was handled
        """
        if self.guess_made:
            # Check for next question key
            if event.key == pygame.K_SPACE or event.key == pygame.K_RETURN:
                self.next_question()
                return True
        else:
            # Let current exercise handle keyboard input
            if self.current_exercise and hasattr(self.current_exercise, 'handle_input'):
                guess = self.current_exercise.handle_input(event)
                if guess is not None:
                    self.make_guess(guess)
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