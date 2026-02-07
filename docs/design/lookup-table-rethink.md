# Rethinking the Lookup Table Design

## Overview

This document explores the optimal approach for poker hand evaluation lookup tables, focusing on core requirements and system responsibilities rather than current implementation details.

## Document Scope

This is a **foundational design document**. Its purpose is to establish the mathematical basis, high-level architecture, and key design decisions for the poker hand evaluator — with enough rigor that a senior engineer can break it down into implementation tasks.

**Audience**: A senior engineer familiar with poker rules and comfortable with combinatorics. The reader should be able to take this document and produce an implementation plan without further design consultation.

**What belongs here:**
- The mathematical foundations (equivalence classes, combinatorial indexing, why the numbers are what they are)
- High-level architecture and system layering
- Design decisions with rationale (the "what" and "why")
- Worked examples that verify the math and clarify the approach
- API surface decisions (function signatures, return value semantics)

**What does NOT belong here:**
- Competing micro-optimizations for the same operation (e.g., three ways to check for a flush — pick one or defer to implementation)
- Language-specific performance tuning (cache line alignment, branch prediction hints, SIMD intrinsics)
- Implementation details that a senior engineer would naturally resolve (error message wording, variable naming, internal helper structure, per-layer validation rules)
- Code that is runnable as-is — pseudocode here illustrates algorithms, not production implementations
- Speculative future concerns (e.g., binary formats, endianness, hypothetical language ports)
- Project management artifacts (task tracking, completed milestones)

**Guiding principle**: Simple on the other side of complexity. The document should make the complex feel tractable, not enumerate every edge case. If a detail only matters during implementation and doesn't affect the design's correctness, it belongs in code and code review, not here.

## Terminology

### Card Rank
The face value of a card, represented as an integer 2-14:
- 2-10: Pip cards (2 through 10)
- 11: Jack (J)
- 12: Queen (Q)
- 13: King (K)
- 14: Ace (A)

Note: Aces can also play low in straights (A-2-3-4-5), but internally we always represent Ace as 14 and handle the wheel straight as a special case.

### Suit
One of four card suits: clubs (c), diamonds (d), hearts (h), spades (s). Represented internally as integers 0-3. Suits have no relative ranking in standard poker.

### Hand Type
The category of poker hand. In ascending order of strength:
1. High Card
2. Pair
3. Two Pair
4. Three of a Kind
5. Straight
6. Flush
7. Full House
8. Four of a Kind
9. Straight Flush (including Royal Flush)

### Hand Rank
An integer representing the relative strength of a hand. In this system, ranks are 1-7462 where **higher is stronger**. Rank 0 is reserved as a sentinel for impossible hands (see Decision 1). Two hands can be compared by comparing their ranks: if `rank_a > rank_b`, hand A wins.

### Equivalence Class
A set of hands that have identical strength for comparison purposes. Hands in the same equivalence class always tie against each other and have the same win/loss outcome against any other hand.

**Example**: These four hands are all in the same equivalence class:
```
Ah Kd Qc Js 9h  (A-K-Q-J-9 high, no flush)
As Kh Qd Jc 9d  (A-K-Q-J-9 high, no flush)
Ac Ks Qh Jd 9c  (A-K-Q-J-9 high, no flush)
Ad Kc Qs Jh 9s  (A-K-Q-J-9 high, no flush)
```
All four hands have the same ranks {14, 13, 12, 11, 9} and none is a flush. They will tie against each other and have identical outcomes against any opponent.

**Counter-example**: These hands are NOT in the same equivalence class despite having the same ranks:
```
Ah Kh Qh Jh 9h  (A-K-Q-J-9 flush in hearts)
As Kd Qc Jh 9s  (A-K-Q-J-9 high card, not a flush)
```
The flush beats the high card, so they belong to different equivalence classes.

### Canonical Form
A standardized representation where all equivalent inputs map to the same output. For 5-card hands, the canonical form is:
- The sorted multiset of ranks
- Whether the hand is a flush

This strips away irrelevant information (card order, specific suits) while preserving everything needed to determine hand strength.

