#!/usr/bin/env python3
"""Generate lookup tables for the fast poker evaluator.

Produces src/fast_poker_eval/tables.py containing:
  FLUSH_TABLE     (1,287 entries, ranks 1-7462)
  NON_FLUSH_TABLE (6,188 entries, ranks 1-7462 + 13 sentinel 0s)
  THREE_CARD_TABLE (455 entries, ranks 0-454)

Run: uv run python scripts/generate_tables.py
"""

from collections import Counter
from itertools import combinations, combinations_with_replacement
from math import comb
from pathlib import Path


# ---------------------------------------------------------------------------
# Index functions (duplicated from evaluator.py to avoid import dependency
# during generation — the generated tables.py must exist before the package
# is fully importable)
# ---------------------------------------------------------------------------

def flush_index(ranks: list[int]) -> int:
    return sum(comb(ranks[i], i + 1) for i in range(5))

def non_flush_index(ranks: list[int]) -> int:
    return sum(comb(ranks[i] + i, i + 1) for i in range(5))

def three_card_index(ranks: list[int]) -> int:
    return sum(comb(ranks[i] + i, i + 1) for i in range(3))


# ---------------------------------------------------------------------------
# Classification helpers
# ---------------------------------------------------------------------------

def is_straight(ranks: list[int]) -> bool:
    """Check if 5 sorted ranks form a straight. Ranks are 0-12 (ascending)."""
    if len(set(ranks)) != 5:
        return False
    if ranks[4] - ranks[0] == 4:
        return True
    # Wheel: A-2-3-4-5 → [0,1,2,3,12]
    if ranks == [0, 1, 2, 3, 12]:
        return True
    return False


def effective_straight_high(ranks: list[int]) -> int:
    """Return the effective high rank for a straight. Wheel's high is 3 (FIVE in 0-12)."""
    if ranks == [0, 1, 2, 3, 12]:
        return 3  # wheel: effective high is 5 (index 3 in 0-12)
    return ranks[4]


def by_count_tiebreaker(ranks: list[int]) -> tuple:
    """Sort key for non-straight hands: group by (-count, -rank), extract ranks."""
    counts = Counter(ranks)
    groups = sorted(counts.items(), key=lambda cr: (-cr[1], -cr[0]))
    return tuple(r for r, _ in groups)


def classify_5card(ranks: list[int], is_flush_hand: bool) -> tuple:
    """Classify a 5-card canonical form.

    Returns (type_order, tiebreaker) where type_order follows HandType enum:
      0=high card, 1=pair, 2=two pair, 3=three of a kind,
      4=straight, 5=flush, 6=full house, 7=four of a kind, 8=straight flush.
      -1=five of a kind (sentinel).
    """
    counts = Counter(ranks)
    freq = sorted(counts.values(), reverse=True)

    # Five of a kind (impossible, sentinel)
    if freq == [5]:
        return (-1, (ranks[0],))

    straight = is_straight(ranks)

    if is_flush_hand:
        if straight:
            return (8, (effective_straight_high(ranks),))  # straight flush
        else:
            return (5, by_count_tiebreaker(ranks))  # flush
    else:
        if straight:
            return (4, (effective_straight_high(ranks),))  # straight
        elif freq == [4, 1]:
            return (7, by_count_tiebreaker(ranks))  # four of a kind
        elif freq == [3, 2]:
            return (6, by_count_tiebreaker(ranks))  # full house
        elif freq == [3, 1, 1]:
            return (3, by_count_tiebreaker(ranks))  # three of a kind
        elif freq == [2, 2, 1]:
            return (2, by_count_tiebreaker(ranks))  # two pair
        elif freq == [2, 1, 1, 1]:
            return (1, by_count_tiebreaker(ranks))  # pair
        else:
            return (0, by_count_tiebreaker(ranks))  # high card


def classify_3card(ranks: list[int]) -> tuple:
    """Classify a 3-card canonical form.

    Returns (type_order, tiebreaker):
      0=high card, 1=pair, 2=three of a kind.
    """
    counts = Counter(ranks)
    freq = sorted(counts.values(), reverse=True)

    if freq == [3]:
        return (2, (ranks[0],))  # trips
    elif freq == [2, 1]:
        return (1, by_count_tiebreaker(ranks))  # pair
    else:
        return (0, by_count_tiebreaker(ranks))  # high card


# ---------------------------------------------------------------------------
# Table generation
# ---------------------------------------------------------------------------

