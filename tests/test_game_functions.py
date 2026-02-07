"""Tests for Step 4: Dispatcher (evaluate) and game functions (evaluate_omaha)."""

from itertools import combinations

import pytest

from fast_poker_eval.cards import Card, Rank, Suit, string_to_cards
from fast_poker_eval.evaluator import evaluate, evaluate_5, evaluate_omaha


# --- evaluate() dispatcher tests ---


class TestEvaluateDispatcher:
    """evaluate() routes to evaluate_5, _evaluate_6, or _evaluate_7 by card count."""

    def test_5_cards_matches_evaluate_5(self):
        """evaluate(5 cards) == evaluate_5(5 cards) for several hands."""
        hands = [
            string_to_cards("AsKsQsJsTs"),  # Royal flush
            string_to_cards("AhKd3c7s2h"),  # High card
            string_to_cards("KhKd9s5c2h"),  # Pair
        ]
        for cards in hands:
            assert evaluate(cards) == evaluate_5(cards)

    def test_7_cards_finds_best_hand(self):
        """evaluate(7 cards) returns max over all C(7,5) five-card combos."""
        # 7 spades including A-K-Q-J-T → royal flush
        cards = string_to_cards("AsKsQsJsTs9s8s")
        rank = evaluate(cards)
        assert rank == 7462  # Royal flush

        # Verify equals brute-force max
        expected = max(evaluate_5(list(c)) for c in combinations(cards, 5))
        assert rank == expected

    def test_6_cards_finds_best_hand(self):
        """evaluate(6 cards) returns max over all C(6,5) five-card combos."""
        # 6 spades including A-K-Q-J-T → royal flush
        cards = string_to_cards("AsKsQsJsTs9s")
        rank = evaluate(cards)
        assert rank == 7462

        expected = max(evaluate_5(list(c)) for c in combinations(cards, 5))
        assert rank == expected

    def test_7_cards_non_trivial(self):
        """A 7-card hand where the best 5 isn't the first 5."""
        # hole: Ah Kh, board: 2h 7h Th Js 3c → ace-high flush
        cards = string_to_cards("AhKh2h7hThJs3c")
        rank = evaluate(cards)
        expected = max(evaluate_5(list(c)) for c in combinations(cards, 5))
        assert rank == expected
        # The flush (5 hearts) should beat any non-flush combo
        assert rank > evaluate_5(string_to_cards("AhKhThJs3c"))  # not a flush

    def test_raises_for_4_cards(self):
        cards = string_to_cards("AsKsQsJs")
        with pytest.raises(ValueError, match="5, 6, or 7"):
            evaluate(cards)

    def test_raises_for_8_cards(self):
        cards = string_to_cards("AsKsQsJsTs9s8s7s")
        with pytest.raises(ValueError, match="5, 6, or 7"):
            evaluate(cards)

    def test_raises_for_3_cards(self):
        """3-card hands must use evaluate_3, not evaluate."""
        cards = string_to_cards("AsKsQs")
        with pytest.raises(ValueError, match="5, 6, or 7"):
            evaluate(cards)


# --- evaluate_omaha tests ---


class TestEvaluateOmaha:
    """evaluate_omaha enforces exactly 2 hole + 3 board."""

    def test_basic_omaha(self):
        """Basic Omaha evaluation: must use exactly 2 hole + 3 board."""
        hole = string_to_cards("AhKhQdJc")
        board = string_to_cards("2h7hTh5s3c")

        rank = evaluate_omaha(hole, board)

        # Verify equals brute-force max over all legal combos
        expected = max(
            evaluate_5(list(h) + list(b))
            for h in combinations(hole, 2)
            for b in combinations(board, 3)
        )
        assert rank == expected

    def test_omaha_wrong_hole_count(self):
        hole = string_to_cards("AhKhQd")  # 3 hole cards
        board = string_to_cards("2h7hTh5s3c")
        with pytest.raises(ValueError, match="4 hole"):
            evaluate_omaha(hole, board)

    def test_omaha_wrong_board_count(self):
        hole = string_to_cards("AhKhQdJc")
        board = string_to_cards("2h7hTh5s")  # 4 board cards
        with pytest.raises(ValueError, match="5 community"):
            evaluate_omaha(hole, board)

    def test_omaha_constraint_enforcement(self):
        """Using 3 hole cards would be better, but Omaha forbids it."""
        # hole: Ah Ad Ac 2s → three aces in hole
        # board: As 3d 4d 5d 6d
        # Best non-Omaha would use 3 aces, but must use exactly 2 hole.
        hole = string_to_cards("AhAdAc2s")
        board = string_to_cards("As3d4d5d6d")

        rank = evaluate_omaha(hole, board)

        # Brute-force verify
        expected = max(
            evaluate_5(list(h) + list(b))
            for h in combinations(hole, 2)
            for b in combinations(board, 3)
        )
        assert rank == expected

        # If we could use 3 aces + 2 board, we'd get quads or trips,
        # but the Omaha constraint limits us. Verify this isn't quads.
        from fast_poker_eval.hand_types import HandType, hand_type_from_rank

        assert hand_type_from_rank(rank) != HandType.FOUR_OF_A_KIND