### Multiset
A set that allows duplicate elements. For poker hands, ranks form a multiset because the same rank can appear multiple times (e.g., a pair of Kings is {13, 13, ...}).

**Example**: The hand `Kh Kd 7s 7c 2h` has the rank multiset {13, 13, 7, 7, 2} or equivalently {2, 7, 7, 13, 13} when sorted.

### Perfect Hash
A hash function that maps N distinct keys to N distinct integers with no collisions. For our 7,462 equivalence classes, a perfect hash maps each canonical form to a unique integer 1-7462, enabling O(1) array lookup.

## Core Problem Statement

Given N cards, determine the relative strength of the best poker hand that can be formed. The output must allow any two hands to be compared to determine a winner (or tie).

## Scope

**In scope**: Standard poker hand rankings as used in Texas Hold'em, Omaha, 7-card stud, and Chinese poker (including 3-card front hand evaluation).

**Out of scope**: Variant games with different hand rankings:
- 3-card poker (Straight > Flush due to different probabilities)
- Short deck / 6+ Hold'em (Flush > Full House)
- Lowball / Razz (inverted rankings, A-2-3-4-5 is best)
- Badugi, 2-7 Triple Draw, and other draw variants

These variants require fundamentally different equivalence classes and lookup tables. They should be implemented as separate evaluation modules rather than parameterizing the core evaluator.

## Key Insight: Equivalence Classes

For 5-card poker hands:
- **Total possible hands**: 2,598,960 (C(52,5))
- **Unique equivalence classes**: 7,462

This means ~348 hands map to each equivalence class on average. The equivalence classes break down as:

| Hand Type | Total Hands | Equivalence Classes |
|-----------|-------------|---------------------|
| High Card | 1,302,540 | 1,277 |
| Pair | 1,098,240 | 2,860 |
| Two Pair | 123,552 | 858 |
| Three of a Kind | 54,912 | 858 |
| Straight | 10,200 | 10 |
| Flush | 5,108 | 1,277 |
| Full House | 3,744 | 156 |
| Four of a Kind | 624 | 156 |
| Straight Flush | 40 | 10 |

The mathematical basis for 7,462:
- **Flush patterns**: C(13,5) = 1,287 (must be 5 distinct ranks from 13 possible). This includes all flush-type hands: 1,277 plain flushes + 10 straight flushes. Both hand types are indexed into `FLUSH_TABLE` since both require all 5 cards to share a suit.
- **Non-flush patterns**: 6,175 valid equivalence classes. This includes non-flush straights (10 classes). Non-flush straights are indexed into `NON_FLUSH_TABLE`; straight flushes are indexed into `FLUSH_TABLE`.
  - C(13+5-1, 5) = C(17,5) = 6,188 total multisets of 5 elements from 13 ranks (stars and bars)
  - Subtract 13 impossible 5-of-a-kind patterns (only 4 cards per rank exist): 6,188 - 13 = 6,175
  - Note: The lookup table has 6,188 entries (indexed 0-6187); the 13 holes for impossible hands are filled with 0 (an invalid rank that will sort below all real hands, making bugs obvious rather than silently valid)
- **Total**: 1,287 + 6,175 = 7,462

## Core Requirements

### Requirement 1: Hand Strength Comparison

**Input**: Two evaluated hands
**Output**: Which hand wins, or tie

This requires the evaluation output to be totally ordered. A simple integer rank (1-7462) suffices.

### Requirement 2: Variable Input Card Counts

Different poker variants require evaluating different numbers of cards:

| Cards | Use Case | Evaluation Strategy |
|-------|----------|---------------------|
| 3 | Chinese poker front hand | Direct lookup (separate table) |
| 5 | Core evaluation unit, Omaha sub-hands | Direct lookup |
| 6 | 6-card stud (rare) | Best 5 of 6 (6 combinations) |
| 7 | Texas Hold'em, 7-card stud | Best 5 of 7 (21 combinations) |

**Note on Omaha**: Although players hold 4 cards and see 5 community cards, the constraint "must use exactly 2 hole cards" means we evaluate C(4,2) * C(5,3) = 60 five-card hands. Omaha does NOT require a 9-card evaluator.

