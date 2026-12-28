"""
Tests for Russian alphabet data and exercises.
"""

import unittest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from exercises.russian_alphabet_data import (
    get_all_letters,
    get_letter_by_id,
    validate_alphabet,
    RUSSIAN_ALPHABET,
    LETTER_BY_ID,
    LETTER_BY_UPPERCASE,
    LETTER_BY_LOWERCASE,
)


class TestRussianAlphabetData(unittest.TestCase):
    """Test the Russian alphabet data module."""
    
    def test_alphabet_has_33_letters(self):
        """Verify exactly 33 letters in the alphabet."""
        self.assertEqual(len(RUSSIAN_ALPHABET), 33)
    
    def test_all_letter_ids_unique(self):
        """Verify all letter IDs are unique."""
        ids = [letter.letter_id for letter in RUSSIAN_ALPHABET]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate letter IDs found")
    
    def test_all_uppercase_unique(self):
        """Verify all uppercase letters are unique."""
        uppercase = [letter.uppercase for letter in RUSSIAN_ALPHABET]
        self.assertEqual(len(uppercase), len(set(uppercase)), "Duplicate uppercase letters found")
    
    def test_all_lowercase_unique(self):
        """Verify all lowercase letters are unique."""
        lowercase = [letter.lowercase for letter in RUSSIAN_ALPHABET]
        self.assertEqual(len(lowercase), len(set(lowercase)), "Duplicate lowercase letters found")
    
    def test_get_letter_by_id(self):
        """Test looking up letters by ID."""
        letter_a = get_letter_by_id('a')
        self.assertEqual(letter_a.letter_id, 'a')
        self.assertEqual(letter_a.uppercase, 'А')
        self.assertEqual(letter_a.lowercase, 'а')
        
        letter_zh = get_letter_by_id('zh')
        self.assertEqual(letter_zh.letter_id, 'zh')
        self.assertEqual(letter_zh.uppercase, 'Ж')
        self.assertEqual(letter_zh.lowercase, 'ж')
    
    def test_get_letter_by_id_invalid(self):
        """Test that invalid letter ID raises KeyError."""
        with self.assertRaises(KeyError):
            get_letter_by_id('invalid_id')
    
    def test_validate_alphabet(self):
        """Test that validate_alphabet doesn't raise."""
        # Should not raise any exceptions
        validate_alphabet()
    
    def test_lookup_dictionaries(self):
        """Test that lookup dictionaries are populated correctly."""
        self.assertEqual(len(LETTER_BY_ID), 33)
        self.assertEqual(len(LETTER_BY_UPPERCASE), 33)
        self.assertEqual(len(LETTER_BY_LOWERCASE), 33)
        
        # Test lookups
        self.assertIn('А', LETTER_BY_UPPERCASE)
        self.assertIn('а', LETTER_BY_LOWERCASE)
        self.assertIn('a', LETTER_BY_ID)


if __name__ == '__main__':
    unittest.main()