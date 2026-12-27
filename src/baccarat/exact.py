"""Exact odds for every bet, counted with whole numbers.

This is a second version of what the C++ engine does, written separately and in a different
order, so a mistake in either one shows up as a disagreement.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
from functools import lru_cache
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

DEALS_IN_8_DECKS = 416 * 415 * 414 * 413 * 412 * 411


def full_shoe(decks: int = 8) -> List[int]:
    """Cards by value: tens and pictures count as 0."""
    return [16 * decks] + [4 * decks] * 9


def banker_draws(total: int, third: Optional[int]) -> bool:
    """The banker's rule. ``third`` is the player's third card, or None if they stood."""
    if third is None:
        return total <= 5
    wanted = {3: {0, 1, 2, 3, 4, 5, 6, 7, 9}, 4: {2, 3, 4, 5, 6, 7}, 5: {4, 5, 6, 7}, 6: {6, 7}}
    return total <= 2 or third in wanted.get(total, ())


class Ending(NamedTuple):
    player: int
    banker: int
    player_cards: int
    banker_cards: int


@lru_cache(maxsize=None)
def endings(decks: int = 8) -> Dict[Ending, int]:
    """Every way a hand can end, with the number of ways to deal it (as six cards in order)."""
    shoe, size = full_shoe(decks), 52 * decks
    starts: Counter = Counter()
    for a in range(10):
        for b in range(10):
            starts[(a, b)] = 1
    found: Counter = Counter()
    for (a, c) in starts:
        for (b, d) in starts:
            left, ways = shoe[:], 1
            for card in (a, b, c, d):
                ways *= left[card]
                left[card] -= 1
            player, banker = (a + c) % 10, (b + d) % 10
            if max(player, banker) >= 8 or (player >= 6 and not banker_draws(banker, None)):
                found[Ending(player, banker, 2, 2)] += ways * (size - 4) * (size - 5)
            elif player >= 6:
                for card in range(10):
                    found[Ending(player, (banker + card) % 10, 2, 3)] += ways * left[card] * (size - 5)
            else:
                for third in range(10):
                    drawn, total = ways * left[third], (player + third) % 10
                    if not banker_draws(banker, third):
                        found[Ending(total, banker, 3, 2)] += drawn * (size - 5)
                        continue
                    left[third] -= 1
                    for card in range(10):
                        found[Ending(total, (banker + card) % 10, 3, 3)] += drawn * left[card]
                    left[third] += 1
    return dict(found)


class Odds(NamedTuple):
    player: Fraction
    banker: Fraction
    tie: Fraction


def odds(decks: int = 8) -> Odds:
    counts = endings(decks)
    total = sum(counts.values())
    return Odds(
        Fraction(sum(n for e, n in counts.items() if e.player > e.banker), total),
        Fraction(sum(n for e, n in counts.items() if e.player < e.banker), total),
        Fraction(sum(n for e, n in counts.items() if e.player == e.banker), total),
    )


def house_edges(decks: int = 8) -> Dict[str, Tuple[Fraction, str]]:
    """What the casino keeps of every dollar, on average, for each bet and what it pays."""
    counts = endings(decks)
    total = sum(counts.values())

    def chance(test) -> Fraction:
        return Fraction(sum(n for ending, n in counts.items() if test(ending)), total)

    player, banker, tie = odds(decks)
    six = chance(lambda e: e.banker == 6 > e.player)
    dragon = chance(lambda e: e.banker == 7 > e.player and e.banker_cards == 3)
    panda = chance(lambda e: e.player == 8 > e.banker and e.player_cards == 3)
    pair = Fraction(4 * decks - 1, 52 * decks - 1)
    edges = {
        "Banker": (player - Fraction(19, 20) * banker, "19 to 20"),
        "Player": (banker - player, "1 to 1"),
        "Banker, no commission": (player - banker + six / 2, "1 to 1, half on a 6"),
        "Tie at 9 to 1": (1 - 10 * tie, "9 to 1"),
        "Dragon 7": (1 - 41 * dragon, "40 to 1"),
        "Panda 8": (1 - 26 * panda, "25 to 1"),
        "Player or banker pair": (1 - 12 * pair, "11 to 1"),
        "Tie at 8 to 1": (1 - 9 * tie, "8 to 1"),
    }
    return dict(sorted(edges.items(), key=lambda item: item[1][0]))


def banker_choices(decks: int = 8) -> Dict[Tuple[int, Optional[int]], Fraction]:
    """How much the banker gains by drawing instead of standing, in every situation.

    Positive means drawing is better. The unit is the banker's average result on a $1 bet,
    ignoring commission.
    """
    shoe = full_shoe(decks)
    gain: Counter = Counter()
    weight: Counter = Counter()

    def compare(player: int, banker: int, third: Optional[int], left: Sequence[int], ways: int) -> None:
        def result(total: int) -> int:
            return (total > player) - (total < player)
        cards = sum(left)
        drawn = sum(n * result((banker + card) % 10) for card, n in enumerate(left))
        gain[(banker, third)] += ways * (Fraction(drawn, cards) - result(banker))
        weight[(banker, third)] += ways

    # Only the player's total and the cards that are gone matter, so pairs go in once.
    for a in range(10):
        for c in range(a, 10):
            player = (a + c) % 10
            if player >= 8:
                continue
            for b in range(10):
                for d in range(b, 10):
                    banker = (b + d) % 10
                    if banker >= 8:
                        continue
                    left, ways = shoe[:], (1 if a == c else 2) * (1 if b == d else 2)
                    for card in (a, c, b, d):
                        ways *= left[card]
                        left[card] -= 1
                    if player >= 6:
                        compare(player, banker, None, left, ways)
                        continue
                    for third in range(10):
                        drawn = ways * left[third]
                        left[third] -= 1
                        compare((player + third) % 10, banker, third, left, drawn)
                        left[third] += 1
    return {spot: gain[spot] / weight[spot] for spot in gain}
