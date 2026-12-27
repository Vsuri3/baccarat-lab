// Deals whole shoes and tries betting systems on them. Threads take shoes from a shared
// counter, and every shoe has its own generator, so the results never depend on the threads.
#pragma once

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <thread>
#include <vector>

#include "exact.hpp"
#include "rng.hpp"

namespace baccarat {

enum System { banker_always, player_always, tie_always, follow_streak, bet_against, systems };

struct Tally {
    std::uint64_t bets = 0;
    std::int64_t cents = 0;           // profit on $1 bets, in cents so that 95c is exact
    std::uint64_t squares = 0;
    void add(int won) { ++bets; cents += won; squares += static_cast<std::uint64_t>(won) * won; }
    void add(const Tally& other) {
        bets += other.bets;
        cents += other.cents;
        squares += other.squares;
    }
};

struct Counter {                       // somebody who works out the exact odds before every hand
    std::uint64_t hands = 0, chances = 0;
    double promised = 0;               // sum of the positive edges they found
    std::int64_t cents = 0;            // what those bets really paid
    double best = -1;
    std::vector<double> sum_by_depth = std::vector<double>(17), top_by_depth = std::vector<double>(17, -1);
    std::vector<std::uint64_t> hands_by_depth = std::vector<std::uint64_t>(17);
};

struct Results {
    std::uint64_t shoes = 0, hands = 0, wins[3] = {};
    Tally tallies[systems];
    std::vector<std::uint64_t> runs = std::vector<std::uint64_t>(41);  // streaks by length
    Counter counter;
};

inline int payout(int bet, int winner) {  // in cents, for a $1 bet
    if (bet == 2) return winner == 2 ? 800 : -100;
    if (winner == 2) return 0;
    return bet != winner ? -100 : bet == 1 ? 95 : 100;
}

struct Plan {
    int decks = 8, cut = 14;
    std::uint64_t shoes = 100'000, seed = 2026;
    unsigned threads = 0;
    bool counting = false;
};

inline void play_shoe(const Plan& plan, std::uint64_t number, Results& out) {
    Xoshiro256 rng(plan.seed, number);
    std::vector<std::uint8_t> cards;
    Counts left = full_shoe(plan.decks);
    for (int value = 0; value < 10; ++value) cards.insert(cards.end(), left[value], value);
    const std::uint32_t size = static_cast<std::uint32_t>(cards.size());
    std::uint32_t at = 0;
    auto next = [&] {  // shuffles one card at a time, just before it is needed
        std::swap(cards[at], cards[at + below(rng, size - at)]);
        const int value = cards[at++];
        --left[value];
        return value;
    };

    int last = 2, run = 0;
    ++out.shoes;
    while (size - at > static_cast<std::uint32_t>(std::max(plan.cut, 6))) {
        int pick = 2;
        double edge = -1;
        const std::uint32_t depth = 16 * at / size;
        if (plan.counting) {
            const Ways ways = count_ways(left);
            const double edges[] = {ways.player_edge(), ways.banker_edge(), ways.tie_edge()};
            pick = static_cast<int>(std::max_element(edges, edges + 3) - edges);
            edge = edges[pick];
        }
        const int winner = deal(next).winner();
        ++out.hands;
        ++out.wins[winner];
        out.tallies[banker_always].add(payout(1, winner));
        out.tallies[player_always].add(payout(0, winner));
        out.tallies[tie_always].add(payout(2, winner));
        if (last != 2) {
            out.tallies[follow_streak].add(payout(last, winner));
            out.tallies[bet_against].add(payout(1 - last, winner));
        }
        if (plan.counting) {
            Counter& c = out.counter;
            ++c.hands;
            c.sum_by_depth[depth] += edge;
            c.top_by_depth[depth] = std::max(c.top_by_depth[depth], edge);
            ++c.hands_by_depth[depth];
            c.best = std::max(c.best, edge);
            if (edge > 0) { ++c.chances; c.promised += edge; c.cents += payout(pick, winner); }
        }
        if (winner == 2) continue;  // ties do not break a streak
        if (winner == last) { ++run; continue; }
        if (run) ++out.runs[std::min(run, 40)];
        last = winner;
        run = 1;
    }
}

inline Results simulate(const Plan& plan) {
    Results total;
    std::vector<Results> parts;
    const std::uint64_t block = plan.counting ? 8 : 256, blocks = (plan.shoes + block - 1) / block;
    parts.resize(blocks);
    std::atomic<std::uint64_t> next{0};
    auto work = [&] {
        for (std::uint64_t b; (b = next.fetch_add(1)) < blocks;)
            for (std::uint64_t i = b * block; i < std::min((b + 1) * block, plan.shoes); ++i)
                play_shoe(plan, i, parts[b]);
    };
    const unsigned threads = plan.threads ? plan.threads : std::thread::hardware_concurrency();
    std::vector<std::thread> crew;
    for (unsigned t = 1; t < threads; ++t) crew.emplace_back(work);
    work();
    for (auto& member : crew) member.join();

    // Added up in a fixed order, so even the rounding is the same on any number of threads.
    for (const Results& part : parts) {
        total.shoes += part.shoes;
        total.hands += part.hands;
        for (int i = 0; i < 3; ++i) total.wins[i] += part.wins[i];
        for (int i = 0; i < systems; ++i) total.tallies[i].add(part.tallies[i]);
        for (std::size_t i = 0; i < total.runs.size(); ++i) total.runs[i] += part.runs[i];
        Counter& c = total.counter;
        c.hands += part.counter.hands;
        c.chances += part.counter.chances;
        c.promised += part.counter.promised;
        c.cents += part.counter.cents;
        c.best = std::max(c.best, part.counter.best);
        for (std::size_t i = 0; i < c.sum_by_depth.size(); ++i) {
            c.sum_by_depth[i] += part.counter.sum_by_depth[i];
            c.hands_by_depth[i] += part.counter.hands_by_depth[i];
            c.top_by_depth[i] = std::max(c.top_by_depth[i], part.counter.top_by_depth[i]);
        }
    }
    return total;
}

}  // namespace baccarat
