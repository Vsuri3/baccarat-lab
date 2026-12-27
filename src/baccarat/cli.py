"""Command line interface: ``python -m baccarat <command>``."""

from __future__ import annotations

import argparse
from pathlib import Path
from random import Random
from typing import Optional, Sequence

from . import __version__
from .charts import write_figures
from .exact import DEALS_IN_8_DECKS, banker_draws, house_edges, odds
from .stats import wilson_interval, z_score
from .study import count_cards, play_systems

FACES = ["10", "A", "2", "3", "4", "5", "6", "7", "8", "9"]


def _report(args: argparse.Namespace) -> None:
    records, raw = play_systems(args.shoes, args.seed)
    print(f"\n{raw['hands']:,} hands from {args.shoes:,} shoes of eight decks, seed {args.seed}.\n")
    print(f"{'winner':<10}{'exact':>9}{'simulated (95% CI)':>32}{'z':>8}")
    print("-" * 59)
    for name, exact in zip(("Player", "Banker", "Tie"), odds()):
        hits, hands = raw[name.lower()], raw["hands"]
        low, high = wilson_interval(hits, raw["hands"])
        print(f"{name:<10}{float(exact):>9.4%}{f'{hits / hands:.4%} [{low:.4%}, {high:.4%}]':>32}"
              f"{z_score(hits, raw['hands'], float(exact)):>+8.2f}")
    print(f"\nThe exact column counts all {DEALS_IN_8_DECKS:,} ways to deal six cards.")
    print(f"\n{'bet':<24}{'pays':>20}{'house edge':>13}")
    print("-" * 57)
    for name, (edge, pays) in house_edges().items():
        print(f"{name:<24}{pays:>20}{float(edge):>13.2%}")
    print(f"\n{'system':<28}{'cost per $100 bet':>19}")
    print("-" * 47)
    for r in records:
        print(f"{r.name:<28}{f'${100 * r.edge:.2f} ± {196 * r.error:.2f}':>19}")
    print(f"\nThe C++ engine took {raw['seconds']:.2f}s.")


def _hand(args: argparse.Namespace) -> None:
    rng = Random(args.seed)
    shoe = [value for value in range(13) for _ in range(32)]
    cards = rng.sample(shoe, 6)
    worth = [card if 1 <= card <= 9 else 0 for card in cards]
    names = [FACES[w] if w or card == 0 else {10: "J", 11: "Q", 12: "K"}[card] for w, card in zip(worth, cards)]
    player, banker = [0, 2], [1, 3]
    p, b = (worth[0] + worth[2]) % 10, (worth[1] + worth[3]) % 10
    print(f"\nPlayer: {names[0]} {names[2]}, which makes {p}")
    print(f"Banker: {names[1]} {names[3]}, which makes {b}")
    if max(p, b) >= 8:
        print("An 8 or 9 with two cards is a natural, so nobody draws.")
    else:
        third, at = None, 4
        if p <= 5:
            third, at = worth[4], 5
            p = (p + third) % 10
            player.append(4)
            print(f"The player has 5 or less and draws {names[4]}, which makes {p}")
        else:
            print("The player has 6 or 7 and stands.")
        reason = "the player stood" if third is None else f"the player drew {names[4]}"
        if banker_draws(b, third):
            before, b = b, (b + worth[at]) % 10
            banker.append(at)
            print(f"The banker has {before} and {reason}, so the banker draws {names[at]}, which makes {b}")
        else:
            print(f"The banker has {b} and {reason}, so the banker stands.")
    print(f"\n{'Player wins' if p > b else 'Banker wins' if b > p else 'Tie'}, {max(p, b)} to {min(p, b)}.")


def _count(args: argparse.Namespace) -> None:
    raw = count_cards(args.shoes, args.seed)
    c = raw["counter"]
    print(f"\nA computer works out the exact odds before each of {c['hands']:,} hands and only bets when ahead.\n")
    print(f"Hands worth betting on:      {c['chances']:,} ({c['chances'] / c['hands']:.2%})")
    print(f"Average edge on those:       {c['promised'] / max(1, c['chances']):.2%}")
    print(f"Expected profit per shoe:    {100 * c['promised'] / raw['shoes']:.2f} cents, betting $1 at a time")
    print(f"What it really won:          ${c['cents'] / 100:,.2f} in total")
    print(f"\nThe engine took {raw['seconds']:.1f}s.")


def _figures(args: argparse.Namespace) -> None:
    for path in write_figures(args.out, args.seed):
        print(f"wrote {path}")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="baccarat", description="Baccarat, exact and simulated.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, run, shoes, text in (("report", _report, 200_000, "compare theory and simulation for every bet"),
                                   ("count", _count, 1_000, "see what perfect card counting is worth")):
        command = commands.add_parser(name, help=text)
        command.add_argument("--shoes", type=int, default=shoes)
        command.add_argument("--seed", type=int, default=2026)
        command.set_defaults(run=run)
    hand = commands.add_parser("hand", help="deal one hand and explain every step")
    hand.add_argument("--seed", type=int, help="leave out for a different hand every time")
    hand.set_defaults(run=_hand)
    figures = commands.add_parser("figures", help="regenerate the SVG charts")
    figures.add_argument("--out", type=Path, default=Path("docs/figures"))
    figures.add_argument("--seed", type=int, default=2026)
    figures.set_defaults(run=_figures)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        args.run(args)
    except ValueError as error:
        parser.error(str(error))
    except KeyboardInterrupt:
        print()
    return 0
