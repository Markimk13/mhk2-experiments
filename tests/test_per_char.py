"""Computer karts per character (issue #41): the row "Pro Figur" of "Gegner", the page "Figuren",
where their values sit in GameParameters, and which kart drives improved."""
import unittest

import helpers  # noqa: F401  (puts tools/ on the path)
from mhk2patch import model
from mhk2patch.consts import (CH_CUSTOM0, CH_ORDER, CHAR_PRESETS, HS_OTHER, KARTS_RANDOM, PERCHAR_OFF, PERCHAR_OWN,
                              PERCHAR_PRESET0, champ_index, CHAR_SMART_VALUES, CHAR_TEMPO_VALUES, CHARS, CHARS_BASE, CHARS_END, CHARS_MARK,
                              KARTS_MAX, OPP_STANDARD, PERCHAR_VALUE, ROW_CHAR_SMART, ROW_CHAR_TEMPO, ROW_LAST,
                              ROW_PERCHAR, ROW_STARTPOS, STARTPOS_VALUE, TUNE_MARK, TUNE_VALUES, row_offset)


class RowOffset(unittest.TestCase):
    def test_old_rows_stay(self):
        for row in range(1, ROW_PERCHAR):
            self.assertEqual(row_offset(row), TUNE_VALUES + 4 * (row - 1))
        self.assertEqual(row_offset(ROW_STARTPOS), STARTPOS_VALUE)
        self.assertLessEqual(row_offset(ROW_PERCHAR - 1) + 4, TUNE_MARK)

    def test_new_rows_in_entry_58(self):
        self.assertEqual(row_offset(ROW_PERCHAR), PERCHAR_VALUE)
        self.assertEqual(PERCHAR_VALUE, CHARS_MARK + 4)
        self.assertGreaterEqual(CHARS_MARK, CHARS_BASE)
        for c in range(CHARS):
            self.assertEqual(row_offset(ROW_CHAR_TEMPO + c), CHAR_TEMPO_VALUES + 4 * c)
            self.assertEqual(row_offset(ROW_CHAR_SMART + c), CHAR_SMART_VALUES + 4 * c)
        self.assertEqual(ROW_LAST, ROW_CHAR_SMART + 3 * CHARS)     # "An", "Größe" and "Du" behind "Verbessert"
        self.assertEqual(row_offset(ROW_LAST) + 4, CHARS_END)
        self.assertLessEqual(CHARS_END - CHARS_BASE, 0xB4)      # one highscore entry


class OppSmart(unittest.TestCase):
    def test_one_player_as_before(self):
        # up to 7 karts: kart numbers 1..N, as before #41
        for n in range(7):
            self.assertEqual([k for k in range(1, 7) if model.opp_smart(k, 1, n)], list(range(1, n + 1)))

    def test_two_players_count_computer_slots(self):
        self.assertEqual([k for k in range(2, 7) if model.opp_smart(k, 2, 2)], [2, 3])
        self.assertFalse(model.opp_smart(4, 2, 2))

    def test_copies_follow_their_slot(self):
        for humans in (1, 2):
            for n in range(7):
                for kart in range(7, KARTS_MAX):
                    self.assertEqual(model.opp_smart(kart, humans, n),
                                     model.opp_smart(model.kart_slot(kart, humans), humans, n))

    def test_per_character(self):
        smart = (1, 0, 0, 1, 0, 0, 1)
        for c in range(CHARS):
            self.assertEqual(model.opp_smart(5, 1, 0, smart, c), bool(smart[c]))


class OppTempo(unittest.TestCase):
    def test_row_without_per_character(self):
        self.assertEqual(model.opp_tempo(None, 3, 140, 100), 140)

    def test_standard_is_the_class(self):
        tempo = (OPP_STANDARD, 150, 200, OPP_STANDARD, 80, 100, 120)
        self.assertEqual(model.opp_tempo(tempo, 0, 140, 110), 110)
        self.assertEqual(model.opp_tempo(tempo, 2, 140, 110), 200)


