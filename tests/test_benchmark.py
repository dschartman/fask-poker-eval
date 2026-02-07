"""Benchmarks for the poker hand evaluator.

Run with: uv run pytest tests/test_benchmark.py --benchmark-only
"""

from fast_poker_eval import evaluate, evaluate_3, evaluate_5, evaluate_omaha
from fast_poker_eval.cards import Card, Rank, Suit, string_to_cards


# Pre-build card objects outside benchmarks to measure only evaluation time.

# 5-card: Ah Kd Qc Js 9h (high card, exercises non-flush path)
FIVE_CARDS = string_to_cards("AhKdQcJs9h")

# 5-card flush: Ah Kh Qh Jh 9h (exercises flush path)
FIVE_CARDS_FLUSH = string_to_cards("AhKhQhJh9h")

# 7-card: Hold'em scenario (21 internal evaluate_5 calls)
SEVEN_CARDS = string_to_cards("AhKh2h7hTh5s3c")

# Omaha: 4 hole + 5 board (60 internal evaluate_5 calls)
OMAHA_HOLE = string_to_cards("AhKhQdJc")
OMAHA_BOARD = string_to_cards("2h7hTh5s3c")

# 3-card: Chinese poker front hand
THREE_CARDS = string_to_cards("AhKd9c")


def test_evaluate_5_non_flush(benchmark):
    """Benchmark evaluate_5 on a non-flush hand (single lookup)."""
    result = benchmark(evaluate_5, FIVE_CARDS)
    assert 1 <= result <= 7462


def test_evaluate_5_flush(benchmark):
    """Benchmark evaluate_5 on a flush hand (single lookup)."""
    result = benchmark(evaluate_5, FIVE_CARDS_FLUSH)
    assert 1 <= result <= 7462


def test_evaluate_7(benchmark):
    """Benchmark evaluate with 7 cards (21 internal lookups)."""
    result = benchmark(evaluate, SEVEN_CARDS)
    assert 1 <= result <= 7462


def test_evaluate_omaha(benchmark):
    """Benchmark evaluate_omaha (60 internal lookups)."""
    result = benchmark(evaluate_omaha, OMAHA_HOLE, OMAHA_BOARD)
    assert 1 <= result <= 7462


def test_evaluate_3(benchmark):
    """Benchmark evaluate_3 (single lookup, no flush check)."""
    result = benchmark(evaluate_3, THREE_CARDS)
    assert 0 <= result <= 454
