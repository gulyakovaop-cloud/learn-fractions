"""Tests for the TASK9 question picker framework (Step 1: RandomStrategy)."""

import os
import sys
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
pygame.init()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.picker import QuestionItem, RandomStrategy
from core.game_manager import GameManager
from exercises.multiplication_exercise_num import MultiplicationExerciseNum


class TestQuestionItem(unittest.TestCase):
    def test_equality_and_hash(self):
        self.assertEqual(QuestionItem((2, 3)), QuestionItem((2, 3)))
        self.assertNotEqual(QuestionItem((2, 3)), QuestionItem((3, 2)))
        # Usable in sets/dicts (needed for future history tracking)
        self.assertEqual(len({QuestionItem((2, 3)), QuestionItem((2, 3))}), 1)


class TestRandomStrategy(unittest.TestCase):
    def test_pick_returns_universe_member(self):
        universe = [QuestionItem((2, 2)), QuestionItem((2, 3)), QuestionItem((3, 3))]
        strategy = RandomStrategy()
        for _ in range(20):
            self.assertIn(strategy.pick(universe), universe)


class TestMultiplicationUniverse(unittest.TestCase):
    def test_universe_contents(self):
        ex = MultiplicationExerciseNum(3)
        keys = {item.key for item in ex.get_question_universe()}
        self.assertEqual(keys, {(2, 2), (2, 3), (3, 2), (3, 3)})

    def test_generate_from_item(self):
        ex = MultiplicationExerciseNum(4)
        text, answer = ex.generate_question(QuestionItem((3, 4)))
        self.assertEqual(text, "What is 3 × 4 ?")
        self.assertEqual(answer, 12)
        self.assertIn(12, ex.options)
        self.assertEqual(len(ex.options), 4)

    def test_generate_without_item_still_works(self):
        ex = MultiplicationExerciseNum(3)
        _, answer = ex.generate_question()
        self.assertIn(answer, [4, 6, 9])


class TestGameManagerPickerWiring(unittest.TestCase):
    def test_picker_item_is_used(self):
        screen = pygame.Surface((1, 1))
        fonts = {"main": pygame.font.Font(None, 24)}

        class FixedPicker:
            def pick(self, universe):
                return QuestionItem((2, 3))

        ex = MultiplicationExerciseNum(3)
        gm = GameManager([ex], screen, fonts, picker=FixedPicker())
        gm.next_question()
        self.assertEqual(gm.correct_answer, 6)
        self.assertEqual(gm.question_text, "What is 2 × 3 ?")

    def test_exercise_without_universe_uses_legacy_path(self):
        screen = pygame.Surface((1, 1))
        fonts = {"main": pygame.font.Font(None, 24)}

        class LegacyExercise(MultiplicationExerciseNum):
            def get_question_universe(self):
                return None

        gm = GameManager([LegacyExercise(3)], screen, fonts)
        gm.next_question()
        self.assertIn(gm.correct_answer, [4, 6, 9])


if __name__ == "__main__":
    unittest.main()