class OppCharsSummary(unittest.TestCase):
    """The line of "Gegner" with "Pro Figur": the opponents' tempo range and improved characters."""
    def test_range_without_the_player(self):
        std = model.OPP_STANDARD
        tempo = [200, 30, 80, std, 50, 60, 70]
        smart = [1, 1, 0, 1, 0, 0, 0]
        # player 1 drives character 0: its 200 % and its "Verbessert" do not count
        self.assertEqual(model.opp_chars_summary(tempo, smart, [0], 40), ((30, 80), 2))
        # two players (0 and 1)
        self.assertEqual(model.opp_chars_summary(tempo, smart, [0, 1], 90), ((50, 90), 1))

    def test_standard(self):
        std = model.OPP_STANDARD
        self.assertEqual(model.opp_chars_summary([std] * CHARS, [0] * CHARS, [3], 0), (None, 0))
        # every opponent on "Standard" but the player's own character: still "Standard"
        self.assertEqual(model.opp_chars_summary([std] * 3 + [120] + [std] * 3, [1] * CHARS, [3], 0), (None, 6))
        self.assertEqual(model.opp_chars_summary([70] * CHARS, [0] * CHARS, [2], 0), ((70, 70), 0))


class TempoSteps(unittest.TestCase):
    """The steps of "Tempo" (1.14, user 2026-12-12): Standard, then -50..200 by 10."""
    def test_walk_up_and_down(self):
        from mhk2patch.consts import TEMPO_STEPS, TUNE_ROWS, ROW_OPP
        v, seen = OPP_STANDARD, [OPP_STANDARD]
        while v != TEMPO_STEPS[-1]:
            v = model.tempo_step(v, 1)
            seen.append(v)
        self.assertEqual(tuple(seen), TEMPO_STEPS)
        self.assertEqual(seen[:3], [OPP_STANDARD, -50, -40])
        self.assertEqual(seen[-6:], [150, 160, 170, 180, 190, 200])
        self.assertEqual(model.tempo_step(200, 1), 200)
        self.assertEqual(model.tempo_step(-50, -1), OPP_STANDARD)
        self.assertEqual(model.tempo_step(OPP_STANDARD, -1), OPP_STANDARD)
        lo, hi = TUNE_ROWS[ROW_OPP - 1][:2]
        self.assertEqual((lo, hi), (TEMPO_STEPS[0], TEMPO_STEPS[-1]))

    def test_old_values_join_the_steps(self):
        # up to 1.14-pre9: -100..200 by 25
        self.assertEqual(model.tempo_step(200, -1), 190)
        self.assertEqual(model.tempo_step(175, 1), 180)
        self.assertEqual(model.tempo_step(-100, 1), -50)
        self.assertEqual(model.tempo_step(-75, -1), OPP_STANDARD)
        self.assertEqual(model.tempo_step(-25, 1), -20)
        self.assertEqual(model.tempo_step(125, -1), 120)
        self.assertEqual(model.tempo_step(25, 1), 30)          # the 25 % steps up to 1.14-pre12
        self.assertEqual(model.tempo_step(75, -1), 70)
        self.assertEqual(model.tempo_step(0, 1), 10)


if __name__ == "__main__":
    unittest.main()


