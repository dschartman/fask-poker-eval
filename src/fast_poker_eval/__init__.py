"""
Fast Poker Eval - Ultra-fast poker hand evaluation library.

Uses pre-computed lookup tables for O(1) hand evaluation.
"""

from .evaluator import evaluate, evaluate_3, evaluate_5, evaluate_omaha
from .cards import Card, Rank, Suit, string_to_cards, cards_to_string
from .hand_types import HandType, hand_type_from_rank, hand_type_from_3card_rank

__version__ = "0.1.0"

__all__ = [
    "evaluate",
    "evaluate_3",
    "evaluate_5",
    "evaluate_omaha",
    "Card",
    "Rank",
    "Suit",
    "HandType",
    "string_to_cards",
    "cards_to_string",
    "hand_type_from_rank",
    "hand_type_from_3card_rank",
]
