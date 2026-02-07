from itertools import combinations
from math import comb

from .cards import Card
from .tables import FLUSH_TABLE, NON_FLUSH_TABLE, THREE_CARD_TABLE


def flush_index(ranks: list[int]) -> int:
    """Map 5 sorted distinct ranks (0-12) to index 0-1286.
    Uses combinatorial number system."""
    return sum(comb(ranks[i], i + 1) for i in range(5))


def non_flush_index(ranks: list[int]) -> int:
    """Map 5 sorted ranks (0-12, duplicates ok) to index 0-6187.
    Uses multiset combinatorial ranking."""
    return sum(comb(ranks[i] + i, i + 1) for i in range(5))


def three_card_index(ranks: list[int]) -> int:
    """Map 3 sorted ranks (0-12, duplicates ok) to index 0-454.
    Uses multiset combinatorial ranking."""
    return sum(comb(ranks[i] + i, i + 1) for i in range(3))


def evaluate_5(cards: list[Card]) -> int:
    """Evaluate a 5-card hand. Returns rank 1-7462 (higher = stronger)."""
    ranks = sorted(c.rank for c in cards)
    suits = [c.suit for c in cards]
    if suits[0] == suits[1] == suits[2] == suits[3] == suits[4]:
        return FLUSH_TABLE[flush_index(ranks)]
    return NON_FLUSH_TABLE[non_flush_index(ranks)]


def evaluate_3(cards: list[Card]) -> int:
    """Evaluate a 3-card hand (Chinese poker front).
    Returns rank 0-454 (higher = stronger). Separate scale."""
    ranks = sorted(c.rank for c in cards)
    return THREE_CARD_TABLE[three_card_index(ranks)]


def evaluate(cards: list[Card]) -> int:
    """Dispatch to evaluate_5, _evaluate_6, or _evaluate_7 based on len(cards).
    Returns rank 1-7462. Raises ValueError for other counts."""
    n = len(cards)
    if n == 5:
        return evaluate_5(cards)
    elif n == 6:
        return _evaluate_6(cards)
    elif n == 7:
        return _evaluate_7(cards)
    else:
        raise ValueError(f"Expected 5, 6, or 7 cards, got {n}")


def _evaluate_6(cards: list[Card]) -> int:
    return max(evaluate_5(list(combo)) for combo in combinations(cards, 5))


def _evaluate_7(cards: list[Card]) -> int:
    return max(evaluate_5(list(combo)) for combo in combinations(cards, 5))


def evaluate_omaha(hole: list[Card], board: list[Card]) -> int:
    """Evaluate Omaha hand (4 hole + 5 board, must use exactly 2+3).
    Returns rank 1-7462."""
    if len(hole) != 4:
        raise ValueError(f"Expected 4 hole cards, got {len(hole)}")
    if len(board) != 5:
        raise ValueError(f"Expected 5 community cards, got {len(board)}")
    return max(
        evaluate_5(list(h) + list(b))
        for h in combinations(hole, 2)
        for b in combinations(board, 3)
    )
