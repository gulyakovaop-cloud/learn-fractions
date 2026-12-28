"""Tests for the TASK12 exercise settings: registry and JSON config."""

import os
import sys
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json

import core.registry
from core.registry import build, build_all, catalog_keys
from exercises.number_line_exercise import NumberLineExercise
from core.exercise_config import load, save
from core.settings_ui import apply_row_click, enabled_keys, new_settings_state


class TestRegistry(unittest.TestCase):
    def test_build_all_returns_constructible_exercises_without_crashing(self):
        # Broken catalog entries are skipped (see skip test below), so the
        # result may be smaller than the catalog — but never raises.
        exercises = build_all()
        self.assertLessEqual(len(exercises), len(catalog_keys()))
        self.assertGreater(len(exercises), 0)
        for ex in exercises:
            self.assertIsInstance(ex.get_type(), str)

    def test_build_returns_only_enabled(self):
        exercises = build({"russian_missing_letter"})
        self.assertEqual([ex.get_type() for ex in exercises],
                         ["russian_missing_letter"])

    def test_build_empty_set_returns_empty_list(self):
        self.assertEqual(build(set()), [])

    def test_catalog_keys_are_unique(self):
        keys = catalog_keys()
        self.assertEqual(len(keys), len(set(keys)))

    def test_build_skips_exercises_that_fail_to_construct(self):
        # A broken catalog entry (e.g. bad data file) must not crash the
        # whole game; it is skipped with a warning.
        def broken():
            raise ValueError("bad data file")

        saved = core.registry._catalog
        core.registry._catalog = lambda: [("ok", lambda: NumberLineExercise()),
                                     ("broken", broken)]
        try:
            exercises = build_all()
        finally:
            core.registry._catalog = saved
        self.assertEqual(len(exercises), 1)
        self.assertEqual(exercises[0].get_type(), "number_line")


class TestConfigFile(unittest.TestCase):
    def test_missing_file_all_enabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            self.assertEqual(load(path), set(catalog_keys()))

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            save({"russian_missing_letter", "number_line"}, path)
            self.assertEqual(load(path), {"russian_missing_letter", "number_line"})

    def test_unknown_id_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            save({"number_line"}, path)
            with open(path) as f:
                data = json.load(f)
            data["enabled"].append("some_future_exercise")
            with open(path, "w") as f:
                json.dump(data, f)
            self.assertEqual(load(path), {"number_line"})

    def test_invalid_json_all_enabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            with open(path, "w") as f:
                f.write("{not valid json")
            self.assertEqual(load(path), set(catalog_keys()))

    def test_saved_file_is_sorted(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            save({"russian_sentence_words", "number_line"}, path)
            with open(path) as f:
                data = json.load(f)
            self.assertEqual(data["enabled"], ["number_line", "russian_sentence_words"])


class TestSettingsToggle(unittest.TestCase):
    def test_new_state_defaults_all_enabled(self):
        state = new_settings_state(catalog_keys())
        self.assertTrue(all(state.values()))

    def test_new_state_defaults_keys_the_config_never_knew_about_to_on(self):
        # A saved config from an older version could not know about
        # "brand_new_exercise"; the UI must still show it enabled.
        keys = ["old_exercise", "brand_new_exercise"]
        state = new_settings_state(
            keys,
            saved_enabled={"old_exercise"},
            known_when_saved={"old_exercise"})
        self.assertTrue(state["brand_new_exercise"])
        self.assertTrue(state["old_exercise"])

    def test_new_state_off_for_known_keys_not_in_saved_config(self):
        keys = ["a", "b"]
        state = new_settings_state(keys, saved_enabled={"a"},
                                   known_when_saved={"a", "b"})
        self.assertFalse(state["b"])

    def test_row_click_toggles_row(self):
        keys = ["a", "b", "c"]
        state = new_settings_state(keys)
        updated = apply_row_click(state, keys, row=1)
        self.assertFalse(updated["b"])
        self.assertTrue(updated["a"] and updated["c"])
        # Original state is not mutated
        self.assertTrue(state["b"])

    def test_row_click_out_of_range_is_noop(self):
        keys = ["a", "b"]
        state = new_settings_state(keys)
        self.assertEqual(apply_row_click(state, keys, row=5), state)

    def test_enabled_keys_returns_only_ticked(self):
        keys = ["a", "b", "c"]
        state = new_settings_state(keys)
        state = apply_row_click(state, keys, row=0)
        state = apply_row_click(state, keys, row=2)
        self.assertEqual(enabled_keys(state), {"b"})


class TestSettingsScreenRender(unittest.TestCase):
    """Headless smoke test: the settings screen renders and toggles."""

    def setUp(self):
        import pygame
        pygame.init()
        self.screen = pygame.display.set_mode((800, 600))
        self.fonts = {'main': pygame.font.Font(None, 36),
                      'small': pygame.font.Font(None, 24)}
        from core.game_manager import GameManager
        self.gm = GameManager([], self.screen, self.fonts)

    def test_settings_screen_renders_without_crash(self):
        self.gm.open_settings()
        self.gm.render()  # must not raise

    def test_click_on_row_toggles_that_exercise(self):
        self.gm.open_settings()
        keys = catalog_keys()
        row = self.gm._settings_row_for_click(100, 100)
        self.assertIsNotNone(row)
        self.gm.handle_input(("click", 100, 100))
        self.assertFalse(self.gm.settings_state[keys[row]])
        self.gm.render()  # must not raise after toggle

    def test_done_saves_config_and_closes(self):
        import tempfile
        from core import exercise_config
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            original = exercise_config.DEFAULT_CONFIG_PATH
            exercise_config.DEFAULT_CONFIG_PATH = path
            try:
                self.gm.config_path = path
                self.gm.open_settings()
                self.gm.handle_input(("click",) + self.gm._settings_done_click_pos())
                self.assertFalse(self.gm.settings_open)
                self.assertEqual(load(path), enabled_keys(self.gm.settings_state))
            finally:
                exercise_config.DEFAULT_CONFIG_PATH = original


if __name__ == "__main__":
    unittest.main()