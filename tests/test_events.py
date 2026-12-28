"""Tests for Event Translation (core/events.py) and the unified
handle_input(normalized event) interface on exercises.

Normalized events are plain tuples, so exercise input tests run without
any pygame display; pygame is only needed to build fake platform events
for the translation table itself.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pygame

from core.events import translate
from exercises.number_line_exercise import NumberLineExercise
from exercises.russian_letter_listening_exercise import RussianLetterListeningExercise
from exercises.russian_missing_letter_exercise import RussianMissingLetterExercise
from exercises.russian_sentence_words_exercise import RussianSentenceWordsExercise


class TestEventTranslation(unittest.TestCase):
    """The translation table: platform events in, Normalized Events out."""

    def _key(self, key_name):
        # pygame names single characters lowercase (K_a) and words uppercase (K_SPACE)
        attr = f'K_{key_name}' if len(key_name) == 1 else f'K_{key_name.upper()}'
        return pygame.event.Event(pygame.KEYDOWN, key=getattr(pygame, attr))

    def test_mouse_becomes_click(self):
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(123, 456))
        self.assertEqual(translate(event), ("click", 123, 456))

    def test_digit_keys_select(self):
        self.assertEqual(translate(self._key('1')), ("select", 1))
        self.assertEqual(translate(self._key('4')), ("select", 4))

    def test_letter_keys_fold_into_select(self):
        # A/B/C/D name the same select action as 1/2/3/4
        self.assertEqual(translate(self._key('a')), ("select", 1))
        self.assertEqual(translate(self._key('d')), ("select", 4))

    def test_confirm_keys(self):
        self.assertEqual(translate(self._key('space')), ("confirm",))
        self.assertEqual(translate(self._key('return')), ("confirm",))

    def test_unrecognized_input_translates_to_none(self):
        self.assertIsNone(translate(self._key('left')))
        self.assertIsNone(translate(pygame.event.Event(pygame.QUIT)))


class TestExerciseInputViaNormalizedEvents(unittest.TestCase):
    """Exercises answer handle_input(normalized event) with no display."""

    def test_listening_select_returns_option_letter(self):
        ex = RussianLetterListeningExercise()
        ex.generate_question()
        guess = ex.handle_input(("select", 2))
        self.assertIn(guess, ex._options)

    def test_listening_click_on_option_returns_that_option(self):
        ex = RussianLetterListeningExercise()
        ex.generate_question()
        x, y, w, h = ex._option_rects[3]
        self.assertIs(ex.handle_input(("click", x + w // 2, y + h // 2)),
                      ex._options[3])

    def test_click_outside_options_is_not_a_guess(self):
        ex = RussianMissingLetterExercise()
        ex.generate_question()
        self.assertIsNone(ex.handle_input(("click", 0, 0)))

    def test_missing_letter_select_and_shift_behavior_unchanged(self):
        ex = RussianMissingLetterExercise()
        ex.generate_question()
        wrong = next(o for o in ex._options
                     if o.letter_id != ex._correct_answer.letter_id)
        shift_before = ex._window_shift
        ex.validate_guess(ex.handle_input(("select", ex._options.index(wrong) + 1)))
        self.assertEqual(ex._window_shift, shift_before + 1)

    def test_sentence_words_select_returns_word(self):
        ex = RussianSentenceWordsExercise()
        ex.generate_question()
        guess = ex.handle_input(("select", 1))
        self.assertIn(guess, ex._options)

    def test_confirm_is_not_an_exercise_guess(self):
        ex = RussianSentenceWordsExercise()
        ex.generate_question()
        self.assertIsNone(ex.handle_input(("confirm",)))

    def test_number_line_click_maps_to_value(self):
        ex = NumberLineExercise()
        ex.generate_question()
        mid = (ex.LINE_START_X + ex.LINE_END_X) // 2
        guess = ex.handle_input(("click", mid, 200))
        self.assertAlmostEqual(guess, 0.5)


if __name__ == '__main__':
    unittest.main()
