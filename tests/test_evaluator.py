import pytest
from fast_poker_eval import (
    evaluate,
    evaluate_3,
    evaluate_5,
    evaluate_omaha,
    Card,
    Rank,
    Suit,
    HandType,
    hand_type_from_rank,
)
from fast_poker_eval.cards import string_to_cards


class TestEvaluator:
    def test_straight_flush_beats_four_of_kind(self):
        straight_flush = string_to_cards("9s8s7s6s5s")  # 9-high straight flush
        four_of_kind = string_to_cards("AsAhAdAcKs")  # Four aces

        assert evaluate_5(straight_flush) > evaluate_5(four_of_kind)

    def test_full_house_beats_flush(self):
        full_house = string_to_cards("KsKhKd2s2c")  # Kings full of twos
        flush = string_to_cards("AsJs9s6s3s")  # Ace-high flush

        assert evaluate_5(full_house) > evaluate_5(flush)

    def test_higher_pair_beats_lower_pair(self):
        aces = string_to_cards("AsAhKdQcJs")  # Pair of aces
        kings = string_to_cards("KsKhAdQcJs")  # Pair of kings

        assert evaluate_5(aces) > evaluate_5(kings)

    def test_kicker_matters(self):
        ace_kicker = string_to_cards("KsKhAd5c3s")  # Pair of kings, ace kicker
        queen_kicker = string_to_cards("KsKhQd5c3s")  # Pair of kings, queen kicker

        assert evaluate_5(ace_kicker) > evaluate_5(queen_kicker)

    def test_wheel_straight(self):
        wheel = string_to_cards("5d4c3h2sAc")  # A-2-3-4-5 straight
        high_card = string_to_cards("KdQcJh9s7c")  # K-high

        assert evaluate_5(wheel) > evaluate_5(high_card)

    def test_7_card_evaluation(self):
        # Texas Hold'em scenario
        cards = string_to_cards("AsKsQsJsTs9s8s")  # Contains royal flush
        rank = evaluate(cards)

        assert rank == 7462  # Royal flush is the strongest hand

    def test_omaha_evaluation(self):
        # Omaha: must use exactly 2 hole cards and 3 community cards
        hole_cards = string_to_cards("AsAhKsKh")  # AA KK
        community = string_to_cards("AdKdKc2s3s")  # A K K 2 3

        rank = evaluate_omaha(hole_cards, community)

        assert hand_type_from_rank(rank) == HandType.FOUR_OF_A_KIND

    def test_compare_many_hands(self):
        hands = [
            ("Royal flush", "AsKsQsJsTs"),
            ("Straight flush", "9s8s7s6s5s"),
            ("Four of a kind", "AsAhAdAc2s"),
            ("Full house", "KsKhKd2s2c"),
            ("Flush", "As9s7s5s3s"),
            ("Straight", "9h8d7c6s5h"),
            ("Three of a kind", "AsAhAd5c3s"),
            ("Two pair", "AsAhKsKh3d"),
            ("One pair", "AsAhKdQcJs"),
            ("High card", "AsKdQcJh9s"),
        ]

        scores = []
        for name, cards_str in hands:
            cards = string_to_cards(cards_str)
            score = evaluate_5(cards)
            scores.append((name, score))

        # Verify hands are ranked correctly (each should beat the next)
        for i in range(len(scores) - 1):
            assert (
                scores[i][1] > scores[i + 1][1]
            ), f"{scores[i][0]} should beat {scores[i + 1][0]}"

    def test_wrong_card_count_raises(self):
        cards = string_to_cards("AsKsQsJs")  # Only 4 cards

        with pytest.raises(ValueError):
            evaluate(cards)

    def test_6_card_evaluation(self):
        cards = string_to_cards("AsKsQsJsTs9s")  # 6 cards with royal flush
        rank = evaluate(cards)

        assert rank == 7462  # Should find the royal flush


class TestCards:
    def test_card_from_string(self):
        card = Card.from_string("As")
        assert card.rank == Rank.ACE
        assert card.suit == Suit.SPADES

    def test_card_from_index(self):
        # Index 51 = Ace of Spades (12 * 4 + 3)
        card = Card.from_index(51)
        assert card.rank == Rank.ACE
        assert card.suit == Suit.SPADES

    def test_card_equality(self):
        card1 = Card.from_string("As")
        card2 = Card.from_string("As")
        card3 = Card.from_string("Ah")

        assert card1 == card2
        assert card1 != card3

    def test_string_to_cards(self):
        cards = string_to_cards("AsKdQhJcTs")
        assert len(cards) == 5
        assert cards[0].rank == Rank.ACE
        assert cards[0].suit == Suit.SPADES
        assert cards[4].rank == Rank.TEN
        assert cards[4].suit == Suit.SPADES
