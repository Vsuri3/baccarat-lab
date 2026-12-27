<p align="center"><img src="docs/figures/banner.svg" alt="Baccarat Lab. Cards are dealt to the player and the banker until one side wins." width="100%"></p>

[![tests](https://github.com/Vsuri3/baccarat-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/Vsuri3/baccarat-lab/actions/workflows/ci.yml)

Baccarat has no decisions. You bet on the player, the banker or a tie, and the cards do the rest. **So is there a best strategy?**

Yes, and it's short: **bet on the banker, never on the tie, and ignore the scoreboard.** Banker costs $1.06 for every $100 you bet. The tie costs $14.36.

This project gets there by counting all **4,998,398,275,503,360** ways to deal six cards from eight decks, in C++ and again in Python. Then it deals millions of real shoes to test the popular systems, and gives card counting the best chance it could ever have.

![What the casino keeps from each bet](docs/figures/bets.svg)

## Try it

You need a C++17 compiler, `make` and Python 3.9 or newer. Nothing else to install.

```bash
git clone https://github.com/Vsuri3/baccarat-lab.git
cd baccarat-lab
make report
```

```text
16,360,650 hands from 200,000 shoes of eight decks, seed 2026.

winner        exact              simulated (95% CI)       z
-----------------------------------------------------------
Player     44.6247%   44.6076% [44.5835%, 44.6317%]   -1.39
Banker     45.8597%   45.8656% [45.8415%, 45.8898%]   +0.48
Tie         9.5156%      9.5268% [9.5125%, 9.5410%]   +1.54

system                        cost per $100 bet
-----------------------------------------------
Always banker                      $1.04 ± 0.04
Always player                      $1.26 ± 0.05
Follow the last winner             $1.12 ± 0.05
Bet against the last winner        $1.17 ± 0.05
Always tie                        $14.26 ± 0.13
```

`z` is the gap between theory and simulation in standard errors.

| Command | What it does |
|---|---|
| `make report` | Exact odds for every bet, checked by simulation |
| `make hand` | Deal one hand and explain every step |
| `make count` | See what perfect card counting is worth |
| `make figures` | Rebuild every chart in this README |
| `make test` | Run the C++ and Python tests |

There is also a **playable version**: open [`docs/index.html`](docs/index.html) in a browser after cloning, or [play it on my website](https://vanshsuri.tech/baccarat.html).

## The reasoning in one minute

1. **Why the banker wins more.** The banker goes last. When the player has drawn a third card, the banker's rule depends on what it was. That small advantage is worth 1.2% of hands.
2. **Why there's a commission.** If banker wins paid even money, you would have the edge. Taking 5% turns that into a 1.06% edge for the house, which is still the cheapest bet on the table.
3. **Why streaks don't help.** After the banker wins, the next hand is still almost exactly 45.9% banker. Whatever pattern you follow, you're only mixing banker and player bets, so you pay something between $1.06 and $1.24.

![Streaks are as long as a memoryless coin would make them](docs/figures/streaks.svg)

## The rule that isn't quite right

The banker's third card follows a famous and strange-looking table. The solver works out what would really be best for the banker in all 88 situations, and the table is right in **86** of them.

![What the banker gains by drawing](docs/figures/rule.svg)

When the player stands and the banker has 6, the banker should draw, because the player already has 6 or 7. And with 4 against an ace it's nearly a tie, but drawing is better by 0.2 cents. If the banker always played perfectly, the banker bet would be even better for you.

## What about counting cards?

In blackjack, counting works. Here a computer works out the exact odds before every single hand, which no person could do, and only bets when it's ahead.

![Edge on the best bet as the shoe runs down](docs/figures/counting.svg)

It gets to bet on about **0.6%** of hands, nearly all in the last quarter of the shoe. Betting $1 at a time, that's worth about a cent per shoe.

## Assumptions, and what breaks without them

| Assumption | If it fails |
|---|---|
| Eight decks | The edges barely move. Banker is 1.01% with one deck |
| 5% commission on banker | Paying even money but half on a winning 6 raises the cost to $1.46 |
| The tie pays 8 to 1 | At 9 to 1 it costs $4.84, which is better but still bad |
| The shoe is shuffled well | If it isn't, the past really could tell you something |
| The dealer stops 14 cards from the end | Going deeper would give a counter a few more chances |

[**docs/MATH.md**](docs/MATH.md) has the full derivations: how five quadrillion hands get counted in under a millisecond, where each house edge comes from, how the banker's rule was checked and why counting fails.

## How it works

```text
engine/
├── rng.hpp        xoshiro256++, with a private generator for each block of work
├── rules.hpp      the drawing rules
├── exact.hpp      counts every hand from any shoe
├── simulate.hpp   deals shoes, tries systems and counts cards
└── main.cpp       options in, JSON out
src/baccarat/
├── exact.py       a second exact count, plus the banker's rule
├── study.py       systems, card counting and removing cards
├── charts.py      draws the SVG charts from scratch
└── cli.py         command line interface
```

**Two independent routes to each answer.** The C++ engine and the Python solver were written separately and go through the cards in a different order. They agree on every one of the five quadrillion hands, and both match the published totals.

**Fast enough to count in real time.** Only a card's value matters and there are 10 of those, so the engine multiplies counts instead of visiting hands. That's why the card counter can redo the whole calculation before every hand.

**The same answer on any computer.** Every shoe has its own generator, so one thread and eight give identical results.

## Tests

```bash
make test
```

They compare the two exact counts with each other and with the published numbers, the simulator with the exact odds, and the drawing rules with hands worked out on paper.

In VS Code, <kbd>Cmd/Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>B</kbd> builds the engine and runs the report, and *Tasks: Run Task* lists the rest.

## License

[MIT](LICENSE)
