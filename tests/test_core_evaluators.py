"""Tests for evaluate_5, evaluate_3, hand_type_from_rank, hand_type_from_3card_rank.

Step 3 of the implementation plan. Tests are written before the implementation
functions exist — they define the acceptance criteria.
"""

from itertools import combinations

import pytest

from fast_poker_eval.cards import Card, Rank, Suit, string_to_cards
from fast_poker_eval.evaluator import evaluate_3, evaluate_5
from fast_poker_eval.hand_types import (
    HandType,
    hand_type_from_3card_rank,
    hand_type_from_rank,
)


# ---------------------------------------------------------------------------
# evaluate_5 spot checks
# ---------------------------------------------------------------------------


class TestEvaluate5:
    def test_royal_flush_is_rank_7462(self):
        cards = string_to_cards("AsKsQsJsTs")
        assert evaluate_5(cards) == 7462

    def test_weakest_hand_is_rank_1(self):
        # 2-3-4-5-7 offsuit (no straight, no flush)
        cards = string_to_cards("2c3d4h5s7c")
        assert evaluate_5(cards) == 1

    def test_hand_type_ordering(self):
        """Same hands as prototype's test_compare_many_hands."""
        hands = [
            string_to_cards("AsKsQsJsTs"),  # Royal flush
            string_to_cards("9s8s7s6s5s"),  # 9-high straight flush
            string_to_cards("AsAhAdAc2s"),  # Four aces
            string_to_cards("KsKhKd2s2c"),  # Kings full of twos
            string_to_cards("As9s7s5s3s"),  # Ace-high flush
            string_to_cards("9h8d7c6s5h"),  # 9-high straight
            string_to_cards("AsAhAd5c3s"),  # Trip aces
            string_to_cards("AsAhKsKh3d"),  # Two pair aces and kings
            string_to_cards("AsAhKdQcJs"),  # Pair of aces
            string_to_cards("AsKdQcJh9s"),  # A-high
        ]
        ranks = [evaluate_5(h) for h in hands]
        for i in range(len(ranks) - 1):
            assert ranks[i] > ranks[i + 1]

    def test_kicker_ordering(self):
        ace_kicker = string_to_cards("KsKhAd5c3s")
        queen_kicker = string_to_cards("KsKhQd5c3s")
        assert evaluate_5(ace_kicker) > evaluate_5(queen_kicker)

    def test_wheel_straight_beats_high_card(self):
        wheel = string_to_cards("5d4c3h2sAc")  # A-2-3-4-5 offsuit
        high_card = string_to_cards("KdQcJh9s7c")
        assert evaluate_5(wheel) > evaluate_5(high_card)

    def test_wheel_straight_is_weakest_straight(self):
        wheel = string_to_cards("5d4c3h2sAc")
        assert evaluate_5(wheel) == 5854

    def test_steel_wheel_is_weakest_straight_flush(self):
        steel_wheel = string_to_cards("Ah2h3h4h5h")
        assert evaluate_5(steel_wheel) == 7453

    def test_flush_beats_straight(self):
        flush = string_to_cards("As9s7s5s3s")
        straight = string_to_cards("9h8d7c6s5h")
        assert evaluate_5(flush) > evaluate_5(straight)

    def test_equivalence_class_same_ranks_different_suits(self):
        hand_a = string_to_cards("AhKdQcJs9h")
        hand_b = string_to_cards("AsKhQdJc9d")
        assert evaluate_5(hand_a) == evaluate_5(hand_b)


# ---------------------------------------------------------------------------
# hand_type_from_rank boundary transitions
# ---------------------------------------------------------------------------


class TestHandTypeFromRank:
    """Every transition between adjacent hand types, per SYSTEM-DESIGN.md."""

    @pytest.mark.parametrize(
        "rank, expected",
        [
            (1, HandType.HIGH_CARD),
            (1277, HandType.HIGH_CARD),
            (1278, HandType.PAIR),
            (4137, HandType.PAIR),
            (4138, HandType.TWO_PAIR),
            (4995, HandType.TWO_PAIR),
            (4996, HandType.THREE_OF_A_KIND),
            (5853, HandType.THREE_OF_A_KIND),
            (5854, HandType.STRAIGHT),
            (5863, HandType.STRAIGHT),
            (5864, HandType.FLUSH),
            (7140, HandType.FLUSH),
            (7141, HandType.FULL_HOUSE),
            (7296, HandType.FULL_HOUSE),
            (7297, HandType.FOUR_OF_A_KIND),
            (7452, HandType.FOUR_OF_A_KIND),
            (7453, HandType.STRAIGHT_FLUSH),
            (7462, HandType.STRAIGHT_FLUSH),
        ],
    )
    def test_boundary(self, rank, expected):
        assert hand_type_from_rank(rank) == expected


# ---------------------------------------------------------------------------
# evaluate_3 spot checks
# ---------------------------------------------------------------------------


