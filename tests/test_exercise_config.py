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

    def test_new_state_off_for_keys_absent_from_saved_config(self):
        # A saved config records its full enabled set, so a key missing
        # from it means the user turned it off.
        keys = ["a", "b"]
        state = new_settings_state(keys, saved_enabled={"a"})
        self.assertFalse(state["b"])
        self.assertTrue(state["a"])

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
        # Isolate from the real data/config.json
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.gm.config_path = os.path.join(self._tmp.name, "config.json")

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
            self.gm.config_path = path
            self.gm.open_settings()
            self.gm.handle_input(("click",) + self.gm._settings_done_click_pos())
            self.assertFalse(self.gm.settings_open)
            self.assertEqual(load(path), enabled_keys(self.gm.settings_state))

    def test_real_pygame_click_toggles_row(self):
        # The game loop passes pygame events, not tuples: clicks must work
        # through translate() as well.
        import pygame
        self.gm.open_settings()
        keys = catalog_keys()
        row_rect = self.gm._settings_row_rect(3)
        ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN,
                                pos=(row_rect.centerx, row_rect.centery))
        self.gm.handle_input(ev)
        self.assertFalse(self.gm.settings_state[keys[3]])

    def test_closing_with_all_off_keeps_settings_open_and_saves_empty(self):
        import tempfile
        self.gm.config_path = os.path.join(tempfile.mkdtemp(), "config.json")
        self.gm.open_settings()
        for i in range(len(catalog_keys())):
            r = self.gm._settings_row_rect(i)
            self.gm.handle_input(("click", r.centerx, r.centery))
        self.gm.handle_input(("click",) + self.gm._settings_done_click_pos())
        self.assertTrue(self.gm.settings_open)  # nothing to play: stays open
        self.assertEqual(load(self.gm.config_path), set())

    def test_closing_rebuilds_exercise_list_from_toggles(self):
        import tempfile
        self.gm.config_path = os.path.join(tempfile.mkdtemp(), "config.json")
        self.gm.open_settings()
        # Untick everything except russian_missing_letter, then Done
        for i, key in enumerate(catalog_keys()):
            if key != "russian_missing_letter":
                r = self.gm._settings_row_rect(i)
                self.gm.handle_input(("click", r.centerx, r.centery))
        self.gm.handle_input(("click",) + self.gm._settings_done_click_pos())
        self.assertEqual([ex.get_type() for ex in self.gm.exercises],
                         ["russian_missing_letter"])


if __name__ == "__main__":
    unittest.main()