**Note on Chinese poker**: The 3-card front hand uses standard poker rankings limited to what's possible with 3 cards (high card, pair, three of a kind). The 5-card mid and bottom hands use the standard 5-card evaluator. 3-card ranks are on a separate scale from 5-card ranks and cannot be compared across hand sizes.

### Requirement 3: Performance

Evaluation must be fast enough for:
- Real-time gameplay (trivial)
- Monte Carlo simulations (millions of evaluations)
- Exhaustive equity calculations (billions of evaluations)

## Design Decisions

### Decision 1: Perfect Hash for 5-Card Lookup

We will use a **perfect hash** to map canonical 5-card hands to array indices.

**Rationale**:
- Dictionary lookup (Option A) has O(1) average case but with hash overhead and potential collisions
- Array indexing is faster: single memory access with no hashing at lookup time
- 7,462 entries easily fits in L2/L3 cache
- The hash computation happens once at canonicalization time

**Implementation approach**:

For **flush hands** (1,287 equivalence classes):
Use combinatorial number system to map 5 distinct ranks to index 0-1286.

```python
def flush_index(ranks: List[int]) -> int:
    """Map 5 sorted distinct ranks to 0-1286 using combinatorial number system.

    Ranks are 2-14, converted to 0-12 for calculation.
    """
    r = sorted(r - 2 for r in ranks)  # Convert to 0-12, sort ascending
    # Combinatorial number: C(r[0],1) + C(r[1],2) + C(r[2],3) + C(r[3],4) + C(r[4],5)
    return (comb(r[0], 1) + comb(r[1], 2) + comb(r[2], 3) +
            comb(r[3], 4) + comb(r[4], 5))
```

**Worked example for `flush_index`**:

Consider the hand 9h 7h 5h 3h 2h — a flush with ranks {9, 7, 5, 3, 2}.

```
Sorted ranks:  [2, 3, 5, 7, 9]
Convert to 0-12: r = [0, 1, 3, 5, 7]

index = C(0, 1) + C(1, 2) + C(3, 3) + C(5, 4) + C(7, 5)
      = 0       + 0       + 1       + 5       + 21
      = 27
```

Boundary cases:
- Lowest flush {2,3,4,5,6} → {0,1,2,3,4}: `C(0,1)+C(1,2)+C(2,3)+C(3,4)+C(4,5) = 0` (minimum index)
- Highest flush {T,J,Q,K,A} → {8,9,10,11,12}: `C(8,1)+C(9,2)+C(10,3)+C(11,4)+C(12,5) = 8+36+120+330+792 = 1286` (maximum index)

For **non-flush hands** (6,175 equivalence classes):
Use multiset ranking. A multiset of 5 ranks from {0..12} can be represented as a sorted tuple and mapped to an integer.

```python
def non_flush_index(ranks: List[int]) -> int:
    """Map 5 sorted ranks (with possible duplicates) to 0-6187.

    Uses multiset combinatorial ranking. The 13 indices corresponding
    to impossible 5-of-a-kind hands are unused holes in the table.
    """
    r = sorted(r - 2 for r in ranks)  # Convert to 0-12, sort ascending
    # Stars and bars: treat as choosing 5 items from 13 with repetition
    index = 0
    for i, rank in enumerate(r):
        # Combinatorial number system (co-lexicographic order)
        index += comb(rank + i, i + 1)
    return index
```

**Worked example for `non_flush_index`**:

Consider the hand 7h 7d 3s 3c 2h — a two pair with ranks {7, 7, 3, 3, 2}.

```
Sorted ranks:  [2, 3, 3, 7, 7]
Convert to 0-12: r = [0, 1, 1, 5, 5]

index = C(0+0, 0+1) + C(1+1, 1+1) + C(1+2, 2+1) + C(5+3, 3+1) + C(5+4, 4+1)
      = C(0, 1)     + C(2, 2)     + C(3, 3)     + C(8, 4)     + C(9, 5)
      = 0            + 1           + 1           + 70          + 126
      = 198
```

Boundary cases:
- All twos {0,0,0,0,0}: `C(0,1)+C(1,2)+C(2,3)+C(3,4)+C(4,5) = 0` (minimum index, but this is a 5-of-a-kind hole)
- All aces {12,12,12,12,12}: `C(12,1)+C(13,2)+C(14,3)+C(15,4)+C(16,5) = 12+78+364+1365+4368 = 6187` (maximum index, also a hole)

