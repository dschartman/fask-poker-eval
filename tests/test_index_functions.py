"""Tests for combinatorial index functions (Step 1).

Exhaustive bijection tests — no sampling. Every valid input is enumerated
and the output space is verified to be a perfect bijection.
"""

from itertools import combinations, combinations_with_replacement
from math import comb

from fast_poker_eval.evaluator import flush_index, non_flush_index, three_card_index


# --- flush_index tests ---


class TestFlushIndex:
    def test_bijection_over_all_1287_inputs(self):
        """flush_index maps all C(13,5) = 1,287 inputs to 1,287 distinct values in [0, 1286]."""
        indices = [flush_index(list(combo)) for combo in combinations(range(13), 5)]
        assert len(indices) == 1287
        assert len(set(indices)) == 1287  # no collisions
        assert set(indices) == set(range(1287))  # covers full range

    def test_minimum_input(self):
        assert flush_index([0, 1, 2, 3, 4]) == 0

    def test_maximum_input(self):
        assert flush_index([8, 9, 10, 11, 12]) == 1286

    def test_worked_example_from_design_doc(self):
        # {0,1,3,5,7} → C(0,1)+C(1,2)+C(3,3)+C(5,4)+C(7,5) = 0+0+1+5+21 = 27
        assert flush_index([0, 1, 3, 5, 7]) == 27


# --- non_flush_index tests ---


class TestNonFlushIndex:
    def test_bijection_over_all_6188_inputs(self):
        """non_flush_index maps all C(17,5) = 6,188 multisets to 6,188 distinct values in [0, 6187]."""
        indices = [
            non_flush_index(list(combo))
            for combo in combinations_with_replacement(range(13), 5)
        ]
        assert len(indices) == 6188
        assert len(set(indices)) == 6188  # no collisions
        assert set(indices) == set(range(6188))  # covers full range

    def test_exactly_13_five_of_a_kind_holes(self):
        """The 13 five-of-a-kind inputs map to 13 distinct indices."""
        hole_indices = set()
        for r in range(13):
            idx = non_flush_index([r, r, r, r, r])
            hole_indices.add(idx)
        assert len(hole_indices) == 13

    def test_minimum_input(self):
        assert non_flush_index([0, 0, 0, 0, 0]) == 0

    def test_maximum_input(self):
        assert non_flush_index([12, 12, 12, 12, 12]) == 6187

    def test_worked_example_from_design_doc(self):
        # {0,1,1,5,5} → C(0,1)+C(2,2)+C(3,3)+C(8,4)+C(9,5) = 0+1+1+70+126 = 198
        assert non_flush_index([0, 1, 1, 5, 5]) == 198


# --- three_card_index tests ---


class TestThreeCardIndex:
    def test_bijection_over_all_455_inputs(self):
        """three_card_index maps all C(15,3) = 455 multisets to 455 distinct values in [0, 454]."""
        indices = [
            three_card_index(list(combo))
            for combo in combinations_with_replacement(range(13), 3)
        ]
        assert len(indices) == 455
        assert len(set(indices)) == 455  # no collisions
        assert set(indices) == set(range(455))  # no holes

    def test_minimum_input(self):
        assert three_card_index([0, 0, 0]) == 0

    def test_maximum_input(self):
        assert three_card_index([12, 12, 12]) == 454
