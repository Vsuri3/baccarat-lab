// The rules of baccarat. Nobody makes a decision: the cards decide everything.
#pragma once

#include <array>
#include <cstdint>

namespace baccarat {

// Cards are stored by what they are worth: aces 1, tens and pictures 0.
using Counts = std::array<int, 10>;

inline Counts full_shoe(int decks) {
    Counts counts;
    counts.fill(4 * decks);
    counts[0] = 16 * decks;
    return counts;
}

constexpr int none = 10;  // "the player did not draw"

constexpr bool natural(int player, int banker) { return player >= 8 || banker >= 8; }
constexpr bool player_draws(int total) { return total <= 5; }

// The famous table. It depends on the banker's total and the player's third card.
constexpr bool banker_draws(int total, int third) {
    if (third == none) return total <= 5;
    switch (total) {
        case 0: case 1: case 2: return true;
        case 3: return third != 8;
        case 4: return third >= 2 && third <= 7;
        case 5: return third >= 4 && third <= 7;
        case 6: return third == 6 || third == 7;
        default: return false;
    }
}

struct Hand {
    int player = 0, banker = 0;              // final totals
    int player_cards = 2, banker_cards = 2;
    int winner() const { return player > banker ? 0 : banker > player ? 1 : 2; }
};

// Plays a hand. `next` returns the value of the next card from the shoe.
template <class Next>
Hand deal(Next&& next) {
    Hand hand;
    const int p1 = next(), b1 = next(), p2 = next(), b2 = next();
    hand.player = (p1 + p2) % 10;
    hand.banker = (b1 + b2) % 10;
    if (natural(hand.player, hand.banker)) return hand;
    int third = none;
    if (player_draws(hand.player)) {
        third = next();
        hand.player = (hand.player + third) % 10;
        hand.player_cards = 3;
    }
    if (banker_draws(hand.banker, third)) {
        hand.banker = (hand.banker + next()) % 10;
        hand.banker_cards = 3;
    }
    return hand;
}

}  // namespace baccarat
