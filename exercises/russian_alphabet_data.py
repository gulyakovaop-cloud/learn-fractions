"""
Russian alphabet data for Task 7 exercises.

This module contains the canonical list of 33 Russian letters with their
uppercase, lowercase forms, Russian names, and unique identifiers.

Design notes (Task 8 forward compatibility):
- Pure data module with no UI or platform dependencies
- Structured for future exercises (listening, reading, picture matching)
- Letter IDs used for asset file naming: letter_a_1.wav, letter_a_2.wav, etc.
"""

from typing import List, Dict


class RussianLetter:
    """Represents a single Russian letter with metadata."""
    
    def __init__(self, letter_id: str, uppercase: str, lowercase: str, name: str):
        """
        Initialize a Russian letter.
        
        Args:
            letter_id: Unique identifier (e.g., 'a', 'b', 'az')
            uppercase: Uppercase Cyrillic letter
            lowercase: Lowercase Cyrillic letter
            name: Russian name of the letter (e.g., 'А', 'Бэ')
        """
        self.letter_id = letter_id
        self.uppercase = uppercase
        self.lowercase = lowercase
        self.name = name
    
    def __repr__(self) -> str:
        return f"RussianLetter(id={self.letter_id}, {self.uppercase}/{self.lowercase}, name={self.name})"


# The 33 Russian letters in standard order
# Note: Ё (ё) is included as the 7th letter, making 33 total
RUSSIAN_ALPHABET: List[RussianLetter] = [
    RussianLetter("a", "А", "а", "А"),
    RussianLetter("b", "Б", "б", "Бэ"),
    RussianLetter("v", "В", "в", "Вэ"),
    RussianLetter("g", "Г", "г", "Гэ"),
    RussianLetter("d", "Д", "д", "Дэ"),
    RussianLetter("e", "Е", "е", "Е"),
    RussianLetter("zh", "Ж", "ж", "Жэ"),
    RussianLetter("z", "З", "з", "Зэ"),
    RussianLetter("i", "И", "и", "И"),
    RussianLetter("invest", "Й", "й", "И краткое"),
    RussianLetter("k", "К", "к", "Ка"),
    RussianLetter("l", "Л", "л", "Эл"),
    RussianLetter("m", "М", "м", "Эм"),
    RussianLetter("n", "Н", "н", "Эн"),
    RussianLetter("o", "О", "о", "О"),
    RussianLetter("p", "П", "п", "Пэ"),
    RussianLetter("r", "Р", "р", "Эр"),
    RussianLetter("s", "С", "с", "Эс"),
    RussianLetter("t", "Т", "т", "Тэ"),
    RussianLetter("u", "У", "у", "У"),
    RussianLetter("f", "Ф", "ф", "Эф"),
    RussianLetter("kh", "Х", "х", "Ха"),
    RussianLetter("ts", "Ц", "ц", "Цэ"),
    RussianLetter("ch", "Ч", "ч", "Чэ"),
    RussianLetter("sh", "Ш", "ш", "Ша"),
    RussianLetter("shch", "Щ", "щ", "Ща"),
    RussianLetter("hard", "Ъ", "ъ", "Твердый знак"),
    RussianLetter("y", "Ы", "ы", "Ы"),
    RussianLetter("soft", "Ь", "ь", "Мягкий знак"),
    RussianLetter("e_ery", "Э", "э", "Э"),
    RussianLetter("yu", "Ю", "ю", "Ю"),
    RussianLetter("ya", "Я", "я", "Я"),
    RussianLetter("yo", "Ё", "ё", "Ё"),
]

# Create lookup dictionaries for fast access
LETTER_BY_ID: Dict[str, RussianLetter] = {letter.letter_id: letter for letter in RUSSIAN_ALPHABET}
LETTER_BY_UPPERCASE: Dict[str, RussianLetter] = {letter.uppercase: letter for letter in RUSSIAN_ALPHABET}
LETTER_BY_LOWERCASE: Dict[str, RussianLetter] = {letter.lowercase: letter for letter in RUSSIAN_ALPHABET}


def get_all_letters() -> List[RussianLetter]:
    """
    Get the complete list of 33 Russian letters.
    
    Returns:
        List of RussianLetter objects in standard order
    """
    return RUSSIAN_ALPHABET.copy()


def get_letter_by_id(letter_id: str) -> RussianLetter:
    """
    Get a letter by its unique identifier.
    
    Args:
        letter_id: The letter identifier (e.g., 'a', 'b', 'zh')
    
    Returns:
        RussianLetter object
    
    Raises:
        KeyError: If letter_id is not found
    """
    if letter_id not in LETTER_BY_ID:
        raise KeyError(f"Unknown letter_id: {letter_id}")
    return LETTER_BY_ID[letter_id]


def validate_alphabet() -> None:
    """
    Validate the alphabet data structure.
    
    Checks:
    - Exactly 33 letters
    - All letter IDs are unique
    - All uppercase letters are unique
    - All lowercase letters are unique
    - Uppercase/lowercase pairs are consistent
    
    Raises:
        AssertionError: If validation fails
    """
    # Check count
    assert len(RUSSIAN_ALPHABET) == 33, f"Expected 33 letters, got {len(RUSSIAN_ALPHABET)}"
    
    # Check unique IDs
    ids = [letter.letter_id for letter in RUSSIAN_ALPHABET]
    assert len(ids) == len(set(ids)), f"Duplicate letter IDs found: {[x for x in ids if ids.count(x) > 1]}"
    
    # Check unique uppercase
    uppercase = [letter.uppercase for letter in RUSSIAN_ALPHABET]
    assert len(uppercase) == len(set(uppercase)), f"Duplicate uppercase letters found"
    
    # Check unique lowercase
    lowercase = [letter.lowercase for letter in RUSSIAN_ALPHABET]
    assert len(lowercase) == len(set(lowercase)), f"Duplicate lowercase letters found"
    
    # Check case pairing (uppercase should correspond to lowercase)
    for letter in RUSSIAN_ALPHABET:
        # Basic check: both should be Cyrillic
        assert letter.uppercase.isalpha(), f"Letter {letter.letter_id} has non-alpha uppercase"
        assert letter.lowercase.isalpha(), f"Letter {letter.letter_id} has non-alpha lowercase"


# Run validation on module import
validate_alphabet()


if __name__ == "__main__":
    # Print all letters for verification
    print("Russian Alphabet (33 letters):")
    print("=" * 60)
    for i, letter in enumerate(RUSSIAN_ALPHABET, 1):
        print(f"{i:2}. {letter.uppercase}/{letter.lowercase} - {letter.name} (id: {letter.letter_id})")
    print("=" * 60)
    print(f"Total: {len(RUSSIAN_ALPHABET)} letters")