**Lookup table structure**:
```python
FLUSH_TABLE: List[int]      # 1,287 entries, indexed by flush_index()
NON_FLUSH_TABLE: List[int]  # 6,188 entries, indexed by non_flush_index()
```

Note: `non_flush_index` produces indices in range 0-6187 (C(17,5) = 6,188 values). Of these, 13 correspond to impossible 5-of-a-kind hands. These holes are filled with 0 (an otherwise unused rank value, since the weakest real hand — 2-3-4-5-7 high card — has rank 1). If a bug produces a 5-of-a-kind index, the returned rank 0 will sort below all real hands, making the error detectable rather than silently valid. Wasting 13 × 2 = 26 bytes is preferable to adding computation to compact the index range.

**Flush detection**: The 5-card evaluator must determine whether all 5 cards share a suit to choose between the flush and non-flush table. This is a simple check on 5 suit values; the specific technique is left to the implementer.

### Decision 2: 7-Card Evaluation Strategy

**Analysis of 7-card equivalence classes**:

Unlike 5-card hands, 7-card equivalence classes are complex because:
1. Suit distribution affects flush possibility (need 5+ cards of one suit)
2. When a flush is possible, we need to know which ranks are in the flush suit
3. The same rank multiset can yield different best hands depending on suit distribution

**Example of suit distribution mattering**:
```
7h 7d 7c 5h 5d 3h 2h  -> Full house (7-7-7-5-5), no flush possible
7h 6h 5h 4h 3h 7d 7c  -> Straight flush (7-6-5-4-3), beats full house
```
Both hands have similar rank distributions but vastly different outcomes.

**Equivalence class count estimate**:

The number of 7-card equivalence classes is bounded by:
- Lower bound: 7,462 (at minimum, we need all 5-card classes)
- Upper bound: 133,784,560 (all 7-card combinations)

The actual count depends on how we define equivalence. Structurally equivalent hands (same rank multiset + compatible suit distribution) number in the tens of thousands, but computing this canonical form is expensive.

**Approach comparison**:

| Approach | Storage | Lookup Speed | Notes |
|----------|---------|--------------|-------|
| Iterate 21 combinations | ~15 KB | 21 lookups | Simple, cache-friendly |
| Direct lookup table | ~255 MiB | 1 lookup | Single access, but cache-hostile |
| Equivalence classes | ~100 KB | 1 lookup + canonicalization | Complex to compute |

**Chosen approach: Iterate 21 combinations**

The 21-combination approach reuses the 5-card evaluator, keeping the core small and the ~15 KB table hot in L1 cache:

- The 5-card tables (~15 KB) fit in L1 cache. Under random access patterns (Monte Carlo), 21 cache-hot lookups may outperform a single lookup into a 255 MiB table that causes constant cache misses.
- No additional table generation, storage, or startup cost.
- The same pattern naturally extends to 6-card (6 combinations) and Omaha (60 combinations).
- When iterating combinations, we can optionally track which 5 cards produced the best rank — essentially free, just remembering the best combo as we go.

**Future optimization**: A direct 7-card lookup table (C(52,7) = 133,784,560 entries × 2 bytes per entry [uint16 suffices since max rank 7462 < 65535] ≈ 255 MiB) could be added behind the same API if benchmarking on target hardware shows it's faster. The caller-facing interface does not change.

### Decision 3: 3-Card Evaluation for Chinese Poker

The front hand in Chinese poker is 3 cards evaluated under standard poker rankings. With only 3 cards, the possible hand types are:

| Hand Type | Example | Equivalence Classes |
|-----------|---------|-------------------|
| High Card | 4-7-K | C(13,3) = 286 |
| Pair | 7-7-K | 13 × 12 = 156 |
| Three of a Kind | 7-7-7 | 13 |
| **Total** | | **455** |

No straights, flushes, two pair, or full houses are possible with 3 cards. Suits are irrelevant — the evaluation is purely rank-based.

**Implementation approach**:

