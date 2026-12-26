"""Tests for the TASK9 question picker framework (Step 1: RandomStrategy)."""

import os
import sys
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
pygame.init()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.picker import QuestionItem, RandomStrategy, RoundRobinStrategy
from core.game_manager import GameManager
from exercises.multiplication_exercise_num import MultiplicationExerciseNum
from exercises.russian_letter_listening_exercise import RussianLetterListeningExercise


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


class TestAlphabetUniverse(unittest.TestCase):
    def setUp(self):
        self.ex = RussianLetterListeningExercise()

    def test_universe_has_all_33_letters(self):
        universe = self.ex.get_question_universe()
        self.assertEqual(len(universe), 33)
        self.assertEqual(len({i.key for i in universe}), 33)  # unique

    def test_generate_from_item(self):
        text, correct = self.ex.generate_question(QuestionItem(('letter', 'zh')))
        self.assertEqual(correct.letter_id, 'zh')
        self.assertEqual(correct.uppercase, 'Ж')
        self.assertEqual(len(self.ex._options), 4)
        self.assertIn(correct, self.ex._options)
        self.assertIsNotNone(self.ex._current_clip_path)

    def test_generate_without_item_still_works(self):
        _, correct = self.ex.generate_question()
        self.assertIsNotNone(correct.letter_id)


class TestRoundRobinStrategy(unittest.TestCase):
    def test_no_repeats_until_all_seen(self):
        universe = [QuestionItem((a, b)) for a in (2, 3) for b in (2, 3)]
        strategy = RoundRobinStrategy()
        first_cycle = [strategy.pick(universe) for _ in range(4)]
        self.assertEqual(len({i.key for i in first_cycle}), 4)  # all unique
        # next cycle also covers everything without repeats
        second_cycle = [strategy.pick(universe) for _ in range(4)]
        self.assertEqual(len({i.key for i in second_cycle}), 4)

    def test_order_is_shuffled_not_fixed(self):
        universe = [QuestionItem((a, b)) for a in range(2, 5) for b in range(2, 5)]
        orders = set()
        for _ in range(10):
            strategy = RoundRobinStrategy()
            orders.add(tuple(strategy.pick(universe).key for _ in range(len(universe))))
        # with 9 items, 10 fresh shuffles must not all be identical
        self.assertGreater(len(orders), 1)

    def test_queues_are_independent_per_universe(self):
        strategy = RoundRobinStrategy()
        small = [QuestionItem(k) for k in [(2, 2), (2, 3), (3, 2)]]
        big = [QuestionItem(k) for k in [(2, 2), (2, 3), (3, 2), (3, 3)]]
        strategy.pick(big)
        strategy.pick(big)
        # big's picks did not consume small's queue: first small pick is
        # from a fresh full cycle, and all 3 items come before any repeat
        cycle = [strategy.pick(small).key for _ in range(3)]
        self.assertEqual(len(set(cycle)), 3)

    def test_game_manager_default_picker_is_round_robin(self):
        screen = pygame.Surface((1, 1))
        fonts = {"main": pygame.font.Font(None, 24)}
        ex = MultiplicationExerciseNum(3)  # universe of 4 facts
        gm = GameManager([ex], screen, fonts)
        seen = set()
        for _ in range(4):
            gm.next_question()
            seen.add((ex.a, ex.b))
        self.assertEqual(len(seen), 4)  # all facts seen before any repeat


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
