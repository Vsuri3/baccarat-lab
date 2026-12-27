# The mathematics

**Contents:** [The game](#1-the-game) · [Counting every hand](#2-counting-every-hand) · [House edges](#3-house-edges) · [The banker's rule](#4-is-the-bankers-rule-any-good) · [Systems](#5-why-no-system-works) · [Counting cards](#6-counting-cards) · [Simulation](#7-how-far-to-trust-the-simulation) · [Limits](#8-what-this-does-not-model)

## 1. The game

Aces count 1, tens and pictures count 0, and a hand is worth the last digit of its sum. Both sides get two cards. If either has 8 or 9, the hand is over. Otherwise the player draws on 5 or less, and then the banker draws or stands by this table:

| Banker has | Draws when the player's third card is |
|---|---|
| 0, 1, 2 | anything |
| 3 | anything but 8 |
| 4 | 2 to 7 |
| 5 | 4 to 7 |
| 6 | 6 or 7 |
| 7 | never |

If the player stood, the banker draws on 5 or less.

## 2. Counting every hand

A hand uses at most six cards. The number of ways to take six cards in order from eight decks is

$$416 \cdot 415 \cdot 414 \cdot 413 \cdot 412 \cdot 411 = 4{,}998{,}398{,}275{,}503{,}360.$$

When a hand uses only four or five, the unused cards can be anything, so its count is multiplied by the number of ways to pick them. That way every deal is counted exactly once and all the answers have the same denominator.

Visiting them one at a time would take years. But suits don't matter and neither does the difference between a king and a ten, so there are only 10 kinds of card. If $n_v$ cards of value $v$ are left, a sequence of values stands for $n_{v_1} \cdot n_{v_2} \cdots$ real sequences, with each count going down by one as a card is taken. Swapping a side's first two cards changes nothing, which saves another factor of about four.

| | Ways | Chance |
|---|---|---|
| Banker | 2,292,252,566,437,888 | 45.8597% |
| Player | 2,230,518,282,592,256 | 44.6247% |
| Tie | 475,627,426,473,216 | 9.5156% |

These fit in 64-bit integers, so nothing is ever rounded. [`exact.py`](../src/baccarat/exact.py) does the same count in Python with a different loop order and gets the same three numbers.

## 3. House edges

Let $P$, $B$ and $T$ be the three chances. Ties return bets on player and banker. The average loss per dollar is

$$\text{player: } B - P = 1.24\\%, \qquad \text{banker: } P - 0.95B = 1.06\\%, \qquad \text{tie: } 1 - 9T = 14.36\\%.$$

Without the commission the banker bet would have an edge of $B - P = 1.24\\%$ *for you*, which is why the commission exists.

![What every bet costs](figures/bets.svg)

## 4. Is the banker's rule any good?

For a banker total $b$ and a player's third card $t$, look at every way the hand could have got there. Weight each one by its number of ways, and compare the banker's average result (win = 1, tie = 0, loss = −1) when drawing and when standing. [`banker_choices()`](../src/baccarat/exact.py) does this with exact fractions.

There are $8 \times 11 = 88$ situations. The rule picks the better option in 86.

- **Banker 6, player stood.** The player has 6 or 7. Standing on 6 can only tie or lose. Drawing is better by 7.9 cents per dollar.
- **Banker 4, player drew an ace.** Drawing is better by 0.19 cents, which is as close as it gets.

![Gain from drawing in every situation](figures/rule.svg)

## 5. Why no system works

Let $e_1$ and $e_2$ be the edges on banker and player. A system looks at the past and picks one of them, so its average cost is

$$w\thinspace e_1 + (1 - w)\thinspace e_2$$

where $w$ is how often it picks banker. As long as the past doesn't change the odds of the next hand, that is always between 1.06% and 1.24%.

The past does change the odds a little, because cards leave the shoe. Section 6 measures how much. For streaks, the test is the length of runs. If each decided hand goes to the banker with chance $p = B/(B+P) = 0.5068$, independently, then a run has length $n$ with chance

$$\tfrac12 \left( p^{n-1}(1-p) + (1-p)^{n-1}p \right).$$

![Streak lengths](figures/streaks.svg)

The bars sit on the dots. One-hand streaks are slightly more common than predicted (50.6% against 50.0%) because streaks cut off by the end of a shoe aren't counted, and long ones get cut off more often.

## 6. Counting cards

Removing one card changes the edges by at most about 0.012 percentage points on banker and player. Taking out a 4 helps the banker bet the most, and taking out a 6 hurts it the most. The house starts more than a full point ahead, so it takes a very lopsided shoe to catch up.

`make count` plays the best counter there could be: one that knows every card left and recounts every possible hand before betting. Over 245,396 hands the best bet had a positive edge 0.6% of the time.

![Edge by how much of the shoe is gone](figures/counting.svg)

The luckiest edges are large, but they come in the last few hands, when only a handful of cards are left.

## 7. How far to trust the simulation

A rate $p$ measured over $n$ hands has standard error $\sqrt{p(1-p)/n}$. With 16 million hands that's about 0.012 percentage points, which is enough to tell banker from player. Hands from the same shoe aren't fully independent, but the effect is tiny.

The systems all play the same shoes, so their results move together. Banker and player are almost mirror images: when one runs lucky, the other runs unlucky by nearly the same amount.

## 8. What this does not model

- **Bad shuffles.** Everything here assumes every order of the shoe is equally likely.
- **Edge sorting and other tricks.** People have beaten baccarat by reading marks on the cards. That isn't maths.
- **Side bets that depend on suits.** The ones here only depend on card values and ranks.

This is maths about cards, not advice about money.

## Further reading

- E. O. Thorp and W. E. Walden, "A Favorable Side Bet in Nevada Baccarat", *Journal of the American Statistical Association* 61(314), 1966.
- E. O. Thorp, *The Mathematics of Gambling*, 1984. The chapter on baccarat reaches the same conclusion about counting.
