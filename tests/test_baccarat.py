import unittest
from xml.etree import ElementTree

from baccarat.charts import bets_chart, counting_chart, rule_chart, streaks_chart
from baccarat.engine import run
from baccarat.exact import (DEALS_IN_8_DECKS, banker_choices, banker_draws, endings, full_shoe,
                            house_edges, odds)
from baccarat.stats import z_score
from baccarat.study import count_cards, edges_for, play_systems, removal_effects


class Exact(unittest.TestCase):
    def test_python_and_cpp_count_the_same_hands(self):
        for decks in (1, 6, 8):
            with self.subTest(decks=decks):
                ways, counts = run("exact", "--decks", decks), endings(decks)
                self.assertEqual(ways["player"], sum(n for e, n in counts.items() if e.player > e.banker))
                self.assertEqual(ways["banker"], sum(n for e, n in counts.items() if e.player < e.banker))
                self.assertEqual(ways["tie"], sum(n for e, n in counts.items() if e.player == e.banker))
                self.assertEqual(ways["banker_six"], sum(n for e, n in counts.items() if e.banker == 6 > e.player))

    def test_every_deal_is_counted_once(self):
        self.assertEqual(sum(endings(8).values()), DEALS_IN_8_DECKS)
        self.assertEqual(sum(odds()), 1)

    def test_published_house_edges(self):
        edges = {name: round(100 * float(edge), 2) for name, (edge, _) in house_edges().items()}
        self.assertEqual(edges["Banker"], 1.06)
        self.assertEqual(edges["Player"], 1.24)
        self.assertEqual(edges["Tie at 8 to 1"], 14.36)
        self.assertEqual(edges["Dragon 7"], 7.61)
        self.assertEqual(edges["Banker, no commission"], 1.46)

    def test_where_the_banker_rule_is_wrong(self):
        gains = banker_choices()
        wrong = {spot for spot, gain in gains.items() if (gain > 0) != banker_draws(*spot)}
        self.assertEqual(len(gains), 88)
        self.assertEqual(wrong, {(4, 1), (6, None)})

    def test_removing_cards(self):
        effects = removal_effects()
        # Taking out a 4 is good for the banker bet, and taking out a 6 is bad for it.
        self.assertLess(effects[4]["banker"], 0)
        self.assertGreater(effects[6]["banker"], 0)
        shoe = full_shoe()
        self.assertAlmostEqual(edges_for(shoe)["banker"], float(house_edges()["Banker"][0]), places=12)


class Simulation(unittest.TestCase):
    def test_simulation_agrees_with_theory(self):
        """Within 4 standard errors. The seed is fixed, so it is never flaky."""
        records, raw = play_systems(100_000)
        for name, exact in zip(("player", "banker", "tie"), odds()):
            self.assertLess(abs(z_score(raw[name], raw["hands"], float(exact))), 4)
        edges = {name: float(edge) for name, (edge, _) in house_edges().items()}
        for record, edge in ((records[0], edges["Banker"]), (records[1], edges["Player"])):
            self.assertLess(abs(record.edge - edge) / record.error, 4)

    def test_systems_land_between_banker_and_player(self):
        edges = {name: float(edge) for name, (edge, _) in house_edges().items()}
        for record in play_systems(100_000)[0][2:4]:
            self.assertGreater(record.edge, edges["Banker"] - 4 * record.error)
            self.assertLess(record.edge, edges["Player"] + 4 * record.error)

    def test_counting_is_rarely_worth_it(self):
        counter = count_cards(200)["counter"]
        self.assertLess(counter["chances"] / counter["hands"], 0.02)

    def test_same_seed_same_shoes(self):
        def dealt(**options):
            return play_systems(300, **options)[1]["systems"]
        self.assertEqual(dealt(threads=1), dealt(threads=5))
        self.assertNotEqual(dealt(seed=1), dealt(seed=2))

    def test_engine_rejects_bad_input(self):
        for words in (("exact", "--decks", 0), ("exact", "--shoe", "1,2,3"), ("deal",), ("simulate", "--shoes", "x")):
            with self.subTest(words=words), self.assertRaises(ValueError):
                run(*words)

    def test_charts_are_valid_svg(self):
        for svg in (bets_chart(), rule_chart(), streaks_chart(500), counting_chart(30)):
            ElementTree.fromstring(svg)


if __name__ == "__main__":
    unittest.main()
