"""
Russian MissingLetter Exercise (TASK7 Phase 6).

Recall-the-alphabet exercise: a sliding window of 5 consecutive letters is
shown with exactly one letter removed; the learner picks the missing one.

Question universe rules (spec/TASK7-RussianAlphabetReading.md, Phase 6):
- The universe is just the list of letters (the picker picks a letter,
  not a window); the window is a presentation detail.
- After a correct answer, move on to a different letter.
- After a wrong answer, the same letter is re-asked with a freshly
  generated, shifted window.
"""

import random
from typing import Tuple, Any, List, Optional

import pygame

from core.exercise import Exercise
from core.picker import QuestionItem
from exercises.russian_alphabet_data import (
    RussianLetter,
    get_all_letters,
    get_letter_by_id,
)
from exercises.russian_missing_letter_window import (
    WINDOW_SIZE,
    generate_window,
    pick_distractors,
)


class RussianMissingLetterExercise(Exercise):
    """Sliding-window alphabet recall: which letter is missing?"""

    def __init__(self):
        self._question_text = ""
        self._correct_answer: Optional[RussianLetter] = None
        self._current_letter: Optional[RussianLetter] = None
        self._window_display: List[Optional[RussianLetter]] = []  # None = hole
        self._options: List[RussianLetter] = []
        self._option_rects: List[Tuple[int, int, int, int]] = []  # (x, y, w, h)
        self._window_shift = 0  # shifted right by 1 after each wrong answer
        self.guess_made = False  # Tracked per-exercise so GameManager can gate repeat guesses

        # Layout constants (tuple-based for Task 8 compatibility)
        self.WINDOW_SLOT_SIZE = 90
        self.WINDOW_SPACING = 15
        self.WINDOW_START_Y = 160
        self.OPTION_WIDTH = 120
        self.OPTION_HEIGHT = 100
        self.OPTION_SPACING = 30
        self.OPTION_START_Y = 330

    def get_question_universe(self) -> List[QuestionItem]:
        """All 33 letters (TASK9); the framework picker chooses which to ask."""
        return [QuestionItem(('letter', letter.letter_id)) for letter in get_all_letters()]

    def generate_question(self, item: Optional[QuestionItem] = None) -> Tuple[str, Any]:
        """
        Generate a missing-letter question.

        Args:
            item: QuestionItem with key ('letter', letter_id) picked by the
                  framework; if None, picks a random letter (legacy behavior).

        Returns:
            Tuple of (question_text, correct_answer_letter)
        """
        all_letters = get_all_letters()
        if item is not None:
            self._current_letter = get_letter_by_id(item.key[1])
        else:
            self._current_letter = random.choice(all_letters)
        self._correct_answer = self._current_letter

        # Freshly generated window, possibly shifted (after a wrong answer)
        self._window_display, _missing_id = generate_window(
            self._current_letter.letter_id, shift=self._window_shift
        )

        # Options: the missing letter + 3 distractors from outside the window
        distractors = pick_distractors(self._current_letter.letter_id, 3)
        self._options = distractors + [self._current_letter]
        random.shuffle(self._options)
        self.guess_made = False

        self._calculate_option_layout()

        self._question_text = "Which letter is missing?"
        return self._question_text, self._correct_answer

    def _calculate_option_layout(self) -> None:
        """Calculate positions for the 4 options in a single row."""
        self._option_rects = []

        total_width = 4 * self.OPTION_WIDTH + 3 * self.OPTION_SPACING
        start_x = 400 - total_width // 2  # Center horizontally

        for i in range(4):
            x = start_x + i * (self.OPTION_WIDTH + self.OPTION_SPACING)
            y = self.OPTION_START_Y
            self._option_rects.append((x, y, self.OPTION_WIDTH, self.OPTION_HEIGHT))

    def validate_guess(self, guess: Any) -> Tuple[bool, float]:
        """
        Validate the selected letter.

        Returns:
            Tuple of (is_correct, accuracy_score)
        """
        if self._correct_answer is None:
            return False, 0.0

        if isinstance(guess, str):
            try:
                guess_letter = get_letter_by_id(guess)
            except KeyError:
                return False, 0.0
        elif isinstance(guess, RussianLetter):
            guess_letter = guess
        else:
            return False, 0.0

        is_correct = guess_letter.letter_id == self._correct_answer.letter_id

        if is_correct:
            # Move on to a different letter next time (picker handles it)
            self._window_shift = 0
        else:
            # Same letter, freshly generated and shifted window
            self._window_shift += 1

        return is_correct, 1.0 if is_correct else 0.0

    def get_type(self) -> str:
        """Return the exercise type identifier."""
        return "russian_missing_letter"

    def handle_click(self, mouse_pos: Tuple[int, int]) -> Optional[Any]:
        """Handle mouse click on an option. Returns the selected letter or None."""
        if self.guess_made:
            return None

        mouse_x, mouse_y = mouse_pos
        for i, (x, y, w, h) in enumerate(self._option_rects):
            if x <= mouse_x <= x + w and y <= mouse_y <= y + h:
                return self._options[i]
        return None

    def handle_input(self, event) -> Optional[Any]:
        """Handle keyboard input (1-4 keys for options). Returns selected letter or None."""
        if self.guess_made:
            return None

        if event.type != pygame.KEYDOWN:
            return None

        key_to_index = {
            pygame.K_1: 0,
            pygame.K_2: 1,
            pygame.K_3: 2,
            pygame.K_4: 3,
        }

        if event.key in key_to_index:
            index = key_to_index[event.key]
            if index < len(self._options):
                return self._options[index]
        return None

    def render_question(self, screen, fonts: dict) -> None:
        """Render the window of letters with the hole, plus the options."""
        small_font = fonts.get('small', fonts.get('font'))
        main_font = fonts.get('main', fonts.get('font'))

        # Instruction (dark orange per Task 7 spec)
        if small_font:
            instruction = "Pick the missing letter:"
            instr_surf = small_font.render(instruction, True, (255, 128, 0))
            screen.blit(instr_surf, (400 - instr_surf.get_width() // 2, 60))

        # Window of letters with one slot empty
        if main_font:
            total_width = (WINDOW_SIZE * self.WINDOW_SLOT_SIZE
                           + (WINDOW_SIZE - 1) * self.WINDOW_SPACING)
            start_x = 400 - total_width // 2

            for i, letter in enumerate(self._window_display):
                x = start_x + i * (self.WINDOW_SLOT_SIZE + self.WINDOW_SPACING)
                y = self.WINDOW_START_Y

                if letter is None:
                    # Empty slot: dashed-style box with a question mark
                    pygame.draw.rect(screen, (255, 255, 255),
                                     (x, y, self.WINDOW_SLOT_SIZE, self.WINDOW_SLOT_SIZE))
                    pygame.draw.rect(screen, (200, 0, 0),
                                     (x, y, self.WINDOW_SLOT_SIZE, self.WINDOW_SLOT_SIZE), 3)
                    q_surf = main_font.render("?", True, (200, 0, 0))
                    screen.blit(q_surf, (x + self.WINDOW_SLOT_SIZE // 2 - q_surf.get_width() // 2,
                                         y + self.WINDOW_SLOT_SIZE // 2 - q_surf.get_height() // 2))
                else:
                    pygame.draw.rect(screen, (235, 235, 235),
                                     (x, y, self.WINDOW_SLOT_SIZE, self.WINDOW_SLOT_SIZE))
                    pygame.draw.rect(screen, (0, 0, 0),
                                     (x, y, self.WINDOW_SLOT_SIZE, self.WINDOW_SLOT_SIZE), 2)
                    letter_surf = main_font.render(
                        f"{letter.uppercase}/{letter.lowercase}", True, (0, 0, 128))
                    screen.blit(letter_surf, (x + self.WINDOW_SLOT_SIZE // 2 - letter_surf.get_width() // 2,
                                              y + self.WINDOW_SLOT_SIZE // 2 - letter_surf.get_height() // 2))

        # 4 answer options
        if main_font:
            for i, (letter, (x, y, w, h)) in enumerate(zip(self._options, self._option_rects)):
                pygame.draw.rect(screen, (220, 220, 220), (x, y, w, h))
                pygame.draw.rect(screen, (0, 0, 0), (x, y, w, h), 2)

                letter_surf = main_font.render(letter.uppercase, True, (0, 0, 128))
                screen.blit(letter_surf, (x + w // 2 - letter_surf.get_width() // 2,
                                          y + h // 2 - letter_surf.get_height() // 2 - 8))
                lowercase_surf = main_font.render(letter.lowercase, True, (0, 0, 128))
                screen.blit(lowercase_surf, (x + w // 2 - lowercase_surf.get_width() // 2,
                                             y + h // 2 + 4))

                if small_font:
                    num_surf = small_font.render(str(i + 1), True, (128, 128, 128))
                    screen.blit(num_surf, (x + 5, y + 5))

    def render_feedback(self, screen, guess: Any, correct: Any, fonts: dict) -> None:
        """Render feedback, highlighting the correct option in green and a wrong guess in red."""
        small_font = fonts.get('small', fonts.get('font'))
        if not small_font:
            return

        is_correct = isinstance(guess, RussianLetter) and guess.letter_id == correct.letter_id
        guessed_id = guess.letter_id if isinstance(guess, RussianLetter) else None

        for letter, (x, y, w, h) in zip(self._options, self._option_rects):
            if letter.letter_id == correct.letter_id:
                pygame.draw.rect(screen, (0, 180, 0), (x, y, w, h), 4)
            elif guessed_id is not None and letter.letter_id == guessed_id:
                pygame.draw.rect(screen, (200, 0, 0), (x, y, w, h), 4)

        if is_correct:
            feedback_text = "Correct!"
            feedback_color = (0, 128, 0)
        else:
            feedback_text = (f"Not quite. The missing letter was: "
                             f"{correct.uppercase}/{correct.lowercase}")
            feedback_color = (255, 0, 0)

        feedback_surf = small_font.render(feedback_text, True, feedback_color)
        screen.blit(feedback_surf, (400 - feedback_surf.get_width() // 2, 550))