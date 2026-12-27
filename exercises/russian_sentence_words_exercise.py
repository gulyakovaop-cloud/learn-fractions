"""
Russian Sentence Words Exercise (TASK10).

Reading exercise: a short Russian sentence is shown with one word hidden;
the learner picks the correct missing word from 4 options.

Rules (spec/TASK10-RussianSentenceWords.md):
- One QuestionItem per sentence from the data file; the framework picker
  chooses which sentence to ask.
- No retries: after a wrong answer the picker moves on; the options of a
  re-asked sentence are reshuffled.
- Russian-only UI.
"""

import random
from typing import Tuple, Any, List, Optional

import pygame

from core.exercise import Exercise
from core.picker import QuestionItem
from exercises.russian_sentence_words_data import (
    RussianSentence,
    load_sentences,
)


class RussianSentenceWordsExercise(Exercise):
    """Which word is missing from the sentence?"""

    INSTRUCTION = "Прочитай предложение. Какое слово пропущено?"

    def __init__(self, sentences: Optional[List[RussianSentence]] = None):
        # Load (and validate) the data file up front; fail fast on problems.
        self._sentences: List[RussianSentence] = (
            sentences if sentences is not None else load_sentences())
        self._by_id = {s.sentence_id: s for s in self._sentences}

        self._question_text = ""
        self._current_sentence: Optional[RussianSentence] = None
        self._correct_answer: Optional[str] = None
        self._options: List[str] = []
        self._option_rects: List[Tuple[int, int, int, int]] = []  # (x, y, w, h)
        self.guess_made = False  # GameManager gates repeat guesses with this flag

        # Layout constants (tuple-based for Task 8 compatibility)
        self.OPTION_WIDTH = 160
        self.OPTION_HEIGHT = 80
        self.OPTION_SPACING = 20
        self.OPTION_START_Y = 300

    def get_question_universe(self) -> List[QuestionItem]:
        """One item per sentence (TASK9); the framework picker chooses."""
        return [QuestionItem(('sentence', s.sentence_id)) for s in self._sentences]

    def generate_question(self, item: Optional[QuestionItem] = None) -> Tuple[str, Any]:
        """
        Build the cloze question for the picked sentence.

        Args:
            item: QuestionItem with key ('sentence', sentence_id); if None,
                  picks a random sentence (legacy behavior).

        Returns:
            Tuple of (instruction_text, correct_word)
        """
        if item is not None:
            self._current_sentence = self._by_id[item.key[1]]
        else:
            self._current_sentence = random.choice(self._sentences)

        self._correct_answer = self._current_sentence.hidden_word
        self._options = list(self._current_sentence.options())
        random.shuffle(self._options)
        self.guess_made = False

        self._calculate_option_layout()

        self._question_text = self._current_sentence.display_text()
        return self.INSTRUCTION, self._correct_answer

    def _calculate_option_layout(self) -> None:
        """Calculate positions for the 4 options in a single row."""
        self._option_rects = []
        total_width = 4 * self.OPTION_WIDTH + 3 * self.OPTION_SPACING
        start_x = (800 - total_width) // 2

        for i in range(4):
            x = start_x + i * (self.OPTION_WIDTH + self.OPTION_SPACING)
            self._option_rects.append(
                (x, self.OPTION_START_Y, self.OPTION_WIDTH, self.OPTION_HEIGHT))

    def validate_guess(self, guess: Any) -> Tuple[bool, float]:
        """Validate the selected word. No retries: the picker moves on."""
        if self._correct_answer is None:
            return False, 0.0
        is_correct = isinstance(guess, str) and guess == self._correct_answer
        return is_correct, 1.0 if is_correct else 0.0

    def get_type(self) -> str:
        return "russian_sentence_words"

    def handle_click(self, mouse_pos: Tuple[int, int]) -> Optional[Any]:
        """Handle mouse click on an option. Returns the selected word or None."""
        if self.guess_made:
            return None

        mouse_x, mouse_y = mouse_pos
        for i, (x, y, w, h) in enumerate(self._option_rects):
            if x <= mouse_x <= x + w and y <= mouse_y <= y + h:
                return self._options[i]
        return None

    def handle_input(self, event) -> Optional[Any]:
        """Handle keyboard input (1-4 keys). Returns selected word or None."""
        if self.guess_made or event.type != pygame.KEYDOWN:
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
        """Render the instruction, the sentence with the gap, and the options."""
        small_font = fonts.get('small', fonts.get('font'))
        main_font = fonts.get('main', fonts.get('font'))

        if small_font:
            instr_surf = small_font.render(self.INSTRUCTION, True, (255, 128, 0))
            screen.blit(instr_surf, (400 - instr_surf.get_width() // 2, 80))

        # Sentence with the hidden word shown as blanks
        if main_font:
            gap = "  ______  "
            words = list(self._current_sentence.words)
            words[self._current_sentence.hide] = gap
            sentence_text = ' '.join(words) + '.'
            sent_surf = main_font.render(sentence_text, True, (0, 0, 0))
            screen.blit(sent_surf, (400 - sent_surf.get_width() // 2, 170))

        # 4 word options
        if main_font:
            for i, (word, (x, y, w, h)) in enumerate(zip(self._options, self._option_rects)):
                pygame.draw.rect(screen, (220, 220, 220), (x, y, w, h))
                pygame.draw.rect(screen, (0, 0, 0), (x, y, w, h), 2)

                word_surf = main_font.render(word, True, (0, 0, 128))
                screen.blit(word_surf, (x + w // 2 - word_surf.get_width() // 2,
                                        y + h // 2 - word_surf.get_height() // 2))

                if small_font:
                    num_surf = small_font.render(str(i + 1), True, (128, 128, 128))
                    screen.blit(num_surf, (x + 5, y + 5))

    def render_feedback(self, screen, guess: Any, correct: Any, fonts: dict) -> None:
        """Highlight the correct option in green and a wrong guess in red."""
        small_font = fonts.get('small', fonts.get('font'))
        if not small_font:
            return

        is_correct = guess == correct
        for word, (x, y, w, h) in zip(self._options, self._option_rects):
            if word == correct:
                pygame.draw.rect(screen, (0, 180, 0), (x, y, w, h), 4)
            elif word == guess:
                pygame.draw.rect(screen, (200, 0, 0), (x, y, w, h), 4)

        if is_correct:
            feedback_text = "Молодец!"
            feedback_color = (0, 128, 0)
        else:
            feedback_text = f"Не совсем. Правильное слово: {correct}"
            feedback_color = (255, 0, 0)

        feedback_surf = small_font.render(feedback_text, True, feedback_color)
        screen.blit(feedback_surf, (400 - feedback_surf.get_width() // 2, 450))