class CharOn(unittest.TestCase):
    """The column "An" of "Figuren": which characters the computer karts take (1.14)."""
    SLOTS = (0, 4, 2, 6, 1, 5, 3)          # a championship's draw: player 1 drives character 0

    def test_rows_and_offsets(self):
        from mhk2patch.consts import (CHAR_ON_VALUES, CHARS_ITEM_ROWS, CHARS_ON_MARK, ON_ROW, ROW_CHAR_ON,
                                      TUNE_LIMIT_ITEM, TXT_INFO, TXT_CHAR_ON_INFO)
        self.assertEqual(ROW_CHAR_ON, ROW_CHAR_SMART + CHARS)
        self.assertEqual(ROW_LAST, ROW_CHAR_ON + 2 * CHARS)           # "Größe" and "Du" behind "An"
        for c in range(CHARS):
            self.assertEqual(row_offset(ROW_CHAR_ON + c), CHAR_ON_VALUES + 4 * c)
        self.assertEqual(CHAR_ON_VALUES, CHAR_SMART_VALUES + 4 * CHARS)   # the old values stay where they were
        self.assertLessEqual(CHARS_END, CHARS_ON_MARK)
        self.assertEqual(ON_ROW, (0, 1, 1, 1))                            # on by default
        self.assertEqual(CHARS_ITEM_ROWS[:CHARS], tuple(range(ROW_CHAR_ON, ROW_CHAR_ON + CHARS)))
        self.assertEqual(CHARS_ITEM_ROWS[CHARS:2 * CHARS], tuple(range(ROW_CHAR_TEMPO, ROW_CHAR_TEMPO + CHARS)))
        self.assertEqual(TUNE_LIMIT_ITEM["chars"], 4 * CHARS + 2)     # + "Größe" and "Du" (#41 point 4)
        self.assertEqual(TXT_INFO[ROW_CHAR_ON - 1:ROW_CHAR_ON - 1 + CHARS], (TXT_CHAR_ON_INFO,) * CHARS)

    def test_all_on_is_as_before_up_to_7_karts(self):
        on = [1] * CHARS
        for humans in (1, 2):
            self.assertEqual(model.char_order(self.SLOTS, humans, on),
                             list(self.SLOTS[humans:]) + list(self.SLOTS[:humans]))
            for k in range(7):
                self.assertEqual(model.kart_char(k, self.SLOTS, humans, on), self.SLOTS[k])

    def test_all_on_the_players_character_from_the_8th_kart(self):
        on = [1] * CHARS
        self.assertEqual([model.kart_char(k, self.SLOTS, 1, on) for k in range(7, 14)], [0, 4, 2, 6, 1, 5, 3])

    def test_only_characters_that_are_on(self):
        on = [0, 0, 1, 0, 1, 0, 1]         # Moorfrosch, Schneemann, Hank
        chars = [model.kart_char(k, self.SLOTS, 1, on) for k in range(12)]
        self.assertEqual(chars, [0] + [4, 2, 6] * 3 + [4, 2])
        self.assertEqual([model.char_group(chars, k) for k in range(12)], [1, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4])

    def test_the_players_character_only(self):
        on = [1, 0, 0, 0, 0, 0, 0]
        chars = [model.kart_char(k, self.SLOTS, 1, on) for k in range(5)]
        self.assertEqual(chars, [0] * 5)
        self.assertEqual([model.char_group(chars, k) for k in range(5)], [1, 2, 3, 4, 5])  # "Moorhuhn 2" ...

    def test_two_players(self):
        on = [1, 0, 0, 0, 1, 0, 0]         # player 1's and player 2's characters
        self.assertEqual([model.kart_char(k, self.SLOTS, 2, on) for k in range(6)], [0, 4, 0, 4, 0, 4])

    def test_none_on_falls_back(self):
        self.assertEqual(model.char_order(self.SLOTS, 1, [0] * CHARS), list(self.SLOTS[1:]))

    def test_without_per_character_the_slots(self):
        for humans in (1, 2):
            for k in range(KARTS_MAX):
                self.assertEqual(model.kart_char(k, self.SLOTS, humans), self.SLOTS[model.kart_slot(k, humans)])
                chars = [model.kart_char(j, self.SLOTS, humans) for j in range(KARTS_MAX)]
                if k >= humans:
                    self.assertEqual(model.char_group(chars, k), model.kart_group(k, humans))

    def test_line_characters(self):
        on = [1] * CHARS
        self.assertEqual(model.opp_chars(self.SLOTS, 1, on, 6), [1, 2, 3, 4, 5, 6])
        self.assertEqual(model.opp_chars(self.SLOTS, 1, on, 2), [1, 2, 3, 4, 5, 6])   # any of them may race
        self.assertEqual(model.opp_chars(self.SLOTS, 1, on, 7), list(range(7)))
        self.assertEqual(model.opp_chars(self.SLOTS, 1, on, None), list(range(7)))
        self.assertEqual(model.opp_chars(self.SLOTS, 1, [1, 0, 1, 0, 0, 0, 0], 1), [2])
        self.assertEqual(model.opp_chars(self.SLOTS, 1, [1, 0, 1, 0, 0, 0, 0], 2), [0, 2])
        self.assertEqual(model.opp_chars(self.SLOTS, 2, [1, 0, 0, 0, 1, 0, 0], 3), [0, 4])
        std = OPP_STANDARD
        tempo = [50, std, 80, std, std, std, std]
        self.assertEqual(model.opp_chars_summary(tempo, [1] + [0] * 6, [0], 0, [0, 2]), ((50, 80), 1))