A single lookup table indexed by multiset ranking of 3 ranks from {0..12}:

```python
THREE_CARD_TABLE: List[int]  # 455 entries, indexed by three_card_index()
```

The total of 455 comes from stars and bars: C(13+3-1, 3) = C(15, 3) = 455 multisets of 3 elements from 13 ranks. Unlike the 5-card case, all 455 indices correspond to valid hands (3-of-a-kind is physically possible), so there are no holes and no sentinel — a garbage index will return a valid-looking rank rather than an obviously wrong value.

The index function uses the same multiset combinatorial ranking as `non_flush_index`, but with 3 elements:

```python
def three_card_index(ranks: List[int]) -> int:
    """Map 3 sorted ranks (with possible duplicates) to 0-454.

    Uses multiset combinatorial ranking. All 455 = C(15,3) indices are used.
    """
    r = sorted(r - 2 for r in ranks)  # Convert to 0-12, sort ascending
    # Multiset ranking: same formula as non_flush_index
    index = 0
    for i, rank in enumerate(r):
        index += comb(rank + i, i + 1)
    return index
```

Total storage: 455 × 2 bytes = 910 bytes (trivial).

3-card hand ranks use a **separate scale** (0-454, higher = stronger; note the 0-based start vs. the 5-card scale's 1-based start) and must not be compared with 5-card hand ranks (1-7462). The `hand_type_from_rank` utility will need a 3-card variant with these boundaries:

| Hand Type | Rank Range | Count |
|-----------|-----------|-------|
| High Card | 0-285 | 286 |
| Pair | 286-441 | 156 |
| Three of a Kind | 442-454 | 13 |

## System Responsibilities

### Layer 1: Card Representation

**Responsibility**: Provide a canonical representation of cards.

**Input**: Card notation (e.g., "As", "Td")
**Output**: Internal card representation

**Chosen representation**:
- Cards indexed 0-51
- Rank = (card_index // 4) + 2  → gives 2-14
- Suit = card_index % 4  → gives 0-3

**Card-to-index mapping**:

| Suit integer | Suit | Abbreviation |
|-------------|------|--------------|
| 0 | Clubs | c |
| 1 | Diamonds | d |
| 2 | Hearts | h |
| 3 | Spades | s |

Examples:
- Card 0 = 2c (2 of clubs): rank = 0 // 4 + 2 = 2, suit = 0 % 4 = 0 (clubs)
- Card 1 = 2d (2 of diamonds): rank = 1 // 4 + 2 = 2, suit = 1 % 4 = 1 (diamonds)
- Card 51 = As (ace of spades): rank = 51 // 4 + 2 = 14, suit = 51 % 4 = 3 (spades)

The inverse mapping: `card_index = (rank - 2) * 4 + suit`

### Input Validation Strategy

**Policy**: Trust input in the core evaluators. Validate at system boundaries.

The evaluator is designed for performance-critical inner loops (Monte Carlo, exhaustive enumeration). Validation in the hot path would add overhead to billions of calls where the inputs are always valid. Core evaluators assume correct card count, valid indices (0-51), and no duplicates — invalid input produces meaningless results, not crashes. String parsing and public API entry points validate at negligible cost.

### Layer 2: Core Evaluators (Lookup Tables + Index Functions)

**Responsibility**: Map a set of cards to a hand strength rank via lookup table. All ranks use the convention **higher = stronger**: if `rank_a > rank_b`, hand A wins.

This layer owns the lookup tables and the combinatorial index functions that map canonical hand representations to table indices. It is the only code that touches the tables directly.

**5-card evaluator**:
1. Extract ranks and suits from all 5 cards
2. Check if all suits match (is_flush)
3. Sort ranks ascending
4. Compute index using combinatorial ranking
5. Look up rank in the appropriate table (flush vs non-flush)
6. Return integer rank (1-7462, higher = stronger)

**Implementation**: Two pre-computed arrays:
```python
FLUSH_TABLE: List[int]      # 1,287 entries
NON_FLUSH_TABLE: List[int]  # 6,188 entries (13 unused for impossible 5-of-a-kind)
```

Total storage: 7,475 × 2 bytes = ~15 KB (fits in L1 cache)

**Example**:
```
Input:  As Ks Qs Js Ts
Ranks:  [14, 13, 12, 11, 10]
Suits:  [3, 3, 3, 3, 3]  (all spades)
Flush:  True
Sorted: [10, 11, 12, 13, 14]
Index:  flush_index([10, 11, 12, 13, 14]) = 1286
Result: FLUSH_TABLE[1286] = 7462  (royal flush is highest rank)
```

**3-card evaluator**:
1. Extract ranks from all 3 cards (suits are irrelevant)
2. Sort ranks ascending
3. Compute index using multiset ranking
4. Look up rank in the 3-card table
5. Return integer rank (0-454, higher = stronger, separate scale from 5-card)

**Implementation**: One pre-computed array:
```python
THREE_CARD_TABLE: List[int]  # 455 entries
```

Total storage: 455 × 2 bytes = 910 bytes

### Layer 3: Game-Specific Combinatoric Functions

**Responsibility**: Given a game's rules and a set of cards, determine the best hand by iterating legal combinations and calling a Layer 2 evaluator.

These functions are built entirely on top of the core evaluators. They own the game-specific logic of which card combinations are legal.

| Function | Game | Combinations | Evaluator Used |
|----------|------|-------------|----------------|
| `evaluate_7(cards)` | Hold'em, 7-card stud | C(7,5) = 21 | 5-card |
| `evaluate_6(cards)` | 6-card stud | C(6,5) = 6 | 5-card |
| `evaluate_omaha(hole, board)` | Omaha | C(4,2) × C(5,3) = 60 | 5-card |

`evaluate_6` and `evaluate_7` are internal to the `evaluate()` dispatcher — callers use `evaluate(cards)` which routes based on `len(cards)`. `evaluate_omaha` is a separate public function due to its distinct signature.

Each function:
1. Generates all legal 5-card combinations per the game's rules
2. Calls the 5-card evaluator for each combination
3. Returns the maximum rank found
4. Optionally tracks which 5 cards produced the best rank (essentially free — just remember the best combo while iterating). For `evaluate_omaha`, this also identifies which 2 hole cards and 3 board cards formed the best hand — useful for UI display and rules validation.

For Chinese poker, the caller invokes `evaluate_3(front)` and `evaluate_5(mid)` / `evaluate_5(bottom)` directly. Chinese poker scoring logic (comparisons, royalties, etc.) lives above this layer.

### Table Generation

The lookup tables are pre-computed once and embedded in the source (as Python lists or a binary resource). The generation process for the 5-card tables:

1. **Enumerate all 7,462 equivalence classes** by iterating over all canonical forms:
   - For flush: all C(13,5) = 1,287 combinations of 5 distinct ranks
   - For non-flush: all C(17,5) - 13 = 6,175 valid multisets of 5 ranks (excluding 5-of-a-kind)

2. **Classify each canonical form** into its hand type (straight flush, four of a kind, ..., high card) by checking:
   - Whether the 5 ranks form a straight (5 consecutive values, or A-2-3-4-5)
   - The frequency pattern of ranks (e.g., {4,1} = four of a kind, {3,2} = full house, {2,2,1} = two pair)
   - For flush canonical forms, whether the straight-flush check applies

3. **Assign ranks 1-7462** in strength order (rank 0 is reserved for sentinel holes in the non-flush table). Within each hand type, hands are ordered by comparing card groups in descending order of group size, then by rank value within each group, then by kickers highest-first. Specifically:
   - **Four of a kind**: Compare quad rank, then kicker. {A,A,A,A,2} > {K,K,K,K,A}
   - **Full house**: Compare trips rank, then pair rank. {3,3,3,A,A} > {2,2,2,A,A}
   - **Three of a kind**: Compare trips rank, then kickers highest-first. {7,7,7,A,K} > {7,7,7,A,Q}
   - **Two pair**: Compare higher pair, then lower pair, then kicker. {A,A,K,K,Q} > {A,A,Q,Q,K}
   - **Pair**: Compare pair rank, then kickers highest-first. {A,A,K,Q,J} > {A,A,K,Q,T}
   - **Straight / straight flush**: Compare by effective high rank — the top of the run. The wheel (A-2-3-4-5) has effective high rank 5, not ace. {T,J,Q,K,A} > {9,T,J,Q,K} > ... > {A,2,3,4,5}
   - **High card / flush**: Compare ranks highest-first. {A,K,Q,J,9} > {A,K,Q,J,8}

4. **Populate the tables**: For each canonical form, compute its index via `flush_index()` or `non_flush_index()`, then store the assigned rank at that index.

The 3-card table is generated analogously with 455 entries, using only high card / pair / three-of-a-kind classification.

**Table format**: Tables are stored as Python `tuple[int, ...]` literals in source code. At ~15 KB for the 5-card tables, embedding directly in source is simpler than managing separate binary files. The tables are generated by a standalone script (`scripts/generate_5card_table.py`) that can be re-run to verify correctness.

## Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                         Card Input                                   │
│                (strings, indices, or Card objects)                    │
└────────────────────────────┬─────────────────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────────────────┐
│  Layer 1: Card Normalization                                         │
│  (convert to index 0-51, extract rank 2-14, suit 0-3)               │
└────────────────────────────┬─────────────────────────────────────────┘
                             │
         ┌───────────────────┼───────────────────────┐
         │                   │                       │
         ▼                   ▼                       ▼
┌─────────────────┐ ┌─────────────────┐ ┌──────────────────────────┐
│ evaluate_3()    │ │ evaluate_5()    │ │  Game-Specific (Layer 3) │
│                 │ │                 │ │                          │
│ 1. Sort ranks   │ │ 1. Detect flush │ │  evaluate_7(cards)       │
│ 2. Compute hash │ │ 2. Sort ranks   │ │    21 combos → eval_5    │
│ 3. Array lookup │ │ 3. Compute hash │ │                          │
│                 │ │ 4. Array lookup │ │  evaluate_6(cards)       │
│ 455-entry table │ │                 │ │    6 combos → eval_5     │
│ (~1 KB)         │ │ ~15 KB tables   │ │                          │
│                 │ │                 │ │  evaluate_omaha(h, b)    │
│                 │ │                 │ │    60 combos → eval_5    │
└────────┬────────┘ └────────┬────────┘ └────────────┬─────────────┘
         │                   │                       │
         │                   └───────────┬───────────┘
         │                               │
         ▼                               ▼
┌─────────────────┐     ┌──────────────────────────────────────────┐
│ 3-Card Rank     │     │            5-Card Rank (int)             │
│ (int, 0-454)    │     │              1-7462, higher wins         │
│ higher wins     │     │                                          │
│                 │     │  hand_type_from_rank(rank) → HandType    │
│ Separate scale, │     │    (simple range check, part of API)     │
│ not comparable  │     │                                          │
│ to 5-card ranks │     │                                          │
└─────────────────┘     └──────────────────────────────────────────┘
```

## Usage Examples

These examples explore how callers interact with the system. They are meant to surface API design questions, not prescribe syntax.

### Example 1: Comparing Two 5-Card Hands

```python
# Who wins: pair of aces or flush?
hand_a = ["Ah", "Ad", "Ks", "Qc", "Jh"]  # Pair of aces
hand_b = ["2h", "5h", "8h", "Th", "Kh"]   # King-high flush

rank_a = evaluate_5(hand_a)
rank_b = evaluate_5(hand_b)

assert rank_b > rank_a  # Flush wins
```

The caller gets a single integer. Comparison is just `>`. No need to know hand types to determine the winner.

### Example 2: Texas Hold'em (7 Cards → Best 5)

```python
hole = ["Ah", "Kh"]
board = ["2h", "7h", "Th", "Js", "3c"]

rank = evaluate(hole + board)  # ace-high flush
```

**Resolved**: `evaluate` returns rank only (Option A). Since it iterates 21 combinations internally, it can optionally track which 5 cards produced the best rank. Best-hand extraction is available as a separate function when needed, keeping the hot path (rank comparison) as lean as possible.

### Example 3: Monte Carlo Equity Calculation

```python
# How often does AhKh win vs QsQd with random boards?
wins = 0
trials = 1_000_000

for _ in range(trials):
    board = deal_random(5, exclude=["Ah", "Kh", "Qs", "Qd"])
    rank_a = evaluate(["Ah", "Kh"] + board)
    rank_b = evaluate(["Qs", "Qd"] + board)
    if rank_a > rank_b:
        wins += 1

equity = wins / trials
```

This is the hot path. `evaluate` is called 2 million times. Only the rank integer matters here — nobody needs to know which 5 cards formed each hand.

### Example 4: Omaha (Must Use Exactly 2 Hole Cards)

```python
hole = ["Ah", "Kh", "Qd", "Jc"]
board = ["2h", "7h", "Th", "5s", "3c"]

rank = evaluate_omaha(hole, board)
```

Internally this evaluates C(4,2) × C(5,3) = 60 five-card hands and returns the max rank. The API enforces the Omaha constraint — the caller shouldn't have to generate the 60 combinations themselves.

### Example 5: Chinese Poker Front Hand

```python
front_a = ["Ah", "Ad", "Ks"]  # Pair of aces, king kicker
front_b = ["Kh", "Kd", "Kc"]  # Trip kings

rank_a = evaluate_3(front_a)  # 3-card rank (pair of aces)
rank_b = evaluate_3(front_b)  # 3-card rank (trip kings)

assert rank_b > rank_a  # Trips beat a pair
```

Note: 3-card ranks (0-454) are on a separate scale from 5-card ranks (1-7462). Using a separate `evaluate_3` function makes this distinction explicit — callers compare front-to-front and mid-to-mid, and mixing the two is a visible API mismatch rather than a silent numeric comparison.

### Example 6: Tie Detection

```python
hand_a = ["Ah", "Kd", "Qc", "Js", "9h"]
hand_b = ["As", "Kh", "Qd", "Jc", "9d"]

rank_a = evaluate_5(hand_a)
rank_b = evaluate_5(hand_b)

assert rank_a == rank_b  # Same equivalence class = tie
```

Equal ranks mean a tie. This falls out naturally from the equivalence class design.

### API Entry Points

`evaluate(cards)` dispatches based on `len(cards)` for **5, 6, and 7-card hands** — all return ranks on the same 1-7462 scale. `evaluate_5(cards)` is also public as the core Layer 2 evaluator; `evaluate(cards)` calls it directly for 5-card input. `hand_type_from_rank(rank)` maps a rank to its hand type via a simple range check (equivalence classes are contiguous within hand types).

`evaluate_3(cards)` is a **separate function** returning ranks on the 0-454 scale. Keeping it separate prevents silent cross-scale comparison — a caller can't accidentally compare a 3-card rank to a 5-card rank through the same function.

`evaluate_omaha(hole, board)` is also separate due to its distinct signature (two arguments with a game-specific constraint).

## Resolved Decisions Summary

| Decision | Resolution |
|----------|-----------|
| 5-card key representation | Perfect hash via combinatorial indexing |
| 7-card evaluation strategy | Iterate 21 combinations; direct lookup table as future optimization behind same API |
| API return values | Rank-only from core evaluators; best-hand extraction as separate function |
| API entry point | `evaluate(cards)` for 5/6/7-card (same rank scale); `evaluate_3(cards)` separate (different scale); `evaluate_omaha(hole, board)` separate (different signature) |
| `hand_type_from_rank()` | Part of public API (simple range check); 3-card variant needed for `evaluate_3` results |
| 3-card evaluation | Separate 455-entry table for Chinese poker front hand |
| Input validation | Trust input in hot path; validate at system boundaries (card parsing, card count dispatch) |
| Table format | Python tuple literals embedded in source; generated by standalone scripts |
| Architecture | Three layers: tables, core evaluators, game-specific combinatoric functions |

## Implementation Sequence

The natural build order, where each step can be tested before moving to the next:

1. Combinatorial index functions (`flush_index`, `non_flush_index`, `three_card_index`) with exhaustive tests (no collisions, no gaps except the 13 expected holes, correct range)
2. 5-card and 3-card lookup table generation
3. `evaluate()` dispatcher, `evaluate_3()`, and game-specific functions (`evaluate_omaha`)
4. Benchmarking
