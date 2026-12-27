"""
Tests for the Russian MissingLetter exercise window helpers and exercise logic.

Window/exercise logic is tested without Pygame services; rendering is not
exercised here.
"""

import sys
import os
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from exercises.russian_alphabet_data import get_all_letters, get_letter_by_id
from exercises.russian_missing_letter_window import (
    WINDOW_SIZE,
    generate_window,
    letter_index,
    pick_distractors,
    window_start,
)


class TestWindowHelpers(unittest.TestCase):

    def test_yo_is_seventh_letter(self):
        letters = get_all_letters()
        self.assertEqual(letters[6].letter_id, 'yo')
        self.assertEqual(letters[5].letter_id, 'e')
        self.assertEqual(letters[7].letter_id, 'zh')

    def test_window_contains_target_letter(self):
        for letter in get_all_letters():
            start = window_start(letter.letter_id)
            letters = get_all_letters()
            self.assertIn(letter.letter_id,
                          [l.letter_id for l in letters[start:start + WINDOW_SIZE]])

    def test_window_start_clamped_for_edges(self):
        letters = get_all_letters()
        # First letter: start at 0
        self.assertEqual(window_start('a'), 0)
        # Last letter: start at the last valid position
        self.assertEqual(window_start('ya'), len(letters) - WINDOW_SIZE)

    def test_generate_window_always_fills_slots(self):
        for letter in get_all_letters():
            display, missing_id = generate_window(letter.letter_id)
            self.assertEqual(len(display), WINDOW_SIZE)
            self.assertEqual(sum(1 for slot in display if slot is None), 1)
            shown = [l.letter_id for l in display if l is not None]
            self.assertEqual(len(shown), WINDOW_SIZE - 1)
            self.assertEqual(missing_id, letter.letter_id)

    def test_shift_changes_window_start(self):
        # Ы is in the middle, so shifting changes the window position
        base = window_start('y', shift=0)
        shifted = window_start('y', shift=1)
        self.assertNotEqual(base, shifted)

    def test_pick_distractors_outside_window(self):
        for _ in range(20):
            distractors = pick_distractors('g', 3)
            self.assertEqual(len(distractors), 3)
            index = letter_index('g')
            for d in distractors:
                self.assertNotEqual(d.letter_id, 'g')
                d_index = letter_index(d.letter_id)
                self.assertTrue(d_index < index - 2 or d_index > index + 2)


class TestMissingLetterExerciseLogic(unittest.TestCase):
    """Exercise logic tests without pygame rendering.

    The exercise module imports pygame only for key handling; pygame is
    imported here to keep unit tests lightweight but headless-safe.
    """

    @classmethod
    def setUpClass(cls):
        import pygame
        pygame.init()
        from exercises.russian_missing_letter_exercise import RussianMissingLetterExercise
        cls.exercise_cls = RussianMissingLetterExercise

    def test_universe_is_all_letters(self):
        ex = self.exercise_cls()
        universe = ex.get_question_universe()
        self.assertEqual(len(universe), 33)

    def test_question_generation_and_validation(self):
        ex = self.exercise_cls()
        text, correct = ex.generate_question()
        self.assertIsInstance(correct, object)
        self.assertEqual(len(ex._options), 4)
        ids = [o.letter_id for o in ex._options]
        self.assertEqual(len(set(ids)), 4)
        self.assertIn(correct.letter_id, ids)

        ok, score = ex.validate_guess(correct)
        self.assertTrue(ok)
        self.assertEqual(score, 1.0)

    def test_wrong_answer_shifts_window(self):
        ex = self.exercise_cls()
        item = ex.get_question_universe()[10]
        ex.generate_question(item)
        first_shift = ex._window_shift
        wrong = next(o for o in ex._options
                     if o.letter_id != ex._correct_answer.letter_id)
        ok, score = ex.validate_guess(wrong)
        self.assertFalse(ok)
        self.assertEqual(score, 0.0)
        self.assertEqual(ex._window_shift, first_shift + 1)

        # Regenerate: same letter, but window shifted
        ex.generate_question(item)
        self.assertEqual(ex._correct_answer, get_letter_by_id(item.key[1]))
        self.assertEqual(ex._window_shift, first_shift + 1)

    def test_correct_answer_resets_shift(self):
        ex = self.exercise_cls()
        item = ex.get_question_universe()[5]
        ex.generate_question(item)
        ex.validate_guess(ex._correct_answer)
        self.assertEqual(ex._window_shift, 0)


if __name__ == '__main__':
    unittest.main()