"""python -m unittest discover app"""

import unittest

from game import Game
from vision import camera_hues, hue_type


def card(kind, x, y=0.5):
    return {"type": kind, "x": x, "y": y, "quad": [], "hue": 100.0}


class GameTest(unittest.TestCase):
    def setUp(self):
        self.g, self.t = Game(goal=2), 0.0

    def run_for(self, cards, seconds, busy=False):
        for _ in range(int(seconds * 2)):
            self.t += 0.5
            self.g.update(cards, self.t, busy)

    def texts(self):
        return [e["text"] for e in self.g.events]

    def test_counts_and_winner(self):
        self.run_for([card("Unicornio bebé", 0.1), card("Mejora", 0.1, 0.9)], 3)
        self.assertEqual(self.g.counts()["Jugador A"]["unicorns"], 1)
        self.assertIsNone(self.g.winner)
        self.run_for([card("Unicornio bebé", 0.1), card("Unicornio básico", 0.3)], 3)
        self.assertEqual(self.g.winner, "Jugador A")

    def test_flicker_is_ignored(self):
        self.run_for([card("Magia", 0.5)], 0.5)
        self.run_for([], 5)
        self.assertEqual(self.texts(), [])

    def test_hand_does_not_remove_cards(self):
        self.run_for([card("Magia", 0.5)], 3)
        self.run_for([], 20, busy=True)
        self.assertEqual(len(self.g.state()["cards"]), 1)
        self.run_for([], 5)
        self.assertEqual(self.texts()[-1], "Descarte: se retiró Magia")

    def test_move_between_zones_keeps_id(self):
        self.run_for([card("Unicornio mágico", 0.1)], 3)
        self.run_for([card("Unicornio mágico", 0.9)], 2.5)
        cards = self.g.state()["cards"]
        self.assertEqual([(c["id"], c["zone"]) for c in cards], [(1, "Jugador B")])
        self.assertEqual(self.texts()[-1], "Unicornio mágico: Jugador A → Jugador B")

    def test_camera_calibration_shifts_neighbours(self):
        hues = camera_hues({"Mejora": 35.0})
        self.assertEqual(hue_type(35, hues), "Mejora")
        self.assertEqual(hue_type(69, hues), "Desventaja")
        self.assertEqual(hue_type(8, hues), "Instantáneo")
        self.assertEqual(hues["Unicornio mágico"], 258)

    def test_rows(self):
        a = [card("Unicornio mágico", 0.09, y) for y in (0.1, 0.35, 0.55)]
        self.run_for(a + [card("Unicornio básico", 0.1, 0.8), card("Mejora", 0.27)], 3)
        self.assertEqual(self.g.counts()["Jugador A"]["rows"], [4, 1])
        self.assertEqual([self.g.row_of(x) for x in (0.7, 0.5, 0.9)], [2, None, 1])

    def test_discard_on_top_of_pile(self):
        pile, mine = card("Magia", 0.5, 0.86), card("Mejora", 0.27)
        self.run_for([pile, mine], 5)
        self.run_for([card("Mejora", 0.5, 0.86)], 3.5)
        cards = self.g.state()["cards"]
        self.assertEqual([(c["type"], c["zone"]) for c in cards], [("Mejora", "Descarte")])
        self.assertEqual(self.texts()[-1], "Mejora: Jugador A → Descarte")

    def test_single_misread_does_not_change_type(self):
        self.run_for([card("Mejora", 0.1)], 3)
        self.run_for([card("Instantáneo", 0.1)], 0.5)
        self.assertEqual(self.g.state()["cards"][0]["type"], "Mejora")


if __name__ == "__main__":
    unittest.main()
