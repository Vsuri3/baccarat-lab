// Command line front end. Prints JSON for Python to read.
#include <chrono>
#include <cstdio>
#include <exception>
#include <functional>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>

#include "simulate.hpp"

using namespace baccarat;

namespace {

const char* const usage =
    "usage: baccarat exact [--decks N] [--shoe n0,n1,...,n9]\n"
    "       baccarat simulate [--shoes N] [--decks N] [--cut N] [--seed N] [--threads N] [--count]\n\n"
    "A shoe is listed by card value: tens and pictures first, then aces, 2s, up to 9s.\n";

using Big = unsigned long long;

template <class T>
T whole(const std::string& text) {
    std::size_t used = 0;
    const long long value = std::stoll(text, &used);
    if (used != text.size() || value < 0) throw std::invalid_argument(text);
    return static_cast<T>(value);
}

Counts parse_shoe(const std::string& text) {
    Counts counts{};
    std::stringstream stream(text);
    std::string part;
    std::size_t i = 0;
    while (std::getline(stream, part, ',')) {
        if (i == counts.size()) throw std::invalid_argument(text);
        counts[i++] = whole<int>(part);
    }
    if (i != counts.size()) throw std::invalid_argument(text);
    return counts;
}

template <class Values>
void print_list(const char* key, const Values& values, const char* format) {
    std::printf("\"%s\":[", key);
    const char* comma = "";
    for (const auto& value : values) {
        std::printf("%s", comma);
        std::printf(format, value);
        comma = ",";
    }
    std::printf("]");
}

void print_exact(const Ways& w) {
    std::printf("{\"player\":%llu,\"banker\":%llu,\"tie\":%llu,\"banker_six\":%llu,"
                "\"dragon_seven\":%llu,\"panda_eight\":%llu}\n",
                Big(w.player), Big(w.banker), Big(w.tie), Big(w.banker_six), Big(w.dragon_seven),
                Big(w.panda_eight));
}

void print_results(const Results& r, double seconds) {
    static const char* const names[] = {"banker", "player", "tie", "streak", "against"};
    std::printf("{\"shoes\":%llu,\"hands\":%llu,\"player\":%llu,\"banker\":%llu,\"tie\":%llu,\"systems\":{",
                Big(r.shoes), Big(r.hands), Big(r.wins[0]), Big(r.wins[1]), Big(r.wins[2]));
    for (int i = 0; i < systems; ++i)
        std::printf("%s\"%s\":{\"bets\":%llu,\"cents\":%lld,\"squares\":%llu}", i ? "," : "", names[i],
                    Big(r.tallies[i].bets), static_cast<long long>(r.tallies[i].cents),
                    Big(r.tallies[i].squares));
    std::printf("},");
    print_list("runs", r.runs, "%llu");
    const Counter& c = r.counter;
    std::printf(",\"counter\":{\"hands\":%llu,\"chances\":%llu,\"promised\":%.9f,\"cents\":%lld,\"best\":%.9f,",
                Big(c.hands), Big(c.chances), c.promised, static_cast<long long>(c.cents), c.best);
    print_list("sum_by_depth", c.sum_by_depth, "%.9f");
    std::printf(",");
    print_list("top_by_depth", c.top_by_depth, "%.9f");
    std::printf(",");
    print_list("hands_by_depth", c.hands_by_depth, "%llu");
    std::printf("},\"seconds\":%.6f}\n", seconds);
}

}  // namespace

int main(int argc, char** argv) try {
    Plan plan;
    Counts shoe{};
    bool custom = false;
    const std::string command = argc > 1 ? argv[1] : "--help";
    if (command == "--help" || command == "-h") { std::cout << usage; return 0; }
    const std::map<std::string, std::function<void(const std::string&)>> options = {
        {"--decks", [&](const std::string& v) { plan.decks = whole<int>(v); }},
        {"--shoe", [&](const std::string& v) { shoe = parse_shoe(v); custom = true; }},
        {"--shoes", [&](const std::string& v) { plan.shoes = whole<std::uint64_t>(v); }},
        {"--cut", [&](const std::string& v) { plan.cut = whole<int>(v); }},
        {"--seed", [&](const std::string& v) { plan.seed = whole<std::uint64_t>(v); }},
        {"--threads", [&](const std::string& v) { plan.threads = whole<unsigned>(v); }},
    };
    for (int i = 2; i < argc; ++i) {
        const std::string word = argv[i];
        if (word == "--count") { plan.counting = true; continue; }
        const auto option = options.find(word);
        if (option == options.end()) throw std::invalid_argument("unknown option " + word);
        if (++i == argc) throw std::invalid_argument(word + " needs a value");
        try {
            option->second(argv[i]);
        } catch (const std::exception&) {
            throw std::invalid_argument(word + " cannot be '" + argv[i] + "'");
        }
    }
    if (plan.decks < 1 || plan.decks > 8) throw std::invalid_argument("--decks must be 1 to 8");
    if (plan.shoes < 1) throw std::invalid_argument("--shoes must be at least 1");
    if (command == "exact") {
        const Counts counts = custom ? shoe : full_shoe(plan.decks);
        int cards = 0;
        for (int n : counts) {
            if (n > 1000) throw std::invalid_argument("that shoe is too big");
            cards += n;
        }
        if (cards < 6 || cards > 1000) throw std::invalid_argument("a shoe needs 6 to 1000 cards");
        print_exact(count_ways(counts));
        return 0;
    }
    if (command != "simulate") throw std::invalid_argument("unknown command " + command);
    const auto began = std::chrono::steady_clock::now();
    const Results results = simulate(plan);
    print_results(results, std::chrono::duration<double>(std::chrono::steady_clock::now() - began).count());
    return 0;
} catch (const std::exception& error) {
    std::cerr << "baccarat: " << error.what() << "\n";
    return 2;
}
