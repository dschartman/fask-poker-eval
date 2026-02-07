"""Tests for generated lookup tables (Step 2).

These tests import from the generated tables.py. The generation script
must run before these tests pass.
"""

from fast_poker_eval.evaluator import flush_index, non_flush_index, three_card_index
from fast_poker_eval.tables import FLUSH_TABLE, NON_FLUSH_TABLE, THREE_CARD_TABLE


# --- FLUSH_TABLE tests ---


class TestFlushTableStructure:
    def test_length(self):
        assert len(FLUSH_TABLE) == 1287

    def test_all_values_in_valid_range(self):
        for v in FLUSH_TABLE:
            assert 1 <= v <= 7462

    def test_exactly_1287_distinct_values(self):
        assert len(set(FLUSH_TABLE)) == 1287


# --- NON_FLUSH_TABLE tests ---


class TestNonFlushTableStructure:
    def test_length(self):
        assert len(NON_FLUSH_TABLE) == 6188

    def test_exactly_13_sentinel_entries(self):
        sentinel_count = sum(1 for v in NON_FLUSH_TABLE if v == 0)
        assert sentinel_count == 13

    def test_non_sentinel_values_in_valid_range(self):
        for v in NON_FLUSH_TABLE:
            if v != 0:
                assert 1 <= v <= 7462

    def test_6175_distinct_non_zero_values(self):
        non_zero = [v for v in NON_FLUSH_TABLE if v != 0]
        assert len(set(non_zero)) == 6175


# --- Rank completeness (partition) ---


class TestRankCompleteness:
    def test_flush_and_non_flush_are_disjoint(self):
        flush_ranks = set(FLUSH_TABLE)
        non_flush_ranks = set(v for v in NON_FLUSH_TABLE if v != 0)
        assert flush_ranks & non_flush_ranks == set()

    def test_flush_and_non_flush_cover_all_ranks(self):
        flush_ranks = set(FLUSH_TABLE)
        non_flush_ranks = set(v for v in NON_FLUSH_TABLE if v != 0)
        assert flush_ranks | non_flush_ranks == set(range(1, 7463))


# --- THREE_CARD_TABLE tests ---


class TestThreeCardTableStructure:
    def test_length(self):
        assert len(THREE_CARD_TABLE) == 455

    def test_covers_full_range(self):
        assert set(THREE_CARD_TABLE) == set(range(455))


# --- Sentinel holes at expected indices ---


class TestSentinelHoles:
    def test_five_of_a_kind_indices_are_sentinel(self):
        for r in range(13):
            idx = non_flush_index([r, r, r, r, r])
            assert NON_FLUSH_TABLE[idx] == 0, f"5-of-a-kind rank {r} at index {idx} should be 0"


# --- Known boundary ranks ---


class TestKnownBoundaryRanks:
    def test_royal_flush(self):
        # A-K-Q-J-T suited → strongest hand
        idx = flush_index([8, 9, 10, 11, 12])
        assert FLUSH_TABLE[idx] == 7462

    def test_weakest_hand(self):
        # 2-3-4-5-7 offsuit → rank 1
        idx = non_flush_index([0, 1, 2, 3, 5])
        assert NON_FLUSH_TABLE[idx] == 1

    def test_steel_wheel(self):
        # A-2-3-4-5 suited → weakest straight flush
        idx = flush_index([0, 1, 2, 3, 12])
        assert FLUSH_TABLE[idx] == 7453

    def test_wheel_straight(self):
        # A-2-3-4-5 offsuit → weakest straight
        idx = non_flush_index([0, 1, 2, 3, 12])
        assert NON_FLUSH_TABLE[idx] == 5854


# --- Straight flush rankings ---


class TestStraightFlushRankings:
    """All 10 straight flushes ranked 7453-7462 in order of effective high rank."""

    STRAIGHT_PATTERNS = [
        [0, 1, 2, 3, 12],   # wheel (eff high = 3)
        [0, 1, 2, 3, 4],    # 6-high (eff high = 4)
        [1, 2, 3, 4, 5],    # 7-high
        [2, 3, 4, 5, 6],    # 8-high
        [3, 4, 5, 6, 7],    # 9-high
        [4, 5, 6, 7, 8],    # T-high
        [5, 6, 7, 8, 9],    # J-high
        [6, 7, 8, 9, 10],   # Q-high
        [7, 8, 9, 10, 11],  # K-high
        [8, 9, 10, 11, 12], # A-high (royal)
    ]

    def test_straight_flushes_are_exactly_7453_to_7462(self):
        ranks = [FLUSH_TABLE[flush_index(p)] for p in self.STRAIGHT_PATTERNS]
        assert ranks == list(range(7453, 7463))


# --- Non-flush straight rankings ---


class TestNonFlushStraightRankings:
    """All 10 non-flush straights ranked 5854-5863 in order of effective high rank."""

    STRAIGHT_PATTERNS = [
        [0, 1, 2, 3, 12],   # wheel
        [0, 1, 2, 3, 4],    # 6-high
        [1, 2, 3, 4, 5],    # 7-high
        [2, 3, 4, 5, 6],    # 8-high
        [3, 4, 5, 6, 7],    # 9-high
        [4, 5, 6, 7, 8],    # T-high
        [5, 6, 7, 8, 9],    # J-high
        [6, 7, 8, 9, 10],   # Q-high
        [7, 8, 9, 10, 11],  # K-high
        [8, 9, 10, 11, 12], # A-high
    ]

    def test_non_flush_straights_are_exactly_5854_to_5863(self):
        ranks = [NON_FLUSH_TABLE[non_flush_index(p)] for p in self.STRAIGHT_PATTERNS]
        assert ranks == list(range(5854, 5864))


# --- Hand type contiguity (spot checks) ---


class TestHandTypeContiguity:
    def test_straight_flush_ranks_in_flush_table(self):
        """All FLUSH_TABLE values in [7453, 7462] are straight flushes."""
        sf_indices = [i for i, v in enumerate(FLUSH_TABLE) if 7453 <= v <= 7462]
        assert len(sf_indices) == 10

    def test_high_card_ranks_in_non_flush_table(self):
        """All NON_FLUSH_TABLE values in [1, 1277] are high card hands."""
        hc_count = sum(1 for v in NON_FLUSH_TABLE if 1 <= v <= 1277)
        assert hc_count == 1277


# --- 3-card hand type boundaries ---


class TestThreeCardBoundaries:
    def test_weakest_high_card(self):
        # 2-3-4 → weakest 3-card hand
        assert THREE_CARD_TABLE[three_card_index([0, 1, 2])] == 0

    def test_strongest_high_card(self):
        # Q-K-A → strongest high card
        assert THREE_CARD_TABLE[three_card_index([10, 11, 12])] == 285

    def test_weakest_pair(self):
        # 2-2-3 → weakest pair
        assert THREE_CARD_TABLE[three_card_index([0, 0, 1])] == 286

    def test_strongest_pair(self):
        # A-A-K → strongest pair
        assert THREE_CARD_TABLE[three_card_index([11, 12, 12])] == 441

    def test_weakest_trips(self):
        # 2-2-2 → weakest trips
        assert THREE_CARD_TABLE[three_card_index([0, 0, 0])] == 442

    def test_strongest_trips(self):
        # A-A-A → strongest trips
        assert THREE_CARD_TABLE[three_card_index([12, 12, 12])] == 454
