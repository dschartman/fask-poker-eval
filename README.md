# Fast Poker Eval

Ultra-fast poker hand evaluation library for Python using combinatorial perfect hashing and pre-computed lookup tables.

## Features

- **O(1) hand evaluation** via ~15 KB of lookup tables (fits L1 cache)
- **Texas Hold'em** (7-card best-of-21 evaluation)
- **Omaha** (4 hole + 5 board, exactly 2+3 constraint)
- **Chinese poker** (3-card front hand evaluation)
- **Zero dependencies** at runtime
- **Zero startup cost** — tables are embedded in source, no file I/O

## Installation

```bash
pip install fast-poker-eval
```

Or with uv:

```bash
uv add fast-poker-eval
```

## Quick Start

```python
from fast_poker_eval import evaluate_5, evaluate, evaluate_omaha, string_to_cards

# Evaluate a 5-card hand — returns rank 1-7462 (higher = stronger)
hand = string_to_cards("AsKsQsJsTs")  # Royal flush
rank = evaluate_5(hand)
assert rank == 7462  # Strongest possible hand

# Texas Hold'em (7 cards -> best 5)
cards = string_to_cards("AsKs2d7hQsJsTs")
rank = evaluate(cards)  # Finds the best 5-card hand from 21 combinations
assert rank == 7462  # Royal flush in spades

# Omaha (must use exactly 2 hole + 3 community)
hole = string_to_cards("AsAhKsKh")
board = string_to_cards("AdKdKc2s3s")
rank = evaluate_omaha(hole, board)

# Compare two hands — higher rank wins, equal ranks tie
hand_a = evaluate_5(string_to_cards("AhKdQcJs9h"))
hand_b = evaluate_5(string_to_cards("AsKhQdJc9d"))
assert hand_a == hand_b  # Same equivalence class = tie
```

## Hand Type Classification

```python
from fast_poker_eval import hand_type_from_rank, HandType

rank = evaluate_5(string_to_cards("AsKsQsJsTs"))
hand_type = hand_type_from_rank(rank)
assert hand_type == HandType.STRAIGHT_FLUSH
```

## 3-Card Evaluation (Chinese Poker)

```python
from fast_poker_eval import evaluate_3, hand_type_from_3card_rank

# 3-card ranks use a separate 0-454 scale
front = evaluate_3(string_to_cards("AhAdKs"))  # Pair of aces
assert hand_type_from_3card_rank(front) == HandType.PAIR
```

## Card Notation

Cards are two characters: rank + suit.

**Ranks:** `2 3 4 5 6 7 8 9 T J Q K A`

**Suits:** `c` (clubs), `d` (diamonds), `h` (hearts), `s` (spades)

Examples: `As` (Ace of spades), `Td` (Ten of diamonds), `2c` (Two of clubs)

## Hand Rankings

Ranks are integers 1-7462 where higher = stronger. Equivalence classes are contiguous within each hand type:

| Hand Type | Rank Range | Classes |
|-----------|-----------|---------|
| High Card | 1-1277 | 1,277 |
| Pair | 1278-4137 | 2,860 |
| Two Pair | 4138-4995 | 858 |
| Three of a Kind | 4996-5853 | 858 |
| Straight | 5854-5863 | 10 |
| Flush | 5864-7140 | 1,277 |
| Full House | 7141-7296 | 156 |
| Four of a Kind | 7297-7452 | 156 |
| Straight Flush | 7453-7462 | 10 |

## Performance

Benchmarked on Apple Silicon (M-series):

| Function | Latency | Throughput |
|----------|---------|------------|
| `evaluate_5` | ~800 ns | ~1.2M hands/sec |
| `evaluate_3` | ~535 ns | ~1.9M hands/sec |
| `evaluate` (7-card) | ~20 us | ~50K hands/sec |
| `evaluate_omaha` | ~58 us | ~17K hands/sec |

## API Reference

| Function | Input | Returns | Scale |
|----------|-------|---------|-------|
| `evaluate_5(cards)` | 5 cards | `int` | 1-7462 |
| `evaluate(cards)` | 5, 6, or 7 cards | `int` | 1-7462 |
| `evaluate_omaha(hole, board)` | 4 hole + 5 board | `int` | 1-7462 |
| `evaluate_3(cards)` | 3 cards | `int` | 0-454 |
| `hand_type_from_rank(rank)` | 5-card rank | `HandType` | |
| `hand_type_from_3card_rank(rank)` | 3-card rank | `HandType` | |

## Development

```bash
# Install dev dependencies
uv sync --extra dev

# Run tests
uv run pytest

# Run tests (skip exhaustive validation)
uv run pytest -m "not slow"

# Run benchmarks
uv run pytest tests/test_benchmark.py --benchmark-only
```

## License

MIT