def generate_5card_tables() -> tuple[list[int], list[int]]:
    """Generate FLUSH_TABLE and NON_FLUSH_TABLE.

    Returns (flush_table, non_flush_table) as lists.
    """
    # Collect all canonical forms with their sort keys
    flush_forms = []    # (sort_key, ranks)
    non_flush_forms = []  # (sort_key, ranks)

    # Flush canonical forms: C(13,5) = 1,287 (5 distinct ranks)
    for combo in combinations(range(13), 5):
        ranks = list(combo)
        key = classify_5card(ranks, is_flush_hand=True)
        flush_forms.append((key, ranks))

    # Non-flush canonical forms: C(17,5) = 6,188 multisets
    for combo in combinations_with_replacement(range(13), 5):
        ranks = list(combo)
        key = classify_5card(ranks, is_flush_hand=False)
        non_flush_forms.append((key, ranks))

    # Separate sentinels from valid forms
    valid_flush = [(k, r) for k, r in flush_forms if k[0] != -1]
    valid_non_flush = [(k, r) for k, r in non_flush_forms if k[0] != -1]
    sentinel_non_flush = [(k, r) for k, r in non_flush_forms if k[0] == -1]

    assert len(valid_flush) == 1287, f"Expected 1287 flush forms, got {len(valid_flush)}"
    assert len(valid_non_flush) == 6175, f"Expected 6175 non-flush forms, got {len(valid_non_flush)}"
    assert len(sentinel_non_flush) == 13, f"Expected 13 sentinels, got {len(sentinel_non_flush)}"

    # Merge all valid forms and sort ascending (weakest first)
    all_valid = []
    for key, ranks in valid_flush:
        all_valid.append((key, ranks, True))  # is_flush=True
    for key, ranks in valid_non_flush:
        all_valid.append((key, ranks, False))  # is_flush=False

    all_valid.sort(key=lambda x: x[0])

    assert len(all_valid) == 7462, f"Expected 7462 valid classes, got {len(all_valid)}"

    # Assign ranks 1-7462
    flush_table = [0] * 1287
    non_flush_table = [0] * 6188

    for rank_val, (_, ranks, is_flush_hand) in enumerate(all_valid, start=1):
        if is_flush_hand:
            idx = flush_index(ranks)
            flush_table[idx] = rank_val
        else:
            idx = non_flush_index(ranks)
            non_flush_table[idx] = rank_val

    # Sentinels stay 0 (already initialized)
    return flush_table, non_flush_table


def generate_3card_table() -> list[int]:
    """Generate THREE_CARD_TABLE (455 entries, ranks 0-454)."""
    forms = []
    for combo in combinations_with_replacement(range(13), 3):
        ranks = list(combo)
        key = classify_3card(ranks)
        forms.append((key, ranks))

    forms.sort(key=lambda x: x[0])
    assert len(forms) == 455, f"Expected 455 3-card forms, got {len(forms)}"

    table = [0] * 455
    for rank_val, (_, ranks) in enumerate(forms):
        idx = three_card_index(ranks)
        table[idx] = rank_val

    return table


def format_table(name: str, values: list[int], comment: str) -> str:
    """Format a table as a Python tuple literal."""
    lines = [f"# {comment}"]
    lines.append(f"{name}: tuple[int, ...] = (")

    # Write 20 values per line
    for i in range(0, len(values), 20):
        chunk = values[i:i+20]
        line = "    " + ", ".join(str(v) for v in chunk) + ","
        lines.append(line)

    lines.append(")")
    return "\n".join(lines)


def main():
    print("Generating 5-card tables...")
    flush_table, non_flush_table = generate_5card_tables()

    print("Generating 3-card table...")
    three_card_table = generate_3card_table()

    # Validation
    flush_ranks = set(flush_table)
    non_flush_ranks = set(v for v in non_flush_table if v != 0)
    assert flush_ranks & non_flush_ranks == set(), "Flush and non-flush ranks overlap!"
    assert flush_ranks | non_flush_ranks == set(range(1, 7463)), "Ranks not complete!"
    assert set(three_card_table) == set(range(455)), "3-card ranks not complete!"
    print("Validation passed.")

    # Write tables.py
    output_path = Path(__file__).parent.parent / "src" / "fast_poker_eval" / "tables.py"
    parts = [
        '# Generated by scripts/generate_tables.py — do not edit manually',
        '',
        format_table("FLUSH_TABLE", flush_table,
                      "1,287 entries indexed by flush_index(). Values: ranks 1-7462."),
        '',
        format_table("NON_FLUSH_TABLE", non_flush_table,
                      "6,188 entries indexed by non_flush_index(). 13 entries are 0 (sentinel)."),
        '',
        format_table("THREE_CARD_TABLE", three_card_table,
                      "455 entries indexed by three_card_index(). Values: ranks 0-454."),
        '',
    ]

    output_path.write_text("\n".join(parts))
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()
