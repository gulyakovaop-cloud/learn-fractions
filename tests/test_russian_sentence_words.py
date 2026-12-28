"""
Tests for the Russian Sentence Words exercise (TASK10).

Part 1 validates every sentence in the data file against the spec rules
(spec/TASK10-RussianSentenceWords.md) — run this after every data-file edit.
Part 2 tests the exercise logic without pygame rendering.
"""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from exercises.russian_sentence_words_data import (
    DATA_FILE,
    DISTRACTOR_COUNT,
    MAX_SENTENCE_WORDS,
    MAX_WORD_LEN,
    MIN_SENTENCE_WORDS,
    MIN_WORD_LEN,
    RussianSentence,
    load_sentences,
)


class TestDataFileRules(unittest.TestCase):
    """Every sentence in the shipped data file must satisfy the spec rules."""

    def setUp(self):
        self.sentences = load_sentences(DATA_FILE)

    def test_at_least_the_review_batch(self):
        self.assertGreaterEqual(len(self.sentences), 10)

    def test_all_sentences_follow_rules(self):
        for s in self.sentences:
            with self.subTest(sentence=s.sentence_id):
                self.assertTrue(
                    MIN_SENTENCE_WORDS <= len(s.words) <= MAX_SENTENCE_WORDS)
                for w in s.words + s.distractors:
                    self.assertTrue(MIN_WORD_LEN <= len(w) <= MAX_WORD_LEN)
                    self.assertTrue(w.isalpha())
                    self.assertTrue(all('\u0400' <= c <= '\u04FF' for c in w))
                self.assertTrue(0 <= s.hide < len(s.words))
                self.assertEqual(len(s.distractors), DISTRACTOR_COUNT)
                words_lower = {w.lower() for w in s.words}
                self.assertFalse(words_lower & {d.lower() for d in s.distractors})

    def test_ids_unique(self):
        ids = [s.sentence_id for s in self.sentences]
        self.assertEqual(len(set(ids)), len(ids))

    def test_display_text_hides_only_one_word(self):
        s = self._make(words=["Мама", "кашу", "дала"], hide=1,
                       distractors=["пел", "спал", "бегал"])
        self.assertEqual(s.display_text(), "Мама ______ дала.")

    def test_options_are_four_distinct_words(self):
        s = self._make(words=["Мама", "кашу", "дала"], hide=0,
                       distractors=["папа", "торт", "зима"])
        options = s.options()
        self.assertEqual(len(options), 4)
        self.assertEqual(len(set(options)), 4)
        self.assertIn(s.hidden_word, options)

    @staticmethod
    def _make(words, hide, distractors):
        return RussianSentence('t001', words, hide, distractors)


class TestLoaderValidation(unittest.TestCase):
    """The loader must fail fast on malformed data."""

    def test_missing_file_raises(self):
        with self.assertRaises(ValueError):
            load_sentences('/nonexistent/sentences.json')

    def _write(self, sentences):
        fd, path = tempfile.mkstemp(suffix='.json')
        self.addCleanup(os.remove, path)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump({'sentences': sentences}, f, ensure_ascii=False)
        return path

    def _good(self, **overrides):
        row = {'id': 's001', 'words': ['Мама', 'кашу', 'дала', 'коту'],
               'hide': 0, 'distractors': ['папа', 'торт', 'зима']}
        row.update(overrides)
        return row

    def test_valid_row_loads(self):
        path = self._write([self._good()])
        sentences = load_sentences(path)
        self.assertEqual(len(sentences), 1)

    def test_too_few_words_rejected(self):
        path = self._write([self._good(words=['Мама', 'ела'])])
        with self.assertRaises(ValueError):
            load_sentences(path)

    def test_too_long_word_rejected(self):
        path = self._write([self._good(words=['Мама', 'прекраснейшая', 'дала', 'коту'])])
        with self.assertRaises(ValueError):
            load_sentences(path)

    def test_latin_word_rejected(self):
        path = self._write([self._good(distractors=['mom', 'торт', 'зима'])])
        with self.assertRaises(ValueError):
            load_sentences(path)

    def test_hide_out_of_range_rejected(self):
        path = self._write([self._good(hide=9)])
        with self.assertRaises(ValueError):
            load_sentences(path)

    def test_wrong_distractor_count_rejected(self):
        path = self._write([self._good(distractors=['папа', 'торт'])])
        with self.assertRaises(ValueError):
            load_sentences(path)

    def test_distractor_in_sentence_rejected(self):
        path = self._write([self._good(distractors=['Мама', 'торт', 'зима'])])
        with self.assertRaises(ValueError):
            load_sentences(path)

    def test_duplicate_ids_rejected(self):
        path = self._write([self._good(), self._good()])
        with self.assertRaises(ValueError):
            load_sentences(path)

    def test_invalid_sentence_is_skipped_not_fatal(self):
        # One bad card must not kill the whole exercise; it is skipped
        # with a warning while the good sentences still load.
        path = self._write([self._good(), self._good(words=['Мама', 'ела']),
                            self._good(id='s002')])
        sentences = load_sentences(path)
        self.assertEqual([s.sentence_id for s in sentences], ['s001', 's002'])

    def test_all_sentences_invalid_raises(self):
        # If nothing valid remains, the exercise cannot run: fail fast.
        path = self._write([self._good(words=['Мама', 'ела']),
                            self._good(id='s002', words=['Папа', 'спал'])])
        with self.assertRaises(ValueError):
            load_sentences(path)


class TestSentenceWordsExerciseLogic(unittest.TestCase):
    """Exercise logic tests without pygame rendering."""

    @classmethod
    def setUpClass(cls):
        import pygame
        pygame.init()
        from exercises.russian_sentence_words_exercise import RussianSentenceWordsExercise
        cls.exercise_cls = RussianSentenceWordsExercise

    def _exercise(self):
        sentences = load_sentences(DATA_FILE)
        return self.exercise_cls(sentences)

    def test_universe_has_one_item_per_sentence(self):
        ex = self._exercise()
        universe = ex.get_question_universe()
        self.assertEqual(len(universe), len(ex._sentences))
        self.assertEqual(len(set(universe)), len(universe))

    def test_question_generation_and_validation(self):
        ex = self._exercise()
        text, correct = ex.generate_question()
        self.assertEqual(text, ex.INSTRUCTION)
        self.assertEqual(len(ex._options), 4)
        self.assertEqual(len(set(ex._options)), 4)
        self.assertIn(correct, ex._options)
        # The sentence display must contain the gap, not the hidden word
        self.assertIn('______', ex._current_sentence.display_text())

        ok, score = ex.validate_guess(correct)
        self.assertTrue(ok)
        self.assertEqual(score, 1.0)

    def test_wrong_answer_scores_zero(self):
        ex = self._exercise()
        ex.generate_question()
        wrong = next(o for o in ex._options if o != ex._correct_answer)
        ok, score = ex.validate_guess(wrong)
        self.assertFalse(ok)
        self.assertEqual(score, 0.0)

    def test_question_for_specific_sentence_item(self):
        ex = self._exercise()
        target = ex._sentences[3]
        from core.picker import QuestionItem
        ex.generate_question(QuestionItem(('sentence', target.sentence_id)))
        self.assertEqual(ex._current_sentence.sentence_id, target.sentence_id)
        self.assertEqual(ex._correct_answer, target.hidden_word)

    def test_click_outside_options_is_not_a_guess(self):
        ex = self._exercise()
        ex.generate_question()
        # GameManager owns guess gating; the exercise just answers events
        self.assertIsNone(ex.handle_input(("click", 0, 0)))


if __name__ == '__main__':
    unittest.main()