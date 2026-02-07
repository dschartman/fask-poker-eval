from enum import IntEnum


class HandType(IntEnum):
    HIGH_CARD = 0
    PAIR = 1
    TWO_PAIR = 2
    THREE_OF_A_KIND = 3
    STRAIGHT = 4
    FLUSH = 5
    FULL_HOUSE = 6
    FOUR_OF_A_KIND = 7
    STRAIGHT_FLUSH = 8

    def __str__(self):
        return [
            "High Card",
            "Pair",
            "Two Pair",
            "Three of a Kind",
            "Straight",
            "Flush",
            "Full House",
            "Four of a Kind",
            "Straight Flush",
        ][self.value]


# 5-card rank boundaries (ranks 1-7462, assigned weakest-first)
_5CARD_BOUNDARIES = (
    (1277, HandType.HIGH_CARD),
    (4137, HandType.PAIR),
    (4995, HandType.TWO_PAIR),
    (5853, HandType.THREE_OF_A_KIND),
    (5863, HandType.STRAIGHT),
    (7140, HandType.FLUSH),
    (7296, HandType.FULL_HOUSE),
    (7452, HandType.FOUR_OF_A_KIND),
    (7462, HandType.STRAIGHT_FLUSH),
)


def hand_type_from_rank(rank: int) -> HandType:
    """Map a 5-card rank (1-7462) to its HandType. Simple range check."""
    for upper, hand_type in _5CARD_BOUNDARIES:
        if rank <= upper:
            return hand_type
    raise ValueError(f"Invalid 5-card rank: {rank}")


def hand_type_from_3card_rank(rank: int) -> HandType:
    """Map a 3-card rank (0-454) to its HandType."""
    if rank <= 285:
        return HandType.HIGH_CARD
    if rank <= 441:
        return HandType.PAIR
    if rank <= 454:
        return HandType.THREE_OF_A_KIND
    raise ValueError(f"Invalid 3-card rank: {rank}")
