import random
from typing import Tuple, Any, List, Optional
import pygame

from core.exercise import Exercise


class DoubleNumberLineExercise(Exercise):
    """
    Exercise for solving percentage problems using two parallel number lines:
    a percentage line (0%-100%) on top and a quantity line below it.

    Most problems are answered by choosing from 4 options; the answer index
    is used as the guess value, matching GameManager's make_guess interface.
    """

    def __init__(self, difficulty: str = "easy"):
        self.difficulty = difficulty

        # Line layout (screen is 800x600)
        self.line_top_y = 150     # Percentage line
        self.line_bottom_y = 300  # Quantity line
        self.line_start_x = 100
        self.line_end_x = 700

        # Question state
        self._question_text = ""
        self._correct_answer: Optional[float] = None
        self.current_problem: dict = {}
        self.options: List[float] = []

        # UI layout for answer options
        self.OPTION_WIDTH = 150
        self.OPTION_HEIGHT = 50
        self.OPTION_Y = 420
        self.OPTION_GAP = 20

        # Colors
        self.BLACK = (0, 0, 0)
        self.BLUE = (0, 0, 255)
        self.GREEN = (0, 255, 0)
        self.RED = (255, 0, 0)
        self.GRAY = (200, 200, 200)

    def get_type(self) -> str:
        return "double_number_line"

    # ------------------------------------------------------------------
    # Problem generation
    # ------------------------------------------------------------------

    def generate_question(self) -> Tuple[str, Any]:
        """Generate a random percentage problem of one of four types."""
        problem_type = random.choice(
            ["find_value", "find_percent", "find_whole", "missing_value"])

        if problem_type == "find_value":
            # "What is X% of Y?" — Y shown at the 100% position
            whole = self._generate_whole_number()
            percent = self._generate_percentage()
            part = self._round(whole * percent / 100)
            self.current_problem = {
                "type": problem_type,
                "whole": whole,
                "percent": percent,
                "answer": part,
            }
            self._question_text = f"What is {percent}% of {whole}?"
            self._correct_answer = part

        elif problem_type == "find_percent":
            # "N is what percent of Y?" — Y shown at the 100% position
            whole = self._generate_whole_number()
            percent = self._generate_percentage()
            part = self._round(whole * percent / 100)
            self.current_problem = {
                "type": problem_type,
                "whole": whole,
                "percent": percent,
                "part": part,
                "answer": percent,
            }
            self._question_text = f"{part} is what percent of {whole}?"
            self._correct_answer = percent

        elif problem_type == "find_whole":
            # "X% is N, what is 100%?" — N shown at the X% position, ? at 100%
            whole = self._generate_whole_number()
            percent = self._generate_percentage()
            part = self._round(whole * percent / 100)
            self.current_problem = {
                "type": problem_type,
                "percent": percent,
                "part": part,
                "whole": whole,
                "answer": whole,
            }
            self._question_text = f"{percent}% is {part}. What is 100%?"
            self._correct_answer = whole

        else:  # missing_value
            # "If A is X%, what is B%?" — A aligned with X%, B% with ?
            whole = self._generate_whole_number()
            percent_a = self._generate_percentage()
            percent_b = self._generate_percentage()
            while percent_b == percent_a:
                percent_b = self._generate_percentage()
            part_a = self._round(whole * percent_a / 100)
            answer = self._round(whole * percent_b / 100)
            self.current_problem = {
                "type": problem_type,
                "percent_a": percent_a,
                "percent_b": percent_b,
                "part_a": part_a,
                "whole": whole,
                "answer": answer,
            }
            self._question_text = (f"If {part_a} is {percent_a}%, "
                                   f"what is {percent_b}%?")
            self._correct_answer = answer

        self.options = self._generate_options(self._correct_answer)
        return self._question_text, self._correct_answer

    def validate_guess(self, guess: Any) -> Tuple[bool, float]:
        """Validate the selected option index (0-3)."""
        if not isinstance(guess, int) or not (0 <= guess < len(self.options)):
            return False, 0.0
        is_correct = self.options[guess] == self._correct_answer
        return is_correct, 1.0 if is_correct else 0.0

    # ------------------------------------------------------------------
    # Input handling
    # ------------------------------------------------------------------

    def handle_click(self, pos: Tuple[int, int]) -> Any:
        """Process a click on one of the answer options."""
        for i, rect in enumerate(self._option_rects()):
            if rect.collidepoint(pos):
                return i
        return None

    def _option_rects(self) -> List[pygame.Rect]:
        total_width = 4 * self.OPTION_WIDTH + 3 * self.OPTION_GAP
        start_x = (800 - total_width) // 2
        return [
            pygame.Rect(start_x + i * (self.OPTION_WIDTH + self.OPTION_GAP),
                        self.OPTION_Y, self.OPTION_WIDTH, self.OPTION_HEIGHT)
            for i in range(4)
        ]

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def render_question(self, screen, fonts: dict):
        """Render the double number line diagram and question."""
        small_font = fonts.get('small', fonts.get('font'))
        main_font = fonts.get('main', fonts.get('font'))

        if main_font:
            question_surf = main_font.render(self._question_text, True, self.BLACK)
            screen.blit(question_surf,
                        (400 - question_surf.get_width() // 2, 40))

        self._draw_lines(screen)
        self._draw_diagram_marks(screen, small_font)
        self._draw_options(screen, fonts)

    def render_feedback(self, screen, guess: Any, correct: Any, fonts: dict):
        """Highlight the selected and correct options, plus result text."""
        rects = self._option_rects()
        if isinstance(guess, int) and 0 <= guess < len(rects):
            color = self.GREEN if self.options[guess] == self._correct_answer else self.RED
            pygame.draw.rect(screen, color, rects[guess], 3)

        for i, value in enumerate(self.options):
            if value == self._correct_answer:
                pygame.draw.rect(screen, self.GREEN, rects[i], 3)

        small_font = fonts.get('small', fonts.get('font'))
        if small_font:
            answer_text = (f"Answer: {self._correct_answer}  "
                           f"(you chose: {self.options[guess] if isinstance(guess, int) and 0 <= guess < len(self.options) else '?'})")
            color = self.GREEN if isinstance(guess, int) and self.options[guess] == self._correct_answer else self.RED
            text_surf = small_font.render(answer_text, True, color)
            screen.blit(text_surf, (400 - text_surf.get_width() // 2, 500))

    # ------------------------------------------------------------------
    # Coordinate mapping
    # ------------------------------------------------------------------

    def _map_percent_to_x(self, percent: float) -> float:
        """Map a 0-100 percentage to an x coordinate."""
        return self.line_start_x + (self.line_end_x - self.line_start_x) * percent / 100

    def _map_x_to_percent(self, x: float) -> float:
        """Map an x coordinate to a 0-100 percentage."""
        return (x - self.line_start_x) / (self.line_end_x - self.line_start_x) * 100

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _generate_whole_number(self) -> float:
        if self.difficulty == "easy":
            return float(random.choice([40, 60, 80, 100, 120, 200]))
        elif self.difficulty == "medium":
            return float(random.randint(20, 40) * 5)
        else:  # hard
            # Decimals allowed, but at most one place past the decimal point
            # for cleaner labels
            return float(random.randint(300, 2000) / 10)

    def _generate_percentage(self) -> float:
        if self.difficulty == "easy":
            return float(random.choice([10, 25, 50, 75, 100]))
        elif self.difficulty == "medium":
            return float(random.randint(1, 20) * 5)
        else:  # hard
            # Half-degree granularity avoids awkward labels like 50.0%
            return float(random.randint(10, 190)) / 2

    @staticmethod
    def _round(value: float) -> float:
        rounded = round(value, 1)
        return int(rounded) if rounded == int(rounded) else rounded

    def _generate_options(self, correct: float) -> List[float]:
        """Build 4 answer options including the correct one."""
        options = {self._round(correct)}
        # Scale options in value-relative units for value answers,
        # in percentage points for percentage answers.
        # Snap to a grid so options stay visually distinct (no 12 vs 12.1).
        unit = 1 if correct <= 100 else max(abs(correct) * 0.25, 5)
        grid = 1 if unit <= 1 else 5
        attempts = 0
        while len(options) < 4 and attempts < 50:
            attempts += 1
            candidate = self._round(
                round((correct + random.uniform(-unit, unit)) / grid) * grid)
            if candidate > 0:
                options.add(candidate)
        # Fallback: deterministic offsets if random options collided
        offset = 1
        while len(options) < 4:
            for candidate in (correct + offset, correct - offset):
                if candidate > 0 and len(options) < 4:
                    options.add(self._round(candidate))
            offset *= 2

        option_list = list(options)[:4]
        random.shuffle(option_list)
        return option_list

    def _draw_lines(self, screen):
        """Draw the two parallel number lines with tick marks."""
        for y in (self.line_top_y, self.line_bottom_y):
            pygame.draw.line(screen, self.BLACK,
                             (self.line_start_x, y), (self.line_end_x, y), 3)
        # Vertical alignment guides at 0% and 100%
        for percent in (0, 100):
            x = int(self._map_percent_to_x(percent))
            pygame.draw.line(screen, self.GRAY,
                             (x, self.line_top_y), (x, self.line_bottom_y), 1)

    def _draw_diagram_marks(self, screen, font):
        """Draw the diagram specifics for the current problem type."""
        if not self.current_problem or font is None:
            return

        ptype = self.current_problem["type"]

        if ptype in ("find_value", "find_percent"):
            # Whole number known, shown near the 100% position
            self._draw_label(screen, font, str(self.current_problem["whole"]),
                             self._map_percent_to_x(100), self.line_bottom_y + 15)

        if ptype == "find_value":
            # Percentage known, shown near its position on the top line
            self._draw_label(screen, font, f"{self.current_problem['percent']}%",
                             self._map_percent_to_x(self.current_problem["percent"]),
                             self.line_top_y - 30)
            # Question mark for the unknown part on the quantity line
            self._draw_label(screen, font, "?",
                             self._map_percent_to_x(self.current_problem["percent"]),
                             self.line_bottom_y + 15, self.BLUE)

        if ptype == "find_percent":
            # Known part aligned with its percentage; ? at that percent on top line
            part = self.current_problem["part"]
            whole = self.current_problem["whole"]
            percent_x = self._map_percent_to_x(part / whole * 100)
            self._draw_label(screen, font, str(part), percent_x,
                             self.line_bottom_y + 15)
            self._draw_label(screen, font, "?", percent_x,
                             self.line_top_y - 30, self.BLUE)

        if ptype == "find_whole":
            # Known part shown at its percentage; ? at the 100% position
            percent = self.current_problem["percent"]
            self._draw_label(screen, font, str(self.current_problem["part"]),
                             self._map_percent_to_x(percent),
                             self.line_bottom_y + 15)
            self._draw_label(screen, font, "?", self._map_percent_to_x(100),
                             self.line_bottom_y + 15, self.BLUE)

        if ptype == "missing_value":
            # Known pair aligned on the left; ? at the second percentage
            pa = self.current_problem["percent_a"]
            pb = self.current_problem["percent_b"]
            whole = self.current_problem["whole"]
            self._draw_label(screen, font, str(self.current_problem["part_a"]),
                             self._map_percent_to_x(pa), self.line_bottom_y + 15)
            self._draw_label(screen, font, "?", self._map_percent_to_x(pb),
                             self.line_bottom_y + 15, self.BLUE)
            # 100% and whole number at the far right
            self._draw_label(screen, font, str(self._round(whole)),
                             self._map_percent_to_x(100), self.line_bottom_y + 15)

    def _draw_label(self, screen, font, text: str, x: float, y: int,
                    color=None):
        color = color or self.BLACK
        text_surf = font.render(str(text), True, color)
        screen.blit(text_surf, (int(x) - text_surf.get_width() // 2, y))

    def _draw_options(self, screen, fonts: dict):
        small_font = fonts.get('small', fonts.get('font'))
        for i, rect in enumerate(self._option_rects()):
            pygame.draw.rect(screen, self.GRAY, rect)
            pygame.draw.rect(screen, self.BLACK, rect, 2)
            if small_font and i < len(self.options):
                text_surf = small_font.render(
                    f"{self.options[i]:g}", True, self.BLACK)
                screen.blit(text_surf, (
                    rect.centerx - text_surf.get_width() // 2,
                    rect.centery - text_surf.get_height() // 2))