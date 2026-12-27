// Counts every possible hand from any shoe. No random numbers and no rounding: the answers
// are whole numbers of ways to deal six cards.
#pragma once

#include <cstdint>

#include "rules.hpp"

namespace baccarat {

struct Ways {
    std::uint64_t player = 0, banker = 0, tie = 0;
    std::uint64_t banker_six = 0;     // banker wins with a total of 6
    std::uint64_t dragon_seven = 0;   // banker wins with a three-card 7
    std::uint64_t panda_eight = 0;    // player wins with a three-card 8
    std::uint64_t total() const { return player + banker + tie; }

    // Average profit per dollar, after the casino's 5% commission on banker wins.
    double banker_edge() const { return (0.95 * banker - player) / total(); }
    double player_edge() const { return (1.0 * player - banker) / total(); }
    double tie_edge() const { return (8.0 * tie - player - banker) / total(); }
};

inline Ways count_ways(Counts shoe) {
    Ways ways;
    std::uint64_t left = 0;
    for (int n : shoe) left += n;
    if (left < 6) return ways;
    const std::uint64_t spare_two = (left - 4) * (left - 5), spare_one = left - 5;

    // Takes a card out for the rest of the block it is called in.
    auto with = [&shoe](int value, auto&& body) {
        const int n = shoe[value];
        if (n <= 0) return;
        --shoe[value];
        body(static_cast<std::uint64_t>(n));
        ++shoe[value];
    };
    auto finish = [&ways](int p, int b, bool p3, bool b3, std::uint64_t n) {
        if (p > b) {
            ways.player += n;
            if (p == 8 && p3) ways.panda_eight += n;
        } else if (b > p) {
            ways.banker += n;
            if (b == 6) ways.banker_six += n;
            if (b == 7 && b3) ways.dragon_seven += n;
        } else {
            ways.tie += n;
        }
    };

    // The order of a pair of cards does not matter, so each unequal pair counts twice.
    for (int p1 = 0; p1 < 10; ++p1) with(p1, [&](std::uint64_t n1) {
        for (int p2 = p1; p2 < 10; ++p2) with(p2, [&](std::uint64_t n2) {
            const int p = (p1 + p2) % 10;
            const std::uint64_t np = n1 * n2 * (p1 == p2 ? 1 : 2);
            for (int b1 = 0; b1 < 10; ++b1) with(b1, [&](std::uint64_t n3) {
                for (int b2 = b1; b2 < 10; ++b2) with(b2, [&](std::uint64_t n4) {
                    const int b = (b1 + b2) % 10;
                    const std::uint64_t n = np * n3 * n4 * (b1 == b2 ? 1 : 2);
                    if (natural(p, b)) return finish(p, b, false, false, n * spare_two);
                    if (!player_draws(p)) {
                        if (!banker_draws(b, none)) return finish(p, b, false, false, n * spare_two);
                        for (int c = 0; c < 10; ++c)
                            finish(p, (b + c) % 10, false, true, n * shoe[c] * spare_one);
                        return;
                    }
                    for (int third = 0; third < 10; ++third) with(third, [&](std::uint64_t n5) {
                        const int now = (p + third) % 10;
                        if (!banker_draws(b, third))
                            return finish(now, b, true, false, n * n5 * spare_one);
                        for (int c = 0; c < 10; ++c)
                            finish(now, (b + c) % 10, true, true, n * n5 * shoe[c]);
                    });
                });
            });
        });
    });
    return ways;
}

}  // namespace baccarat
