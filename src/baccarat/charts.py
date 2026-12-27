"""The README charts. ``python -m baccarat figures`` rebuilds all of them from the engine."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from .canvas import AXIS, BLUE, GREEN, GRID, INK, MUTED, ORANGE, Canvas
from .exact import banker_choices, banker_draws, house_edges, odds
from .study import count_cards, play_systems


def bets_chart() -> str:
    """What each bet costs."""
    c = Canvas(860, 440, "Two good bets and a table full of bad ones",
               "What the casino keeps of every $100 bet, on average. Exact, eight decks.")
    left, right = 250, 760
    for i, (name, (edge, pays)) in enumerate(house_edges().items()):
        y, cost = 92 + i * 40, 100 * float(edge)
        c.text(left - 14, y + 12, name, size=14, weight=600, anchor="end")
        c.text(left - 14, y + 27, f"pays {pays}", size=11, fill=MUTED, anchor="end")
        c.rect(left, y, (right - left) * cost / 15, 24, BLUE if cost < 1.3 else ORANGE, 3)
        c.text(left + (right - left) * cost / 15 + 10, y + 17, f"${cost:.2f}", size=14, weight=600)
    c.line((left, 84), (left, 408), AXIS)
    return c.render()


def rule_chart() -> str:
    """The banker's drawing rule next to what would really be best for the banker."""
    c = Canvas(860, 470, "The banker's rule is almost perfect, but not quite",
               "What the banker gains by drawing instead of standing, in cents per $1 bet. "
               "Outlined: the rule gets it wrong.")
    left, top, w, h = 150, 128, 58, 36
    gains = banker_choices()
    columns = [None, *range(10)]
    c.text(left + 5.5 * w, top - 34, "Player's third card", size=13, fill=MUTED, anchor="middle")
    c.text(left - 16, top - 12, "Banker has", size=13, fill=MUTED, anchor="end")
    for j, third in enumerate(columns):
        label = "none" if third is None else "10/face" if third == 0 else "ace" if third == 1 else str(third)
        c.text(left + (j + 0.5) * w, top - 12, label, size=12, fill=MUTED, anchor="middle")
    for i in range(8):
        c.text(left - 16, top + i * h + 23, str(i), size=14, weight=600, anchor="end")
        for j, third in enumerate(columns):
            gain, x, y = float(gains[i, third]), left + j * w, top + i * h
            if (gain > 0) != banker_draws(i, third):
                c.rect(x - 1, y - 1, w, h, INK, 4)
            c.rect(x + 1.5, y + 1.5, w - 5, h - 5, GREEN if banker_draws(i, third) else ORANGE, 3)
            c.text(x + w / 2 - 1, y + 22, f"{100 * gain:+.1f}" if abs(gain) < 0.1 else f"{100 * gain:+.0f}",
                   size=12, fill="#ffffff", anchor="middle", weight=600)
    c.rect(left, 432, 14, 14, GREEN, 3)
    c.text(left + 22, 444, "The rule says draw", size=13)
    c.rect(left + 190, 432, 14, 14, ORANGE, 3)
    c.text(left + 212, 444, "The rule says stand", size=13)
    return c.render()


def streaks_chart(shoes: int = 100_000, seed: int = 2026) -> str:
    """Streaks happen exactly as often as they should if the shoe has no memory."""
    raw = play_systems(shoes, seed)[1]
    runs, chance = raw["runs"][1:13], odds()
    banker = float(chance.banker / (chance.banker + chance.player))
    total = sum(raw["runs"])
    c = Canvas(860, 430, "Streaks look like patterns. They're just luck",
               f"How long winning streaks last, in {raw['hands'] / 1e6:.1f} million hands. "
               "Bars: dealt. Dots: a coin with no memory.")
    left, right, top, bottom = 72, 800, 96, 356
    slot = (right - left) / len(runs)

    def y(share: float) -> float:
        return bottom - (bottom - top) * share / 0.55

    for tick in (0, 0.1, 0.2, 0.3, 0.4, 0.5):
        c.line((left, y(tick)), (right, y(tick)), GRID if tick else AXIS)
        c.text(left - 10, y(tick) + 4, f"{tick:.0%}", fill=MUTED, anchor="end")
    for i, n in enumerate(runs):
        x, length = left + i * slot, i + 1
        c.rect(x + 7, y(n / total), slot - 14, bottom - y(n / total), BLUE, 3)
        # Half of all streaks belong to each side, because they take turns.
        expected = (banker ** i * (1 - banker) + (1 - banker) ** i * banker) / 2
        c.dot(x + slot / 2, y(expected), ORANGE)
        c.text(x + slot / 2, bottom + 22, str(length), fill=MUTED, anchor="middle")
    c.text((left + right) / 2, bottom + 48, "Hands won in a row by the same side", fill=MUTED, anchor="middle")
    return c.render()


def counting_chart(shoes: int = 3_000, seed: int = 2026) -> str:
    """Even perfect card counting finds almost nothing."""
    counter = count_cards(shoes, seed)["counter"]
    hands, sums = counter["hands_by_depth"], counter["sum_by_depth"]
    share = counter["chances"] / counter["hands"]
    c = Canvas(860, 440, "Perfect card counting is nearly worthless here",
               f"Edge on the best bet as the shoe runs down, over {counter['hands']:,} hands. "
               f"Only {share:.1%} of hands were worth a bet.")
    left, right, top, bottom, low, high = 84, 640, 96, 366, -2.0, 1.0

    def y(edge: float) -> float:
        return bottom - (bottom - top) * (min(high, max(low, edge)) - low) / (high - low)

    for tick in (-2, -1.5, -1, -0.5, 0, 0.5, 1):
        c.line((left, y(tick)), (right, y(tick)), GRID if tick else MUTED)
        c.text(left - 10, y(tick) + 4, f"{tick:+.1f}%" if tick else "0", fill=MUTED, anchor="end")
    depths = [d for d in range(16) if hands[d]]
    x = [left + (right - left) * (d + 0.5) / 16 for d in range(16)]
    c.path([(x[d], y(100 * sums[d] / hands[d])) for d in depths], BLUE)
    top_line = [(x[d], y(100 * counter["top_by_depth"][d])) for d in depths]
    c.path(top_line, ORANGE)
    for d in range(0, 17, 4):
        c.text(left + (right - left) * d / 16, bottom + 22, f"{d / 16:.0%}", fill=MUTED, anchor="middle")
    c.text((left + right) / 2, bottom + 48, "How much of the shoe has been dealt", fill=MUTED, anchor="middle")
    c.text(right + 14, top_line[-1][1] + 4, "Luckiest hand", size=14, weight=600)
    c.text(right + 14, top_line[-1][1] + 21, "off the top of the chart", fill=MUTED)
    c.text(right + 14, y(100 * sums[depths[-1]] / hands[depths[-1]]) + 4, "Average hand", size=14, weight=600)
    c.text(right + 14, y(100 * sums[depths[-1]] / hands[depths[-1]]) + 21, "always a losing bet", fill=MUTED)
    return c.render()


def draw_all(seed: int = 2026) -> Dict[str, str]:
    return {"bets.svg": bets_chart(), "rule.svg": rule_chart(), "streaks.svg": streaks_chart(seed=seed),
            "counting.svg": counting_chart(seed=seed)}


def write_figures(folder: Path, seed: int = 2026) -> List[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for name, svg in draw_all(seed).items():
        path = folder / name
        path.write_text(svg, encoding="utf-8")
        written.append(path)
    return written
