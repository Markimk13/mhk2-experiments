"""More karts in a race (issue #16, the row "Karts" of "Gegner"): the slot each kart number drives
as, the result pages, the points, the row."""
import unittest

import helpers  # noqa: F401  (puts tools/ on the path)
import patch_200cc as p
from mhk2patch import model
from mhk2patch.consts import (CHAMP_POINTS_TABLES, FACTOR_200, FACTOR_250, KART_SECTION, KARTS_MAX, KARTS_STOCK,
                              OPP_ITEM_ROWS, PULL_200, PULL_250, SUB_PAGES, PAGE_OPP)
from mhk2patch.pe import PE

EXE = helpers.original_exe()


class KartSlot(unittest.TestCase):
    def test_game_slots_stay(self):
        for humans in (1, 2):
            for kart in range(7):
                self.assertEqual(model.kart_slot(kart, humans), kart)

    def test_copies_repeat_the_computer_karts(self):
        self.assertEqual([model.kart_slot(k, 1) for k in range(7, 19)], list(range(1, 7)) * 2)
        self.assertEqual([model.kart_slot(k, 2) for k in range(7, 17)], list(range(2, 7)) * 2)

    def test_every_copy_is_a_computer_kart(self):
        for humans in (1, 2):
            for kart in range(7, KARTS_MAX):
                self.assertTrue(humans <= model.kart_slot(kart, humans) < 7)


class KartsRow(unittest.TestCase):
    def test_row_on_the_page_gegner(self):
        # the page's items show rows 9..13 and the resets
        first, end = next((f, e) for page, f, e in SUB_PAGES if page == PAGE_OPP)
        self.assertEqual((first, end), (p.ROW_OPPX0, p.ROW_OPPX0 + len(OPP_ITEM_ROWS)))
        # #41: "Karts", "Startplatz", a gap, "Pro Figur", "Tempo", "Verbesserte Gegner"
        self.assertEqual(OPP_ITEM_ROWS, (11, 12, 13, 9, 10) + p.RESET_ROWS)
        self.assertEqual((p.OPP_ITEM_PERCHAR, p.OPP_ITEM_GAPS, p.OPP_HIDDEN_ROWS), (2, (2, 5), (9, 10)))
        # the page's items: the rows, "Figuren", "Zurück", the "Am Limit" label, the explanation
        self.assertEqual(p.TUNE_LIMIT_ITEM["opp"], len(OPP_ITEM_ROWS) + 2)
        last_y = p.OPP_Y0 + p.OPP_Y_STEP * 4 + p.OPP_Y_GAP      # "Verbesserte Gegner", above the explanation
        self.assertGreaterEqual(p.TUNE_Y_INFO["opp"], last_y + 25)

    def test_row_values(self):
        self.assertEqual(p.KARTS_ROW, (p.KARTS_RANDOM, KARTS_MAX, 1, KARTS_STOCK))   # 1 = "Zufall" (1.14-pre18)
        self.assertEqual((p.KARTS_MIN, p.KARTS_MIN_2P), (2, 3))   # one computer kart (1.14-pre16)
        self.assertEqual(p.KARTS_VALUE, p.TUNE_VALUES + 4 * (p.ROW_KARTS - 1))
        self.assertEqual(p.STARTPOS_ROW, (0, 1, 1, 0))      # off by default
        self.assertEqual(p.STARTPOS_VALUE, p.KARTS_VALUE + 4)
        self.assertEqual(p.STARTPOS_MARK, p.KARTS_MARK + 4)


class ChampGrid(unittest.TestCase):
    def test_by_standings(self):
        self.assertEqual(model.champ_grid([3, 0, 2, 1], 1, False), [3, 0, 2, 1])

    def test_at_the_back(self):
        # race 1 (the reverse of the kart numbers): the players are at the back anyway
        self.assertEqual(model.champ_grid([4, 3, 2, 1, 0], 1, True), [4, 3, 2, 1, 0])
        self.assertEqual(model.champ_grid([4, 3, 2, 1, 0], 2, True), [4, 3, 2, 1, 0])
        # player 1 leads the standings: last on the grid, the others move up
        self.assertEqual(model.champ_grid([0, 5, 2, 1], 1, True), [5, 2, 1, 0])
        # two players keep their order of the standings
        self.assertEqual(model.champ_grid([1, 4, 0, 3, 2], 2, True), [4, 3, 2, 1, 0])
        self.assertEqual(model.champ_grid([0, 4, 1, 3, 2], 2, True), [4, 3, 2, 0, 1])

