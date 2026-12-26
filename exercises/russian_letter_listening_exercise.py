"""
Russian Letter Listening Exercise.

Learner hears a Russian letter name and picks the matching letter from 4 options.
Audio is the only stimulus - no Russian text shown until after answering.

Task 8 forward compatibility:
- Uses tuple-based layout (x, y, w, h) instead of pygame.Rect
- No direct pygame imports in question generation or validation
- Platform-agnostic design for future web adapter
"""

import random
import os
import glob
from typing import Tuple, Any, List, Optional, Dict
import pygame

from core.exercise import Exercise
from core.picker import QuestionItem
from exercises.russian_alphabet_data import RussianLetter, get_all_letters, get_letter_by_id


class RussianLetterListeningExercise(Exercise):
    """
    Listening exercise: hear a letter name, pick the matching letter.
    
    Flow:
    1. Generate a random letter and 3 distractors
    2. Play the letter name audio
    3. Show 4 letter options (clickable or press 1-4)
    4. Validate selection
    5. Show feedback and correct answer
    """
    
    def __init__(self, audio_base_dir: Optional[str] = None):
        """
        Initialize the listening exercise.
        
        Args:
            audio_base_dir: Base directory for audio files. If None, uses default.
        """
        self._question_text = ""
        self._correct_answer = None
        self._current_letter: Optional[RussianLetter] = None
        self._options: List[RussianLetter] = []
        self._option_rects: List[Tuple[int, int, int, int]] = []  # (x, y, w, h) tuples
        self._audio_loaded: Dict[str, str] = {}  # letter_id -> clip_path
        self._current_clip_path: Optional[str] = None
        self.guess_made = False  # Tracked per-exercise so GameManager can gate repeat guesses
        
        # Set up audio directory
        if audio_base_dir is None:
            # Go up from exercises/ to project root, then into data/
            project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
            audio_base_dir = os.path.join(
                project_root, 'data', 'exercises', 'russian_listening', 'audio'
            )
        self.audio_base_dir = os.path.abspath(audio_base_dir)
        
        # Layout constants (tuple-based for Task 8 compatibility)
        self.OPTION_WIDTH = 120
        self.OPTION_HEIGHT = 120
        self.OPTION_SPACING = 40
        self.START_Y = 300
        
        # Load available audio files
        self._load_available_audio()
    
    def _load_available_audio(self) -> None:
        """Load available audio files and map them to letters."""
        if not os.path.isdir(self.audio_base_dir):
            # Fail-fast: audio directory must exist
            raise RuntimeError(
                f"Audio directory not found: {self.audio_base_dir}\n"
                "Please create the directory and add letter-name audio files.\n"
                "See data/README.md for requirements."
            )
        
        # Check each letter has at least one audio file
        for letter in get_all_letters():
            pattern = f"letter_{letter.letter_id}_*.wav"
            matches = glob.glob(os.path.join(self.audio_base_dir, pattern))
            if not matches:
                raise RuntimeError(
                    f"No audio files found for letter '{letter.uppercase}' (id: {letter.letter_id}).\n"
                    f"Expected files matching: {pattern}\n"
                    f" in directory: {self.audio_base_dir}"
                )
            # Store first match (could be extended to pick randomly)
            self._audio_loaded[letter.letter_id] = matches[0]
    
    def get_question_universe(self) -> List[QuestionItem]:
        """All 33 letters (TASK9); the framework picker chooses which to ask."""
        return [QuestionItem(('letter', letter.letter_id)) for letter in get_all_letters()]

    def generate_question(self, item: Optional[QuestionItem] = None) -> Tuple[str, Any]:
        """
        Generate a new listening question.

        Args:
            item: QuestionItem with key ('letter', letter_id) picked by the
                  framework; if None, picks a random letter (legacy behavior).

        Returns:
            Tuple of (question_text, correct_answer_letter)
        """
        all_letters = get_all_letters()
        if item is not None:
            self._current_letter = get_letter_by_id(item.key[1])
        else:
            self._current_letter = random.choice(all_letters)
        self._correct_answer = self._current_letter
        
        # Pick 3 distractors (prefer visually similar letters if possible)
        # For Phase 1, just pick random different letters
        other_letters = [l for l in all_letters if l.letter_id != self._current_letter.letter_id]
        distractors = random.sample(other_letters, 3)
        
        # Combine and shuffle options
        self._options = distractors + [self._current_letter]
        random.shuffle(self._options)
        self.guess_made = False
        
        # Calculate option positions (2x2 grid)
        self._calculate_option_layout()
        
        # Select audio file for this letter
        self._current_clip_path = self._audio_loaded[self._current_letter.letter_id]
        
        # Question text (for logging; not shown on screen)
        self._question_text = f"Listen and identify the letter"
        
        return self._question_text, self._correct_answer
    
    def _calculate_option_layout(self) -> None:
        """Calculate positions for the 4 options in a 2x2 grid."""
        self._option_rects = []
        
        # 2x2 grid layout
        total_width = 2 * self.OPTION_WIDTH + self.OPTION_SPACING
        start_x = 400 - total_width // 2  # Center horizontally
        
        for i in range(4):
            row = i // 2
            col = i % 2
            
            x = start_x + col * (self.OPTION_WIDTH + self.OPTION_SPACING)
            y = self.START_Y + row * (self.OPTION_HEIGHT + self.OPTION_SPACING)
            
            self._option_rects.append((x, y, self.OPTION_WIDTH, self.OPTION_HEIGHT))
    
    def validate_guess(self, guess: Any) -> Tuple[bool, float]:
        """
        Validate the selected letter.
        
        Args:
            guess: The selected RussianLetter or its letter_id
        
        Returns:
            Tuple of (is_correct, accuracy_score)
        """
        if self._correct_answer is None:
            return False, 0.0
        
        # Convert guess to RussianLetter if it's a string
        if isinstance(guess, str):
            from exercises.russian_alphabet_data import get_letter_by_id
            try:
                guess_letter = get_letter_by_id(guess)
            except KeyError:
                return False, 0.0
        elif isinstance(guess, RussianLetter):
            guess_letter = guess
        else:
            return False, 0.0
        
        is_correct = guess_letter.letter_id == self._correct_answer.letter_id
        
        return is_correct, 1.0 if is_correct else 0.0
    
    def get_type(self) -> str:
        """Return the exercise type identifier."""
        return "russian_letter_listening"
    
    def handle_click(self, mouse_pos: Tuple[int, int]) -> Optional[Any]:
        """
        Handle mouse click on an option.
        
        Args:
            mouse_pos: (x, y) mouse coordinates
        
        Returns:
            Selected RussianLetter or None if click was not on an option
        """
        if self.guess_made:
            return None
        
        mouse_x, mouse_y = mouse_pos
        
        for i, (x, y, w, h) in enumerate(self._option_rects):
            if x <= mouse_x <= x + w and y <= mouse_y <= y + h:
                return self._options[i]
        
        return None
    
    def handle_input(self, event) -> Optional[Any]:
        """
        Handle keyboard input (1-4 keys for options).
        
        Args:
            event: Pygame KEYDOWN event
        
        Returns:
            Selected RussianLetter or None
        """
        if self.guess_made:
            return None
        
        if event.type != pygame.KEYDOWN:
            return None
        
        # Map number keys 1-4 to options
        key_to_index = {
            pygame.K_1: 0,
            pygame.K_2: 1,
            pygame.K_3: 2,
            pygame.K_4: 3,
        }
        
        if event.key in key_to_index:
            index = key_to_index[event.key]
            if index < len(self._options):
                return self._options[index]
        
        return None
    
    def render_question(self, screen, fonts: dict) -> None:
        """Render the question and options."""
        # Draw instruction (in English, dark orange per Task 7 spec)
        small_font = fonts.get('small', fonts.get('font'))
        if small_font:
            # English instruction (dark orange)
            instruction = "Listen and pick the letter you hear:"
            instr_surf = small_font.render(instruction, True, (255, 128, 0))
            screen.blit(instr_surf, (400 - instr_surf.get_width()//2, 50))
            
            # Language label
            lang_label = "English"
            lang_surf = small_font.render(lang_label, True, (128, 128, 128))
            screen.blit(lang_surf, (400 - lang_surf.get_width()//2, 80))
        
        # Draw 4 letter options (Cyrillic, dark blue per Task 7 spec)
        main_font = fonts.get('main', fonts.get('font'))
        if main_font:
            for i, (letter, (x, y, w, h)) in enumerate(zip(self._options, self._option_rects)):
                # Draw option background (light gray)
                pygame.draw.rect(screen, (220, 220, 220), (x, y, w, h))
                pygame.draw.rect(screen, (0, 0, 0), (x, y, w, h), 2)
                
                # Draw the letter (uppercase and lowercase)
                letter_text = f"{letter.uppercase}\n{letter.lowercase}"
                letter_surf = main_font.render(letter.uppercase, True, (0, 0, 128))  # Dark blue
                screen.blit(letter_surf, (x + w//2 - letter_surf.get_width()//2, 
                                         y + h//2 - letter_surf.get_height()//2 - 10))
                
                lowercase_surf = main_font.render(letter.lowercase, True, (0, 0, 128))
                screen.blit(lowercase_surf, (x + w//2 - lowercase_surf.get_width()//2,
                                            y + h//2 + 5))
                
                # Draw option number (1-4) for keyboard input
                if small_font:
                    num_surf = small_font.render(str(i + 1), True, (128, 128, 128))
                    screen.blit(num_surf, (x + 5, y + 5))
    
    def render_feedback(self, screen, guess: Any, correct: Any, fonts: dict) -> None:
        """Render feedback after answering, highlighting options like multiplication exercises."""
        small_font = fonts.get('small', fonts.get('font'))
        if not small_font:
            return
        
        is_correct = isinstance(guess, RussianLetter) and guess.letter_id == correct.letter_id
        
        # Highlight options: green outline on correct, red on wrong guess
        guessed_id = guess.letter_id if isinstance(guess, RussianLetter) else None
        for letter, (x, y, w, h) in zip(self._options, self._option_rects):
            if letter.letter_id == correct.letter_id:
                pygame.draw.rect(screen, (0, 180, 0), (x, y, w, h), 4)
            elif guessed_id is not None and letter.letter_id == guessed_id:
                pygame.draw.rect(screen, (200, 0, 0), (x, y, w, h), 4)
        
        # Feedback message
        if is_correct:
            feedback_text = "Correct!"
            feedback_color = (0, 128, 0)  # Green
        else:
            feedback_text = f"Not quite. The correct answer is: {correct.uppercase}/{correct.lowercase}"
            feedback_color = (255, 0, 0)  # Red
        
        feedback_surf = small_font.render(feedback_text, True, feedback_color)
        screen.blit(feedback_surf, (400 - feedback_surf.get_width()//2, 550))
    
    def play_audio(self, platform_context=None) -> None:
        """
        Play the current letter audio.
        
        Args:
            platform_context: PlatformContext for audio playback (Task 8 compatible)
                             If None, uses pygame directly (backward compatible)
        """
        if self._current_clip_path is None:
            return
        
        if platform_context is not None:
            # Task 8 compatible: use platform context
            clip_id = platform_context.load_clip(self._current_clip_path)
            platform_context.play_clip(clip_id)
        else:
            # Backward compatible: use pygame directly
            try:
                sound = pygame.mixer.Sound(self._current_clip_path)
                sound.play()
            except pygame.error as e:
                # Fail-fast: audio must work
                raise RuntimeError(f"Failed to play audio {self._current_clip_path}: {e}")