class TestEvaluate3:
    def test_trip_aces_is_rank_454(self):
        cards = [Card(Rank.ACE, Suit.HEARTS), Card(Rank.ACE, Suit.DIAMONDS), Card(Rank.ACE, Suit.CLUBS)]
        assert evaluate_3(cards) == 454

    def test_weakest_hand_is_rank_0(self):
        # 2-3-4 offsuit
        cards = string_to_cards("2c3d4h")
        assert evaluate_3(cards) == 0

    def test_trips_beats_pair_beats_high_card(self):
        trips = [Card(Rank.SEVEN, Suit.HEARTS), Card(Rank.SEVEN, Suit.DIAMONDS), Card(Rank.SEVEN, Suit.CLUBS)]
        pair = [Card(Rank.ACE, Suit.HEARTS), Card(Rank.ACE, Suit.DIAMONDS), Card(Rank.KING, Suit.CLUBS)]
        high = string_to_cards("AsKdQc")
        assert evaluate_3(trips) > evaluate_3(pair) > evaluate_3(high)

    def test_pair_kicker_ordering(self):
        pair_king = [Card(Rank.ACE, Suit.HEARTS), Card(Rank.ACE, Suit.DIAMONDS), Card(Rank.KING, Suit.CLUBS)]
        pair_queen = [Card(Rank.ACE, Suit.HEARTS), Card(Rank.ACE, Suit.DIAMONDS), Card(Rank.QUEEN, Suit.CLUBS)]
        assert evaluate_3(pair_king) > evaluate_3(pair_queen)


# ---------------------------------------------------------------------------
# hand_type_from_3card_rank boundary transitions
# ---------------------------------------------------------------------------


class TestHandTypeFrom3CardRank:
    @pytest.mark.parametrize(
        "rank, expected",
        [
            (0, HandType.HIGH_CARD),
            (285, HandType.HIGH_CARD),
            (286, HandType.PAIR),
            (441, HandType.PAIR),
            (442, HandType.THREE_OF_A_KIND),
            (454, HandType.THREE_OF_A_KIND),
        ],
    )
    def test_boundary(self, rank, expected):
        assert hand_type_from_3card_rank(rank) == expected


# ---------------------------------------------------------------------------
# Exhaustive cross-validation (slow)
# ---------------------------------------------------------------------------


class TestExhaustive5Card:
    """Structural validation for all 2,598,960 five-card hands."""

    @pytest.mark.slow
    def test_structural_properties(self):
        from collections import Counter as Ctr

        all_cards = [Card.from_index(i) for i in range(52)]

        # Expected hand counts from design doc
        expected_counts = {
            HandType.HIGH_CARD: 1_302_540,
            HandType.PAIR: 1_098_240,
            HandType.TWO_PAIR: 123_552,
            HandType.THREE_OF_A_KIND: 54_912,
            HandType.STRAIGHT: 10_200,
            HandType.FLUSH: 5_108,
            HandType.FULL_HOUSE: 3_744,
            HandType.FOUR_OF_A_KIND: 624,
            HandType.STRAIGHT_FLUSH: 40,
        }

        hand_type_counts = Ctr()
        all_ranks = set()
        canonical_to_rank = {}

        for combo in combinations(all_cards, 5):
            cards = list(combo)
            rank = evaluate_5(cards)
            all_ranks.add(rank)

            ht = hand_type_from_rank(rank)
            hand_type_counts[ht] += 1

            # Equivalence: same sorted rank multiset + same flush status -> same rank
            ranks_sorted = tuple(sorted(c.rank for c in cards))
            suits = [c.suit for c in cards]
            is_flush = suits[0] == suits[1] == suits[2] == suits[3] == suits[4]
            canonical = (ranks_sorted, is_flush)
            if canonical in canonical_to_rank:
                assert canonical_to_rank[canonical] == rank
            else:
                canonical_to_rank[canonical] = rank

        # All ranks in valid range
        assert min(all_ranks) == 1
        assert max(all_ranks) == 7462

        # Exactly 7,462 distinct ranks
        assert len(all_ranks) == 7462

        # Complete coverage
        assert all_ranks == set(range(1, 7463))

        # Hand type distribution matches design doc
        for ht, expected in expected_counts.items():
            assert hand_type_counts[ht] == expected, (
                f"{ht}: expected {expected}, got {hand_type_counts[ht]}"
            )


class TestExhaustive3Card:
    """Structural validation for all 22,100 three-card deals."""

    @pytest.mark.slow
    def test_structural_properties(self):
        from collections import Counter as Ctr

        all_cards = [Card.from_index(i) for i in range(52)]

        trips_ranks = set()
        pair_ranks = set()
        high_ranks = set()
        canonical_to_rank = {}

        for combo in combinations(all_cards, 3):
            cards = list(combo)
            rank = evaluate_3(cards)
            ranks_sorted = tuple(sorted(c.rank for c in cards))
            counts = tuple(sorted(Ctr(ranks_sorted).values(), reverse=True))

            # Check equivalence: same canonical form -> same rank
            if ranks_sorted in canonical_to_rank:
                assert canonical_to_rank[ranks_sorted] == rank, (
                    f"Canonical form {ranks_sorted} maps to different ranks"
                )
            else:
                canonical_to_rank[ranks_sorted] = rank

            if counts == (3,):
                trips_ranks.add(rank)
            elif counts == (2, 1):
                pair_ranks.add(rank)
            elif counts == (1, 1, 1):
                high_ranks.add(rank)

        # Hand type ordering: all trips > all pairs > all high cards
        assert min(trips_ranks) > max(pair_ranks), "Trips must beat all pairs"
        assert min(pair_ranks) > max(high_ranks), "Pairs must beat all high cards"

        # Correct counts
        assert len(trips_ranks) == 13
        assert len(pair_ranks) == 156
        assert len(high_ranks) == 286

        # Complete coverage
        all_ranks = trips_ranks | pair_ranks | high_ranks
        assert all_ranks == set(range(455))
