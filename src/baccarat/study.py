"""Questions that need the C++ engine: betting systems, card counting and streaks."""

from __future__ import annotations

from math import sqrt
from typing import Dict, List, NamedTuple, Tuple

from .engine import run
from .exact import full_shoe

SYSTEMS = {"banker": "Always banker", "player": "Always player", "streak": "Follow the last winner",
           "against": "Bet against the last winner", "tie": "Always tie"}


class Record(NamedTuple):
    name: str
    bets: int
    edge: float   # what the house kept of every dollar
    error: float  # standard error of that


def play_systems(shoes: int = 200_000, seed: int = 2026, threads: int = 0) -> Tuple[List[Record], dict]:
    raw = run("simulate", "--shoes", shoes, "--seed", seed, "--threads", threads)
    records = []
    for key, name in SYSTEMS.items():
        tally = raw["systems"][key]
        mean = tally["cents"] / tally["bets"] / 100
        variance = tally["squares"] / tally["bets"] / 10_000 - mean * mean
        records.append(Record(name, tally["bets"], -mean, sqrt(variance / tally["bets"])))
    return records, raw


def count_cards(shoes: int = 1_000, seed: int = 2026) -> dict:
    """A player who works out the exact odds before every hand and only bets when ahead."""
    return run("simulate", "--shoes", shoes, "--seed", seed, "--count")


def edges_for(shoe: List[int]) -> Dict[str, float]:
    """The house edge on the three main bets for any shoe, listed by card value."""
    ways = run("exact", "--shoe", ",".join(map(str, shoe)))
    total = ways["player"] + ways["banker"] + ways["tie"]
    return {"banker": (ways["player"] - 0.95 * ways["banker"]) / total,
            "player": (ways["banker"] - ways["player"]) / total,
            "tie": 1 - 9 * ways["tie"] / total}


def removal_effects(decks: int = 8) -> List[Dict[str, float]]:
    """How much the house edge moves when one card of each value leaves the shoe."""
    before, effects = edges_for(full_shoe(decks)), []
    for value in range(10):
        shoe = full_shoe(decks)
        shoe[value] -= 1
        after = edges_for(shoe)
        effects.append({bet: after[bet] - before[bet] for bet in before})
    return effects