class PercharPresets(unittest.TestCase):
    """The row "Pro Figur" as presets (#41 point 2): Aus, Eigene, then CHAR_PRESETS."""
    OWN = [OPP_STANDARD, 120, 80, 100, 150, 90, 70] + [1, 0, 0, 1, 0, 0, 0]

    def test_row_and_storage(self):
        from mhk2patch.consts import (CHAR_PRESETS, CHARS_OWN_N, CHARS_OWN_VALUES, CHARS_ON_MARK, CHARS_ROOM,
                                      PERCHAR_OFF, PERCHAR_OWN, PERCHAR_PRESET0, PERCHAR_ROW, TEMPO_STEPS)
        self.assertEqual((PERCHAR_OFF, PERCHAR_OWN), (0, 1))       # an old save's 1 ("An") is "Eigene"
        self.assertEqual(PERCHAR_ROW, (0, PERCHAR_PRESET0 + len(CHAR_PRESETS) - 1, 1, 0))
        self.assertEqual(CHARS_OWN_VALUES + 2 * CHARS_OWN_N, CHARS_ON_MARK)
        self.assertGreaterEqual(CHARS_OWN_VALUES, CHARS_END + 4)       # "Größe" and "Du" (#41 point 4) and their marker fit
        self.assertGreaterEqual(CHARS_ROOM, 0)
        for _, tempos, smart in CHAR_PRESETS:
            self.assertTrue(all(t in TEMPO_STEPS for t in tempos))
            self.assertTrue(all(-0x8000 <= t < 0x8000 for t in tempos))   # the own values are kept as words

    def test_presets(self):
        std = OPP_STANDARD
        self.assertIsNone(model.char_preset(0))
        self.assertIsNone(model.char_preset(1))
        self.assertEqual(model.char_preset(3), ([std] * 4 + [200] + [std] * 2, [0] * 4 + [1] + [0] * 2))  # Rivale
        self.assertEqual(model.char_preset(5), ([150] * CHARS, [1] * CHARS))                             # Profis
        self.assertEqual(model.char_preset(2)[1], [0] * CHARS)
        self.assertEqual(model.char_preset(4)[1], [0] * CHARS)

    def test_equal_pace_evens_the_top_speed(self):
        """Gleich schnell: the computed top speeds of the characters closer together than at 100 %
        (Tempo above 100 %: the gearing times 1 + OPP_SPEED_K * (T - 100) / 100, the pull T / 100)."""
        from mhk2patch.consts import OPP_SPEED_K, TUNE_PRESETS
        presets = dict(TUNE_PRESETS)

        def top(cls, c, t):
            v = list(presets[cls])
            v[0] *= 1 + OPP_SPEED_K * (t - 100) / 100
            v[1] *= t / 100
            return model.top_speed(v, c)
        eq = model.char_preset(2)[0]
        for cls, most in (("150 cc", 0.02), ("200 cc", 0.02), ("250 cc", 0.06)):
            tops = [top(cls, c, eq[c]) for c in range(CHARS)]
            stock = [top(cls, c, 100) for c in range(CHARS)]
            self.assertLess(max(tops) / min(tops) - 1, most)
            self.assertGreater(max(stock) / min(stock) - 1, 0.12)

    def test_reverse_turns_the_top_speed_order(self):
        """Umgekehrt: the slower a character's top speed at 100 %, the higher its Tempo."""
        from mhk2patch.consts import TUNE_PRESETS
        stock = [model.top_speed(list(dict(TUNE_PRESETS)["150 cc"]), c) for c in range(CHARS)]
        rev = model.char_preset(4)[0]
        for a in range(CHARS):
            for b in range(CHARS):
                if stock[a] < stock[b] - 0.01:
                    self.assertGreater(rev[a], rev[b])

    def test_choose_keeps_the_own_values(self):
        values, own = self.OWN, [0] * 14
        values, own = model.perchar_choose(1, 2, values, own)           # Eigene -> Gleich schnell
        self.assertEqual(own, self.OWN)
        self.assertEqual(values, sum(model.char_preset(2), []))
        values, own = model.perchar_choose(2, 5, values, own)           # -> Profis: the own ones stay kept
        self.assertEqual((values, own), (sum(model.char_preset(5), []), self.OWN))
        values, own = model.perchar_choose(5, 1, values, own)           # back to Eigene
        self.assertEqual(values, self.OWN)
        values, own = model.perchar_choose(1, 0, values, own)           # Aus: nothing changes
        self.assertEqual(values, self.OWN)
        values, own = model.perchar_choose(0, 3, values, own)           # Aus -> Rivale -> Aus
        values, own = model.perchar_choose(3, 0, values, own)
        self.assertEqual(values, self.OWN)

    def test_edit_makes_it_own(self):
        from mhk2patch.consts import ROW_CHAR_ON
        self.assertEqual(model.perchar_edit(3, ROW_CHAR_TEMPO + 2), 1)
        self.assertEqual(model.perchar_edit(5, ROW_CHAR_SMART + 6), 1)
        self.assertEqual(model.perchar_edit(5, ROW_CHAR_ON), 5)          # "An" is no value of a preset
        self.assertEqual(model.perchar_edit(1, ROW_CHAR_TEMPO), 1)
        self.assertEqual(model.perchar_edit(0, ROW_CHAR_TEMPO), 0)

    def test_texts(self):
        from mhk2patch.consts import CHAR_PRESETS, TXT_OPP_VALUES_PRESET, TXT_PERCHAR_INFO, TXT_PERCHAR_PRESET, TXT_PERCHAR_ROW
        from mhk2patch.texts import text_overrides
        for lang in ("de", "en"):
            lines = dict(text_overrides(lang, lines_only=True))
            ids = [TXT_PERCHAR_ROW, TXT_PERCHAR_ROW + 1] + [TXT_PERCHAR_PRESET + k for k in range(len(CHAR_PRESETS))]
            self.assertEqual(len({lines[i] for i in ids}), len(ids))
            self.assertNotIn(TXT_PERCHAR_INFO, ids)
            for k in range(len(CHAR_PRESETS)):
                self.assertEqual(lines[TXT_OPP_VALUES_PRESET + k].count("%s"), 1)
        de = dict(text_overrides("de", lines_only=True))
        self.assertEqual(de[TXT_PERCHAR_ROW + 1], "Pro Figur: Eigene")
        self.assertEqual(de[TXT_PERCHAR_PRESET], "Pro Figur: Gleich schnell")
        self.assertEqual(de[TXT_OPP_VALUES_PRESET] % "12", "Gleich schnell, Computer-Karts 12")


