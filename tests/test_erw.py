"""The page "Erweitert": its layout, its texts, what stands for a whole page in its line (model.erw_parts,
erw_line)."""
import random
import re
import unittest

import helpers  # noqa: F401 - puts tools on sys.path
import mhk2patch.consts as K
from mhk2patch.model import (changes_chars, changes_items, changes_tune, erw_line, erw_parts, erw_row, erw_wide, erw_width,
                             erw_wrap, preset_steps, var_save)
from mhk2patch.texts import text_overrides


class Erw(unittest.TestCase):
    def test_page_number_is_free(self):
        pages = {n: v for n, v in vars(K).items() if n.startswith("PAGE_") and isinstance(v, int) and v < 0x100}
        self.assertEqual([n for n, v in pages.items() if v == K.PAGE_ERW], ["PAGE_ERW"])

    def test_layout(self):
        # a button's letters begin 8 units below its y and end at 35, a small line's at 5 and 21, with 23 per line; the
        # tab row, the rows, the text of up to five lines right below them, "Zufall", "Zurück"
        self.assertGreaterEqual(K.TUNE_Y0 + 8 - (K.TAB_Y + 35), 12)
        # ("Gegner" with "Pro Fahrer" off: seven rows, and only their explanations of three lines, a little closer)
        self.assertEqual(K.TUNE_Y_INFO["opp"] + 5 - (K.TUNE_Y0 + 6 * K.TUNE_Y_STEP + K.OPP_Y_GAP + 35), 14)
        self.assertGreaterEqual(K.TAB_Y_ALL + 8 - (K.TUNE_Y_INFO["opp"] + 21 + 2 * 23), 13)
        for rows, gap, y, lines in ((2, 0, K.TUNE_Y_INFO["erw"], 5), (3, K.OPP_Y_GAP, K.TUNE_Y_INFO["items"], 5), (5, K.OPP_Y_GAP, K.TUNE_Y_INFO["reset"], 5),
                                    (6, K.OPP_Y_GAP, K.OPP_Y_INFO_TOUR, 3), (6, K.OPP_Y_GAP, K.ITEMS_Y_INFO_ALL, 4), (5, K.OPP_Y_GAP, K.OPP_Y_INFO_ON, 5)):
            self.assertEqual(y + 5 - (K.TUNE_Y0 + (rows - 1) * K.TUNE_Y_STEP + gap + 35), 16)
            self.assertGreaterEqual(K.TAB_Y_ALL + 8 - (y + 21 + (lines - 1) * 23), 16)
        self.assertGreaterEqual(K.TUNE_Y_BACK - K.TAB_Y_ALL, 40)
        # the championship page: the picture, the button with up to four lines of 28 units (four: the picture smaller), the walkthrough's
        # goal, the game's line at 505
        for n in range(K.CHAMP_LINES + 1):
            picture = K.CHAMP_PICTURE_SMALL if n == K.CHAMP_LINES else K.CHAMP_PICTURE
            bottom = picture[1] + picture[3]
            self.assertEqual(picture[0] + picture[2] / 2, K.CHAMP_PICTURE[0] + K.CHAMP_PICTURE[2] / 2)
            up = K.CHAMP_Y_ERW_UP[n]
            self.assertGreaterEqual(K.CHAMP_Y_ERW - up + 8 - bottom, 16)
            self.assertGreaterEqual(K.CHAMP_Y_GOAL + 5 - (K.CHAMP_Y_ERW_LINE - up + 28 * (max(n, 1) - 1) + 21), 14)
        self.assertGreaterEqual(505 - (K.CHAMP_Y_GOAL + 21), 20)
        self.assertGreaterEqual(K.CHAMP_PICTURE[1] - (K.CHAMP_Y_CHAMP + 35), 8)

    def test_question_kinds(self):
        self.assertEqual(K.CONF_ERW_STD - K.CONF_ERW_RANDOM, K.TAB_STD - K.TAB_RANDOM)
        self.assertGreater(K.CONF_ERW_RANDOM, K.CONF_ACH_RESET)       # the question page compares with "jae"

    def test_parts(self):
        rows, more = ["Tempo 120 %", None], ["Karts 20", None]
        self.assertEqual(erw_parts(False, 0, 10, [None] * 2, [None] * 2), [])  # off: the chosen entry does not count
        self.assertEqual(erw_parts(False, 0, 10, rows, more), ["Tempo 120 %", "Karts 20"])     # ... the values do
        self.assertEqual(erw_parts(True, 5, 10, rows, [None] * 2), [5])        # on: its name, the hidden rows do not count
        self.assertEqual(erw_parts(True, 5, 10, rows, more), ["Karts 20", 5])  # ... behind the other settings
        self.assertEqual(erw_parts(True, 10, 10, rows, [None] * 2), [])
        self.assertEqual(erw_parts(True, 10, 10, rows, more), ["Karts 20"])    # "Standard", but 19 computer karts
        self.assertEqual(erw_parts(True, 0, 10, rows, more), ["Karts 20", 0])        # "Geändert": own values of "Fahrer"

    def test_line(self):
        t = dict(text_overrides("de"))
        plain = lambda *args, **kw: re.sub("</?color[^>]*>", "", erw_line(t, *args, **kw))
        many = ["Tempo 120 %", "verbessert 3", "Karts 49", "ganz hinten"]
        self.assertEqual(erw_line(t, ["Karts 9"], ["Spezial 50 %"]),
                         "%s Karts 9<br>%s Spezial 50 %%" % (K.TXT_GROUP % "Gegner:", K.TXT_GROUP % "Items:"))
        self.assertEqual(erw_line(t), "")                       # nothing changed: only the button (user, 2026-12-23)
        self.assertEqual(plain(tune="250 cc"), "Tuning: 250 cc")          # ... the tuning class always has its line
        self.assertEqual(plain(many), "Gegner: " + ", ".join(many))
        self.assertEqual(plain(many, ["Spezial 50 %"], "300 cc"),
                         "Tuning: 300 cc<br>Gegner: %s<br>Items: Spezial 50 %%" % ", ".join(many))
        self.assertEqual(plain(["Karts 49", K.CHARS_STD - 4]), "Gegner: Karts 49, Zwerge")
        self.assertEqual(plain((), ["Spezial 50 %"], resets=["Wasser 2 s", "Rand 1 s"]),      # a line of its own (user, 2026-12-22)
                         "Items: Spezial 50 %<br>Strecke: Wasser 2 s, Rand 1 s")
        self.assertEqual(plain(resets=["Rand 1 s"]), "Strecke: Rand 1 s")

    def test_last_line(self):
        """The championship page always has a text under the button (user, 2026-12-23)."""
        for lang, none, no_count in (
                ("de", "Keine eigenen Einstellungen", "Zählt in den Bestenlisten als Standard"),
                ("en", "No custom settings", "Counts as default in the highscore lists")):
            t = dict(text_overrides(lang))
            line = lambda *args, **kw: erw_line(t, *args, **kw).split("<br>")
            none, no_count = (K.DESC_GREY % text for text in (none, no_count))
            self.assertEqual(line(custom=False), [none])
            self.assertEqual(line(tune="250 cc", custom=False)[1:], [none])        # below the line "Tuning"
            self.assertEqual(line(["Karts 9"], custom=True), line(["Karts 9"]))    # counts: no grey line
            self.assertEqual(line(resets=["Rand 1 s"], custom=True), line(resets=["Rand 1 s"]))
            self.assertEqual(line(["ganz hinten"], custom=False)[1:], [no_count])
            self.assertEqual(line(["ganz hinten"], [K.ITEMS_CHANGED], "250 cc", custom=False)[3:], [no_count])
            self.assertLessEqual(len(line(["ganz hinten"], [K.ITEMS_CHANGED], "250 cc", custom=False)), K.CHAMP_LINES)

    def test_pause(self):
        """The same lines on the pause page, below the top speed and in its size."""
        for lang in ("de", "en"):
            t = dict(text_overrides(lang))
            self.assertEqual(t[K.TXT_PAUSE_LINES] % "x", K.PAUSE_GAP + "<scale 0.6><br>x</scale>")
            self.assertEqual(t[K.TXT_PAUSE_LINES_SMALL] % "x", K.PAUSE_GAP + "<scale 0.45><br>x</scale>")
        self.assertFalse(erw_wide("<color 1 2 3 4>ab:</color> cd<br>123456", 6))
        self.assertTrue(erw_wide("ab<br>1234567", 6))
        self.assertEqual(K.PAUSE_LINES, K.CHAMP_LINES - 1)            # (without "Tuning")

    def test_wrap(self):
        self.assertEqual(erw_wrap("x" * 72), "x" * 72)
        self.assertEqual(erw_width("<color 1 2 3 4>WMa</color>"), 5)
        text = erw_wrap("<color 1 2 3 4>" + "ab " * 30 + "</color>")
        self.assertEqual(text.count("<br>"), 1)
        for n in range(80, 320, 7):                                    # lines of about the same width, five at most
            lines = erw_wrap(("abcdefgh ij " * 40)[:n].strip()).split("<br>")
            self.assertLessEqual(max(map(len, lines)), K.ERW_WRAP_LINE + 9)
            self.assertLessEqual(len(lines), 5)
        self.assertEqual(erw_wrap("a" * 40 + " 200 %, " + "b" * 40), "a" * 40 + " 200 %,<br>" + "b" * 40)

    def test_changes(self):
        t = dict(text_overrides("de"))
        moon = dict(K.TUNE_PRESETS)["Mondfahrt"]
        joined = lambda *args, **kw: "".join(changes_tune(t, *args, **kw))
        self.assertEqual(joined(moon), "Übersetzung 1.55, Schwerkraft 25 %, Motorkraft 200 %")      # the strongest first
        self.assertEqual(joined([155, 300] + list(moon[2:]), base=moon), "Motorkraft 300 %")        # "Mondfahrt (geändert)"

    def test_changed_chars(self):
        t = dict(text_overrides("de"))
        row = lambda first, c: first - K.ROW_CHAR_TEMPO + c

        def text(changed=(), entry=K.CHARS_STD, base=None):
            v = list(K.char_preset_values(entry))
            for k, x in dict(changed).items():
                v[k] = x
            return "".join(changes_chars(t, v, base and K.char_preset_values(base)))

        size, on = K.ROW_CHAR_SIZE, K.ROW_CHAR_ON
        self.assertEqual(text(), "")
        self.assertEqual(text({row(size, 3): 200, 3: 150}), "Pumpkin: Größe 200 %, Tempo 150 %")
        self.assertEqual(text({row(size, 3): 200, row(size, 6): 200}), "Pumpkin, Hank: Größe 200 %")
        self.assertEqual(text({row(size, 3): 120, row(size, 6): 50}), "Hank: Größe 50 %; Pumpkin: Größe 120 %")
        self.assertEqual(text({row(on, 6): 0, 4: 200, 28: 50}), "Ohne Hank; Schneemann: Tempo 200 %; Dein Kart: Größe 50 %")
        self.assertEqual(text(entry=4), "Alle: Tempo 150 %, verbessert")
        self.assertEqual(text(entry=8), "Nur Schneemann: verbessert")                        # who is off does not count
        self.assertEqual(text({row(on, k): 0 for k in range(5)}), "Nur Kröt, Hank")
        # "Riesen (geändert)": only what differs from "Riesen"
        self.assertEqual(text({row(size, 3): 200}, 5, 5), "Pumpkin: Größe 200 %")
        self.assertEqual(text({row(on, k): 1 for k in range(7)}, 8, 8), "Alle Fahrer")
        self.assertEqual(text({3: K.OPP_STANDARD, 10: 0}, 4, 4), "Pumpkin: Tempo Standard, nicht verbessert")

    def test_changed_items(self):
        t = dict(text_overrides("de"))
        cell = lambda c, i: K.ITEM_CELLS.index((c, i))

        def text(changed=(), entry=K.ITEMS_STD, base=None, block=bytes(K.VAR_BLOCK)):
            v = list(K.item_preset_values(entry))
            for k, x in dict(changed).items():
                v[k] = x
            return "".join(changes_items(t, v, block, base and K.item_preset_values(base)))

        self.assertEqual(text(), "")
        self.assertEqual(text(entry=5), "Lenkrakete: Tempo 400 %<br>Alle: Größe 400 %, Dauer 400 %, Schub 400 %, Reichweite 400 %, Treffer 200 %")
        self.assertEqual(text(entry=2), "Alle: gleich oft")
        self.assertEqual(text(entry=8), "Nur Fallen: Größe 400 %, gleich oft")
        self.assertEqual(text({cell(K.ITEM_COL_DUR, 2): 450, cell(K.ITEM_COL_LIFE, 4): 10, 15: 30}),
                         "Wurfloch: Liegezeit 10 s<br>Blaulicht: Dauer 4.5 s<br>Turbodose: Spezial 30 %")
        self.assertEqual(text({7: 20}, 2, 2), "Turbodose: Anteil 22 %")
        self.assertEqual(text({k: 0 for k in range(8)}, 2, 2), "Alle: nach Platz")
        # a base with variants: only the changed item, also when it has just the two again
        lucky = [p[0] for p in K.ITEM_PRESETS].index("ip_lucky") + 1
        cells, block = list(K.item_preset_values(lucky)), K.item_preset_block(lucky)
        against = lambda b: "".join(changes_items(t, cells, b, cells, block))
        self.assertEqual(against(block), "")
        self.assertEqual(against(bytes(K.VAR_ITEM) + block[K.VAR_ITEM:]), "Lenkrakete: 2 Varianten")
        self.assertIn("25 %", "".join(changes_items(t, cells, block)))
        # "Anzahl": of "Normal" beside the strengths, of a "Spezial" that comes and of own variants per variant
        named = lambda key: [p[0] for p in K.ITEM_PRESETS].index(key) + 1
        of = lambda k: "".join(changes_items(t, list(K.item_preset_values(k)), K.item_preset_block(k)))
        self.assertEqual(of(named("ip_triple")), "Alle: Anzahl 3")
        self.assertTrue(of(named("ip_chaos")).startswith("Alle: Anzahl 3, "), of(named("ip_chaos")))
        self.assertIn("Anzahl 5", of(named("ip_slime")))
        std = list(K.item_std_values())
        cells, block = var_save(std, bytes(K.VAR_BLOCK), 7, [(70, K.look_num(K.VAR_LOOK_STD, 2), (std[cell(K.ITEM_COL_DUR, 7)], 100)),
                                                              (30, K.look_num(K.VAR_LOOK_SPECIAL, 5), (3 * std[cell(K.ITEM_COL_DUR, 7)], 100))])
        self.assertEqual("".join(changes_items(t, cells, block)), "Turbodose: 30 % Anzahl 5, 70 % Anzahl 2")
        # variants: each with its chance, the most likely and furthest first
        fake = K.ITEM_TRAPS[1]
        values = list(K.item_std_values())
        n = len(K.var_cells(fake))
        v = [(chance, K.VAR_NEW_LOOKS[k], (size,) + tuple(values[c] for c in K.var_cells(fake)[1:]))
             for k, (chance, size) in enumerate(((5, 1000), (70, 50), (25, 200)))]
        self.assertEqual(n, 3)
        cells, block = var_save(values, bytes(K.VAR_BLOCK), fake, v)
        self.assertEqual("".join(changes_items(t, cells, block)),
                         "Fakebox: 70 % Größe 50 %, 5 % Größe 1000 %, 25 % Größe 200 %")
        self.assertEqual(changes_items(t, cells, block, cells, block), [])

    def test_rows_fit(self):
        # up to five lines of at most 82 characters (8.1 pixels each of the 688 at scale 0.55), whole entries
        for lang in ("de", "en"):
            t = dict(text_overrides(lang))
            rows = [erw_row(t, changes=changes_tune(t, values))
                    for n, (_, values) in enumerate(K.TUNE_PRESETS)]
            rows.append(erw_row(t, changes=changes_tune(t, [399] * 8)))
            self.assertLessEqual(max(r.count("<br>") for r in rows), 4)
            self.assertNotIn(t[K.TXT_CHG_MORE][:3], "".join(rows[:-1]), lang)                  # a built-in one has room
            for first, n, change in ((K.TXT_ERW_D_FIGL0, len(K.CHAR_PRESETS), "; Hank: Tempo 200 %"),
                                     (K.TXT_ERW_D_ITML0, len(K.ITEM_PRESETS), "; Turbodose: Dauer 200 %")):
                for k in range(n):
                    self.assertNotIn("<br>", t[first + k])
                    rows.append(erw_row(t, t[first + k] % ()))
                rows.append(erw_row(t, changes=[change] * 24))
                self.assertIn(t[K.TXT_CHG_MORE][:2], rows[-1])
            rows += [erw_wrap(t[n]) for n in (K.TXT_OPP_TAB, K.TXT_ITEMS_TAB)]
            if lang == "de":                                        # (no break in the middle of "Für den Erfolg")
                self.assertIn("50 %.<br>Für den Erfolg", "".join(rows))
            for row in rows:
                self.assertLess(len(t[K.TXT_ERW_ROW_HINT] % row), K.TAB_TEXT_BUF)
                self.assertLessEqual(row.count("<br>"), 4)
                for part in row.split("<br>"):
                    self.assertLessEqual(erw_width(part), 82, (lang, row))

    def test_preset_steps(self):
        # "Geändert" stands right behind the preset it came from, every way back leads to it, and the row goes round
        entries, at, kept = [0, 1, 2, 4], (2, True), None
        for way, want in ((1, (4, False)), (1, (0, False)), (-1, (4, False)), (-1, (2, True)), (-1, (2, False)), (-1, (1, False)), (-1, (0, False)),
                          (-1, (4, False)), (1, (0, False)), (1, (1, False)), (1, (2, False)), (1, (2, True)), (1, (4, False)), (1, (0, False))):
            at, kept = preset_steps(entries, at, kept, way)
            if want == (2, True):
                self.assertIsNone(kept)
            self.assertEqual(at, want)
        self.assertEqual(preset_steps(entries, (1, True), None, 1), ((2, False), 1))
        self.assertEqual(preset_steps(entries, (2, True), None, -1), ((2, False), 2))

    def test_opp_rows_fit(self):
        # under the rows of "Gegner" is room for five lines: random characters, the rows' explanations
        rnd = random.Random(1)
        for lang in ("de", "en"):
            t = dict(text_overrides(lang))
            for _ in range(500):
                v = [rnd.choice(K.TEMPO_STEPS) for _ in range(7)] + [rnd.randrange(2) for _ in range(7)] + [1] * 7
                v += [K.char_size_pack(rnd.randrange(5, 21) * 10, rnd.choice((0, 0, 50, 200))) for _ in range(8)]
                row = erw_row(t, changes=changes_chars(t, v, K.char_preset_values(1)))
                self.assertLessEqual(row.count("<br>"), 4, row)
            for row in K.OPP_ITEM_ROWS + K.TRACK_ROWS + K.ITEMS_ALL_ROWS:
                self.assertLessEqual(t[K.TXT_INFO[row - 1]].count("<br>"), 2)              # (larger: 26 a line)
                self.assertLessEqual(max(map(erw_width, t[K.TXT_INFO[row - 1]].split("<br>"))), 75)

    def test_random_rows(self):
        # "Zufall" draws each row that no preset holds, on its tab, from values its row has, never the switches
        offs = [off for off, _, _ in K.ERW_DRAWS]
        self.assertEqual(sorted(offs, key=str), sorted({K.KARTS_VALUE, K.STARTPOS_VALUE, K.OPP_VALUE, K.NEW_VALUE, *(K.RESET_VALUES + 4 * k for k in range(3)),
                                               K.LAPS_VALUE, K.TRACK_GRAV_VALUE, K.ITEM_RESPAWN_VALUE, K.ITEM_SPECIAL_VALUE, K.ROUTES_VALUE, K.SIZE_ALL_VALUE, *(K.ITEMS_ALL_VALUES + 4 * k for k in range(3))}))
        self.assertEqual(sorted(offs, key=str), sorted((off for rows in K.ERW_DRAW_ROWS.values() for off in rows), key=str))
        self.assertNotIn(K.PERCHAR_VALUE, offs)
        self.assertNotIn(K.ITEM_PERITEM_VALUE, offs)
        for off, (lo, hi, step, std), values in K.ERW_DRAWS:
            self.assertEqual(len(set(values)), len(values))
            self.assertIn(std, values)          # the game's own can come up
            self.assertLess(len(values), 0x80)  # push imm8
            for v in values:
                if off in (K.OPP_VALUE, K.SIZE_ALL_VALUE):
                    self.assertIn(v, K.TEMPO_STEPS if off == K.OPP_VALUE else K.SIZE_CODES)
                else:
                    self.assertTrue(lo <= v <= hi and (v - lo) % step == 0, (off, v))
            if off == K.KARTS_VALUE:
                self.assertGreaterEqual(min(values), K.KARTS_MIN_2P)   # never "Zufall", two players fit

    def test_texts(self):
        for lang in ("de", "en"):                                       # a text file splits at ";"
            for k, v in text_overrides(lang):
                if K.TXT_ERW_BUTTON <= k <= K.TXT_CHG_LAST:
                    self.assertNotIn(";", v, (lang, k))


if __name__ == "__main__":
    unittest.main()
