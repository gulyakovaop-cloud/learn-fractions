"""
Tests for GameManager health system and endgame transitions.
"""

import unittest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pygame
from core.game_manager import GameManager
from exercises.multiplication_exercise_num import MultiplicationExerciseNum


class TestHealthSystem(unittest.TestCase):
    """Test the health/progress system in GameManager."""
    
    def setUp(self):
        """Set up test fixtures."""
        pygame.init()
        self.screen = pygame.display.set_mode((800, 600))
        self.fonts = {'main': pygame.font.Font(None, 36), 'small': pygame.font.Font(None, 24)}
        self.exercises = [MultiplicationExerciseNum(3)]
        self.gm = GameManager(self.exercises, self.screen, self.fonts)
    
    def test_initial_health(self):
        """Test that health starts at 50%."""
        self.assertEqual(self.gm.health, 50.0)
        self.assertIsNone(self.gm.endgame_state)
    
    def test_health_increases_on_correct(self):
        """Test that health increases by 10% on correct answer."""
        initial_health = self.gm.health
        self.gm._update_health(is_correct=True, guess=None)
        self.assertEqual(self.gm.health, initial_health + 10.0)
    
    def test_health_decreases_on_incorrect(self):
        """Test that health decreases by 10% on incorrect answer."""
        initial_health = self.gm.health
        self.gm._update_health(is_correct=False, guess="wrong")
        self.assertEqual(self.gm.health, initial_health - 10.0)
    
    def test_health_clamped_at_max(self):
        """Test that health doesn't exceed 100%."""
        self.gm.health = 95.0
        self.gm._update_health(is_correct=True, guess=None)
        self.assertEqual(self.gm.health, 100.0)
        self.assertEqual(self.gm.endgame_state, 'complete')
    
    def test_health_clamped_at_min(self):
        """Test that health doesn't go below 0%."""
        self.gm.health = 5.0
        self.gm._update_health(is_correct=False, guess="wrong")
        self.assertEqual(self.gm.health, 0.0)
        self.assertEqual(self.gm.endgame_state, 'try_again')
    
    def test_endgame_complete_at_100(self):
        """Test that reaching 100% triggers 'complete' endgame."""
        self.gm.health = 90.0
        self.gm._update_health(is_correct=True, guess=None)
        self.assertEqual(self.gm.health, 100.0)
        self.assertEqual(self.gm.endgame_state, 'complete')
    
    def test_endgame_try_again_at_0(self):
        """Test that reaching 0% triggers 'try_again' endgame."""
        self.gm.health = 10.0
        self.gm._update_health(is_correct=False, guess="wrong")
        self.assertEqual(self.gm.health, 0.0)
        self.assertEqual(self.gm.endgame_state, 'try_again')
    
    def test_endgame_cleared_when_health_normal(self):
        """Test that endgame state is cleared when health is in normal range."""
        self.gm.health = 100.0
        self.gm.endgame_state = 'complete'
        self.gm.health = 50.0
        self.gm._check_endgame()
        self.assertIsNone(self.gm.endgame_state)
    
    def test_reset_session(self):
        """Test that reset_session restores initial state."""
        self.gm.health = 100.0
        self.gm.endgame_state = 'complete'
        self.gm.incorrect_letters = ['a', 'b', 'c']
        
        self.gm.reset_session()
        
        self.assertEqual(self.gm.health, 50.0)
        self.assertIsNone(self.gm.endgame_state)
        self.assertEqual(self.gm.incorrect_letters, [])
    
    def test_incorrect_letters_tracking(self):
        """Test that incorrect answers are tracked for review."""
        self.gm.next_question()
        correct = self.gm.correct_answer
        
        # Make an incorrect guess
        self.gm._update_health(is_correct=False, guess="wrong")
        
        # Should have tracked the correct answer
        self.assertEqual(len(self.gm.incorrect_letters), 1)
        self.assertIn(str(correct), self.gm.incorrect_letters)
    
    def test_incorrect_letters_max_5(self):
        """Test that only up to 5 incorrect answers are tracked."""
        for i in range(10):
            self.gm._update_health(is_correct=False, guess=f"wrong_{i}")
        
        # Should only track up to 5
        self.assertLessEqual(len(self.gm.incorrect_letters), 5)


if __name__ == '__main__':
    unittest.main()