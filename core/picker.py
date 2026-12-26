"""Question picker framework (TASK9, Step 1).

Exercises declare a universe of questions (list of QuestionItem).
A PickerStrategy decides which item comes next.
Step 1 ships only RandomStrategy - behavior equals today's uniform random.
"""

import random
from abc import ABC, abstractmethod
from typing import List


class QuestionItem:
    """Hashable identity of a question, e.g. QuestionItem((2, 3)) for 2 x 3."""

    def __init__(self, key: tuple):
        self.key = key

    def __hash__(self):
        return hash(self.key)

    def __eq__(self, other):
        if isinstance(other, QuestionItem):
            return self.key == other.key
        return NotImplemented

    def __repr__(self):
        return f"QuestionItem{self.key}"


class PickerStrategy(ABC):
    """Strategy interface: pick one item from a non-empty universe."""

    @abstractmethod
    def pick(self, universe: List[QuestionItem]) -> QuestionItem:
        pass


class RandomStrategy(PickerStrategy):
    """Pick uniformly at random (default)."""

    def pick(self, universe: List[QuestionItem]) -> QuestionItem:
        return random.choice(universe)