class ResultPages(unittest.TestCase):
    def test_pages(self):
        self.assertEqual(model.result_pages(13, 1), 2)
        self.assertEqual(model.result_pages(8, 1), 2)
        self.assertEqual(model.result_pages(25, 2), 5)
        self.assertEqual(model.result_pages(7, 1), 1)

    def test_rows_hold_every_kart_once(self):
        for karts in (8, 13, 25, KARTS_MAX):
            for humans in (1, 2):
                order = list(range(karts))[::-1]
                shown = [r for p in range(model.result_pages(karts, humans))
                         for r in model.result_rows(order, humans, p)]
                computers = [r for r in shown if r[1] >= humans]
                self.assertEqual(sorted(computers), sorted((p, k) for p, k in enumerate(order) if k >= humans))
                for p in range(model.result_pages(karts, humans)):
                    rows = model.result_rows(order, humans, p)
                    self.assertLessEqual(len(rows), 7)
                    self.assertEqual([k for _, k in rows if k < humans], [k for k in order if k < humans])
                    self.assertEqual(rows, sorted(rows))

    def test_rows_example(self):
        # player 1 second and player 2 25th: page 2 shows places 2, 7-11 and 25
        order = [2, 0] + list(range(3, 25)) + [1]               # 25 karts
        rows = model.result_rows(order, 2, 1)
        self.assertEqual([p + 1 for p, _ in rows], [2, 7, 8, 9, 10, 11, 25])

    def test_copy_names(self):
        self.assertEqual([model.kart_group(k, 1) for k in (0, 6, 7, 12, 13, 18, 19)], [1, 1, 2, 2, 3, 3, 4])
        self.assertEqual([model.kart_group(k, 2) for k in (7, 11, 12, 16, 17)], [2, 2, 3, 3, 4])

    def test_texts(self):
        from mhk2patch.texts import text_overrides
        from mhk2patch.consts import TXT_FINISH_PLACE, TXT_KART_PLACE, TXT_KARTS_ROW, TXT_OPP_VALUES, TXT_RES_PAGE
        for lang in ("de", "en"):
            lines = dict(text_overrides(lang, lines_only=True))
            self.assertIn(TXT_RES_PAGE, lines)
            self.assertIn("%d", lines[TXT_KART_PLACE])
            self.assertIn(": 13", lines[TXT_KARTS_ROW] % (lines[p.TXT_KARTS_NUM] % 13))   # kart_text (1.14-pre18)
            self.assertEqual(lines[p.TXT_KARTS_RANDOM], {"de": "Zufall", "en": "Random"}[lang])
            self.assertEqual((lines[TXT_OPP_VALUES].count("%d"), lines[TXT_OPP_VALUES].count("%s")), (2, 1))
            # the finish message of places 8..50 (the game has 140..146 for places 1..7)
            self.assertIn("8", lines[TXT_FINISH_PLACE])
            self.assertIn("%d" % KARTS_MAX, lines[TXT_FINISH_PLACE + KARTS_MAX - 8])
            self.assertEqual(lines[TXT_FINISH_PLACE + KARTS_MAX - 7].count(":"), 1)   # then "Startplatz"

    def test_item_place(self):
        self.assertEqual([model.item_place(p) for p in range(7)], list(range(7)))
        self.assertEqual(model.item_place(0, KARTS_MAX), 0)
        self.assertEqual(model.item_place(KARTS_MAX - 1, KARTS_MAX), 6)
        self.assertEqual(model.item_place(12, 13), 6)
        self.assertEqual(model.item_place(6, 13), 3)
        self.assertEqual([model.item_place(p, 3) for p in range(3)], [0, 3, 6])   # fewer karts (1.14-pre16)
        self.assertEqual([model.item_place(p, 2) for p in range(2)], [0, 6])
        for karts in range(8, KARTS_MAX + 1):           # the chance of the first set stays within 29..71 %
            self.assertTrue(all(0 <= model.item_place(p, karts) <= 6 for p in range(karts)))

    def test_points_and_order(self):
        self.assertEqual([model.champ_points(p) for p in range(9)], [10, 8, 6, 4, 2, 1, 0, 0, 0])
        self.assertEqual([model.champ_points(p, 11) for p in range(11)], [10, 8, 6, 4, 2, 1] + [0] * 5)
        for karts in (12, 23):                          # 12 karts: only the last place has none
            self.assertEqual([model.champ_points(p, karts) for p in range(karts)],
                             [15, 12, 10, 8, 7, 6, 5, 4, 3, 2, 1] + [0] * (karts - 11))
        for karts in (24, 49):
            self.assertEqual([model.champ_points(p, karts) for p in range(karts)],
                             [20, 17, 15, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1] + [0] * (karts - 16))
        self.assertEqual(KARTS_MAX, 50)                 # 25 points only against 49 computer karts
        self.assertEqual([model.champ_points(p, 50) for p in range(50)],
                         [25, 22, 20, 18, 17, 16, 15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1] + [0] * 29)
        self.assertEqual(sum(1 for _, p in CHAMP_POINTS_TABLES for x in p if x), 6 + 11 + 16 + 21)
        self.assertEqual(model.champ_order([4, 10, 4, 0], [9.0, 5.0, 8.0, 1.0]), [1, 2, 0, 3])
        self.assertEqual(model.champ_order([0, 0], [1.0, 1.0]), [0, 1])


@unittest.skipUnless(EXE, "no original exe on this PC (.claude/sandbox/local.json)")
class KartsBuild(unittest.TestCase):
    def build(self):
        return p.patch_exe(EXE, (FACTOR_200, FACTOR_250), (PULL_200, PULL_250), version="1.13")

    def test_karts_section(self):
        names = [s[0] for s in PE(self.build()[0]).sections()]
        self.assertEqual(names[-1], KART_SECTION)

    def test_karts_build(self):
        data, listing, patches = self.build()
        self.assertIn(0x00409443, [va for va, _, _, _ in patches])
        spans = sorted((va, va + len(orig)) for va, orig, _, _ in patches)
        for (a0, a1), (b0, b1) in zip(spans, spans[1:]):
            self.assertLessEqual(a1, b0, "patches at %08X and %08X overlap" % (a0, b0))


if __name__ == "__main__":
    unittest.main()
