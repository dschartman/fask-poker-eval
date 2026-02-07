from enum import IntEnum
from typing import List


class Suit(IntEnum):
    CLUBS = 0
    DIAMONDS = 1
    HEARTS = 2
    SPADES = 3

    def __str__(self):
        return ["♣", "♦", "♥", "♠"][self.value]


class Rank(IntEnum):
    TWO = 0
    THREE = 1
    FOUR = 2
    FIVE = 3
    SIX = 4
    SEVEN = 5
    EIGHT = 6
    NINE = 7
    TEN = 8
    JACK = 9
    QUEEN = 10
    KING = 11
    ACE = 12

    def __str__(self):
        return ["2", "3", "4", "5", "6", "7", "8", "9", "T", "J", "Q", "K", "A"][
            self.value
        ]


class Card:
    __slots__ = ("rank", "suit", "index")

    def __init__(self, rank: Rank, suit: Suit):
        self.rank = rank
        self.suit = suit
        self.index = rank * 4 + suit

    @classmethod
    def from_string(cls, card_str: str) -> "Card":
        """Create card from string like 'As' (Ace of spades) or 'Td' (Ten of diamonds)"""
        rank_char = card_str[0].upper()
        suit_char = card_str[1].lower()

        rank_map = {
            "2": Rank.TWO,
            "3": Rank.THREE,
            "4": Rank.FOUR,
            "5": Rank.FIVE,
            "6": Rank.SIX,
            "7": Rank.SEVEN,
            "8": Rank.EIGHT,
            "9": Rank.NINE,
            "T": Rank.TEN,
            "J": Rank.JACK,
            "Q": Rank.QUEEN,
            "K": Rank.KING,
            "A": Rank.ACE,
        }

        suit_map = {
            "c": Suit.CLUBS,
            "d": Suit.DIAMONDS,
            "h": Suit.HEARTS,
            "s": Suit.SPADES,
        }

        return cls(rank_map[rank_char], suit_map[suit_char])

    @classmethod
    def from_index(cls, index: int) -> "Card":
        """Create card from index 0-51"""
        suit = Suit(index % 4)
        rank = Rank(index // 4)
        return cls(rank, suit)

    def __str__(self):
        return f"{self.rank}{self.suit}"

    def __repr__(self):
        return f"Card({self.rank}{self.suit})"

    def __eq__(self, other):
        return self.index == other.index

    def __hash__(self):
        return self.index

    def __lt__(self, other):
        return self.index < other.index


def string_to_cards(cards_str: str) -> List[Card]:
    """Convert string like 'AsKdQhJcTs' to list of cards"""
    cards = []
    for i in range(0, len(cards_str), 2):
        cards.append(Card.from_string(cards_str[i : i + 2]))
    return cards


def cards_to_string(cards: List[Card]) -> str:
    """Convert list of cards to string representation"""
    return "".join(str(card) for card in cards)