class ChampCustom(unittest.TestCase):
    """Championship lists of own "Gegner" settings (#41 point 3): model.opp_custom and the table
    entries they use (champ_index)."""
    STD = [OPP_STANDARD] * CHARS
    ON = [1] * CHARS

    def test_stock(self):
        self.assertFalse(model.opp_custom())
        self.assertFalse(model.opp_custom(7, OPP_STANDARD, PERCHAR_OFF, [150] * CHARS, [0] * CHARS))  # "Pro Figur" off

    def test_karts_and_tempo(self):
        self.assertTrue(model.opp_custom(karts=8))
        self.assertTrue(model.opp_custom(karts=6))
        self.assertTrue(model.opp_custom(karts=KARTS_RANDOM))
        self.assertTrue(model.opp_custom(tempo=0))
        self.assertTrue(model.opp_custom(tempo=100))

    def test_perchar(self):
        self.assertFalse(model.opp_custom(perchar=PERCHAR_OWN, char_tempo=self.STD, char_on=self.ON))
        self.assertFalse(model.opp_custom(perchar=PERCHAR_OWN))
        tempo = list(self.STD)
        tempo[4] = 100
        self.assertTrue(model.opp_custom(perchar=PERCHAR_OWN, char_tempo=tempo, char_on=self.ON))
        off = list(self.ON)
        off[2] = 0
        self.assertTrue(model.opp_custom(perchar=PERCHAR_OWN, char_tempo=self.STD, char_on=off))
        for k, (_, tempos, _) in enumerate(CHAR_PRESETS):    # every preset has a "Tempo" of its own
            self.assertTrue(model.opp_custom(perchar=PERCHAR_PRESET0 + k, char_tempo=list(tempos), char_on=self.ON))

    def test_entries(self):
        stock = {champ_index(c, m) for c in range(6) for m in (2, 3)}
        custom = {champ_index(c, m, True) for c in range(6) for m in (2, 3)}
        self.assertEqual(sorted(stock), [2, 3, 12, 13, 22, 23, 32, 33, 42, 43, 52, 53])
        self.assertEqual(sorted(custom), [4, 5, 14, 15, 24, 25, 34, 35, 44, 45, 54, 55])
        self.assertEqual(champ_index(4, 2, True), 34)       # 250 cc, Meisterschaft 1
        self.assertEqual(champ_index(5, 3, True), 15)       # the tuning class, Meisterschaft 2

    def test_browser_order(self):
        self.assertEqual(CH_ORDER[:6], (0, 1, 2, 3, 4, 5))
        self.assertEqual(CH_ORDER[6:], tuple(range(CH_CUSTOM0, CH_CUSTOM0 + 6)))
        self.assertGreater(CH_CUSTOM0, HS_OTHER)


