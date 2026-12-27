// Checks the C++ engine against published numbers. No test framework needed.
#include <cstdio>

#include "simulate.hpp"

using namespace baccarat;

static int failures = 0;

#define CHECK(condition)                                                    \
    do {                                                                    \
        if (!(condition)) {                                                 \
            std::printf("FAILED line %d: %s\n", __LINE__, #condition);      \
            ++failures;                                                     \
        }                                                                   \
    } while (false)

static void counts_match_the_published_ones() {
    const Ways ways = count_ways(full_shoe(8));
    CHECK(ways.banker == 2292252566437888ULL);
    CHECK(ways.player == 2230518282592256ULL);
    CHECK(ways.tie == 475627426473216ULL);
    CHECK(ways.total() == 416ULL * 415 * 414 * 413 * 412 * 411);
}

static void tiny_shoes() {
    // Six tens: everybody has 0 whatever happens.
    CHECK(count_ways({6, 0, 0, 0, 0, 0, 0, 0, 0, 0}).tie == 720);
    // Not enough cards for a hand.
    CHECK(count_ways({5, 0, 0, 0, 0, 0, 0, 0, 0, 0}).total() == 0);
    // Four nines and four tens still add up to every way of dealing six from eight.
    CHECK(count_ways({4, 0, 0, 0, 0, 0, 0, 0, 0, 4}).total() == 8 * 7 * 6 * 5 * 4 * 3);
}

static void hands_follow_the_rules() {
    const auto play = [](std::vector<int> cards) {
        std::size_t at = 0;
        const Hand hand = deal([&] { return cards.at(at++); });
        CHECK(at == cards.size());  // no card left over
        return hand;
    };
    // Cards go player, banker, player, banker.
    CHECK(play({9, 1, 0, 2}).winner() == 0);        // a natural 9 ends it
    CHECK(play({3, 0, 3, 6}).winner() == 2);        // 6 against 6, both stand
    CHECK(play({3, 0, 3, 5, 4}).banker == 9);       // player stands, banker draws on 5
    CHECK(play({0, 0, 0, 3, 8}).winner() == 0);     // banker stands on 3 against an 8
    CHECK(play({0, 0, 0, 6, 6, 1}).banker == 7);    // banker draws on 6 against a 6
}

static void payouts() {
    CHECK(payout(1, 1) == 95);
    CHECK(payout(0, 0) == 100);
    CHECK(payout(0, 1) == -100);
    CHECK(payout(1, 2) == 0);
    CHECK(payout(2, 2) == 800);
}

static void threads_do_not_change_anything() {
    Plan one, many;
    one.shoes = many.shoes = 40;
    one.counting = many.counting = true;
    one.threads = 1;
    many.threads = 7;
    const Results a = simulate(one), b = simulate(many);
    CHECK(a.hands == b.hands);
    CHECK(a.wins[1] == b.wins[1]);
    CHECK(a.runs == b.runs);
    CHECK(a.counter.promised == b.counter.promised);
}

int main() {
    counts_match_the_published_ones();
    tiny_shoes();
    hands_follow_the_rules();
    payouts();
    threads_do_not_change_anything();
    std::printf(failures ? "engine: %d checks failed\n" : "engine: all checks passed\n", failures);
    return failures != 0;
}
