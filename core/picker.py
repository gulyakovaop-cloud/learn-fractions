"""Question picker framework (TASK9).

Exercises declare a universe of questions (list of QuestionItem).
A PickerStrategy decides which item comes next.

Strategies:
- RandomStrategy: uniform random (Step 1)
- RoundRobinStrategy: no repeats until all seen (Step 2)
"""

import random
from abc import ABC, abstractmethod
from typing import Dict, List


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


class RoundRobinStrategy(PickerStrategy):
    """
    Pick items in shuffled order; no repeats until all have been seen.

    A single queue tracks remaining items across calls, so items picked
    before switching to another exercise are not re-picked in the same
    cycle. After the queue empties, it is reshuffled.
    """

    def __init__(self):
        # universe signature -> remaining shuffled items
        self._queues: Dict[tuple, List[QuestionItem]] = {}

    def pick(self, universe: List[QuestionItem]) -> QuestionItem:
        # Signature is order-independent, so the same universe always
        # maps to the same queue even if the exercise regenerates it.
        signature = tuple(sorted(item.key for item in universe))
        queue = self._queues.get(signature)
        if not queue:
            queue = universe.copy()
            random.shuffle(queue)
            self._queues[signature] = queue
        return queue.pop()