class KartSize(unittest.TestCase):
    """The column "Größe" and the row "Du" of "Figuren" (#41 point 4, a first step of #19)."""
    SIZES = [100, 50, 200, 120, 90, 150, 60]

    def test_rows_and_storage(self):
        from mhk2patch.consts import (CHAR_SIZE_VALUES, CHARS_COLS, CHARS_ITEM_DU, CHARS_ITEM_ROWS, CHARS_OWN_VALUES,
                                      CHARS_SIZE_MARK, CHARS_X_COLS, ROW_CHAR_ON, ROW_CHAR_SIZE, ROW_SIZE_DU,
                                      SIZE_DU_VALUE, SIZE_ROW, SIZE_STD, TXT_CHAR_SIZE_INFO, TXT_CHARS_HEADS,
                                      TXT_INFO, TXT_SIZE_DU_INFO)
        self.assertEqual(SIZE_ROW, (50, 200, 10, SIZE_STD))
        self.assertEqual(SIZE_STD, 100)
        self.assertEqual((ROW_CHAR_SIZE, ROW_SIZE_DU, ROW_LAST), (35, 42, 42))
        for c in range(CHARS):
            self.assertEqual(row_offset(ROW_CHAR_SIZE + c), CHAR_SIZE_VALUES + 4 * c)
        self.assertEqual(row_offset(ROW_SIZE_DU), SIZE_DU_VALUE)
        self.assertEqual(CHAR_SIZE_VALUES, row_offset(ROW_CHAR_ON) + 4 * CHARS)   # the old rows stay where they were
        self.assertLessEqual(SIZE_DU_VALUE + 4, CHARS_SIZE_MARK)
        self.assertEqual(CHARS_SIZE_MARK + 4, CHARS_OWN_VALUES)
        self.assertEqual(CHARS_COLS[-1], ROW_CHAR_SIZE)                   # right of "Verbessert"
        self.assertEqual(len(CHARS_X_COLS), len(CHARS_COLS))
        self.assertEqual(len(TXT_CHARS_HEADS), len(CHARS_COLS))
        self.assertEqual(CHARS_ITEM_ROWS[3 * CHARS:], tuple(range(ROW_CHAR_SIZE, ROW_SIZE_DU + 1)))
        self.assertEqual(CHARS_ITEM_ROWS[CHARS_ITEM_DU], ROW_SIZE_DU)    # "Du" the last item, below Hank's "Größe"
        self.assertEqual(TXT_INFO[ROW_CHAR_SIZE - 1:], (TXT_CHAR_SIZE_INFO,) * CHARS + (TXT_SIZE_DU_INFO,))

    def test_presets_leave_the_sizes(self):
        from mhk2patch.consts import PERCHAR_PRESET0, ROW_CHAR_SIZE, ROW_SIZE_DU
        for row in range(ROW_CHAR_SIZE, ROW_SIZE_DU + 1):
            self.assertEqual(model.perchar_edit(PERCHAR_PRESET0, row), PERCHAR_PRESET0)

    def test_kart_size(self):
        chars = [0, 4, 2, 6, 1, 5, 3, 4, 2]
        sizes = self.SIZES
        self.assertEqual([model.kart_size(k, 1, chars, sizes, 130) for k in range(9)],
                         [130, 90, 200, 60, 50, 150, 120, 90, 200])
        # two players: both human karts have "Du"
        self.assertEqual([model.kart_size(k, 2, chars, sizes, 70) for k in range(4)], [70, 70, 200, 60])
        # not counting (Pro Figur off, a time trial, a challenge): every kart 100 %
        self.assertEqual({model.kart_size(k, 1, chars, sizes, 130, counts=False) for k in range(9)}, {100})
        # a broken save
        self.assertEqual(model.kart_size(0, 1, chars, sizes, 300), 100)
        self.assertEqual(model.kart_size(1, 1, chars, [40] * CHARS, 100), 100)

    def test_kart_box(self):
        half, centre = (0.625, 0.2, 0.555), (0.0875, 0.0, 0.0)       # karts.txt
        self.assertEqual(model.kart_box(100, half, centre), (half, centre))
        for size in (50, 150, 200):
            (hx, hy, hz), (cx, cy, cz) = model.kart_box(size, half, centre)
            s = size / 100
            self.assertAlmostEqual(hx, 0.625 * s)
            self.assertAlmostEqual(hz, 0.555 * s)
            self.assertAlmostEqual(cy - hy, -0.2)                        # the bottom stays: same ground clearance
            self.assertAlmostEqual(cx, 0.0875 * s)

    def test_custom(self):
        std = [100] * (CHARS + 1)
        self.assertFalse(model.opp_custom(perchar=1, sizes=std))
        self.assertTrue(model.opp_custom(perchar=1, sizes=[100] * CHARS + [120]))       # "Du"
        self.assertTrue(model.opp_custom(perchar=1, sizes=[100, 50] + [100] * (CHARS - 1)))
        self.assertTrue(model.opp_custom(perchar=2, sizes=[200] * (CHARS + 1)))         # a preset keeps the sizes
        self.assertFalse(model.opp_custom(perchar=0, sizes=[200] * (CHARS + 1)))        # "Pro Figur" off: no sizes


if __name__ == "__main__":
    unittest.main()
