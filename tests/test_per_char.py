"""Computer karts per character (issue #41): the row "Pro Fahrer" of "Gegner", the page "Fahrer",
where their values sit in GameParameters, and which kart drives improved."""
import math
import unittest

import helpers  # noqa: F401  (puts tools/ on the path)
from mhk2patch import model
from mhk2patch.consts import (CH_CUSTOM0, CH_ORDER, CHAR_PRESETS, HS_OTHER, KARTS_RANDOM, PERCHAR_OFF, PERCHAR_ON,
                              champ_index, CHAR_SMART_VALUES, CHAR_TEMPO_VALUES, CHARS, CHARS_BASE, CHARS_END, CHARS_MARK,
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

    def test_equal_pace_takes_the_computed(self):
        tempo = (100, 100, 150, 120, 100, 180, 110)
        self.assertEqual(model.opp_tempo(tempo, 5, 140, 110, equal=(100, 100, 102, 101, 100, 105, 101)), 105)
        self.assertEqual(model.opp_tempo(None, 5, 140, 110, equal=(100,) * 7), 140)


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
    """The column "An" of "Fahrer": which characters the computer karts take (1.14)."""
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
        self.assertEqual(TUNE_LIMIT_ITEM["chars"], 5 * CHARS + 7)     # five buttons + "Größe", "Stärke" with "Du"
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


def preset_tempos(k):
    """"Tempo" of the seven characters in built-in preset k (1..)."""
    from mhk2patch.consts import char_preset_values
    return list(char_preset_values(k)[:CHARS])


class KartStrength(unittest.TestCase):
    """The column "Stärke" of "Fahrer" (1.14, #41): the kart's mass in crashes, in the second byte of "Größe"."""

    def test_storage(self):
        from mhk2patch.consts import (CHAR_SIZE_VALUES, CHARS_COL_ITEMS, CHARS_COLS, CHARS_ITEM_DU, CHARS_ITEM_ROWS,
                                      CHARS_ITEM_STR, CHARS_ITEM_STR_DU, CHARS_PRESET_ROWS, PAGE_CHARS, ROW_CHAR_STR, SIZE_STEPS,
                                      ROW_CHARSX0, ROW_FALL, ROW_ROWS, ROW_STR_DU, SIZE_DU_VALUE, STR_FOLLOW, STR_ROW,
                                      SUB_PAGES, TXT_CHAR_STR_INFO, TXT_INFO, TXT_STR_DU_INFO, char_size_pack,
                                      char_size_split)
        self.assertEqual((ROW_CHAR_STR, ROW_STR_DU, ROW_ROWS), (ROW_FALL + 8, ROW_FALL + 15, ROW_FALL + 15))
        for c in range(CHARS):                                          # no dword of their own
            self.assertEqual(row_offset(ROW_CHAR_STR + c), CHAR_SIZE_VALUES + 4 * c)
        self.assertEqual(row_offset(ROW_STR_DU), SIZE_DU_VALUE)
        self.assertEqual(CHARS_PRESET_ROWS, 29)
        self.assertEqual(STR_ROW, (0, 27, 1, 0))
        self.assertEqual(char_size_split(100), (100, STR_FOLLOW))       # what an old save, slot or preset has
        seen = set()
        for size in range(50, 201, 10):                                 # the range until 1.14-pre399: every value as it was
            self.assertEqual(char_size_pack(size), size)
            for n in range(1, 17):
                v = char_size_pack(size, 40 + 10 * n)
                self.assertEqual((v & 0xFF, v >> 8), (size, n))
                self.assertEqual(char_size_split(v), (size, 40 + 10 * n))
                self.assertLess(v, 0x8000)                              # the own slots keep words
                seen.add(v)
        self.assertEqual(len(seen), 16 * 16)
        self.assertEqual(char_size_split(char_size_pack(200, 200)), (200, 200))
        for size in SIZE_STEPS:                                         # all of today's: each its own word, below 8000h
            for strength in (STR_FOLLOW,) + SIZE_STEPS:
                v = char_size_pack(size, strength)
                self.assertEqual(char_size_split(v), (size, strength))
                self.assertLess(v, 0x8000)
                seen.add(v)
        self.assertEqual(len(seen), len(SIZE_STEPS) * (len(SIZE_STEPS) + 1))
        self.assertEqual(char_size_pack(400, 25), 208 | 25 << 8)        # as they are in saves
        self.assertEqual(char_size_pack(25, 400), 25 | 24 << 8)
        for lost in (28, 0x7F, 0xFFFFFF):                               # a broken save: "wie Größe"
            self.assertEqual(char_size_split(100 | lost << 8), (100, STR_FOLLOW))
        self.assertEqual(CHARS_COLS[-1], ROW_CHAR_STR)
        self.assertEqual(CHARS_COL_ITEMS, (0, 7, 14, 21, 29))
        self.assertEqual((CHARS_ITEM_DU, CHARS_ITEM_STR, CHARS_ITEM_STR_DU), (28, 29, 36))
        self.assertEqual(CHARS_ITEM_ROWS[CHARS_ITEM_STR:], tuple(range(ROW_CHAR_STR, ROW_STR_DU + 1)))
        self.assertIn((PAGE_CHARS, ROW_CHARSX0, ROW_CHARSX0 + 37), SUB_PAGES)
        self.assertEqual(TXT_INFO[ROW_CHAR_STR - 1:ROW_STR_DU], (TXT_CHAR_STR_INFO,) * CHARS + (TXT_STR_DU_INFO,))

    def test_presets(self):
        """Up to "Standard" no built-in preset has a "Stärke": their values are those from before it. Then "Rempler" and "Halb und halb"."""
        from mhk2patch.consts import CHARS_STD, STR_FOLLOW, char_preset_values, char_size_split, size_pct
        got = {p[0]: [char_size_split(v) for v in char_preset_values(k)[3 * CHARS:]] for k, p in enumerate(CHAR_PRESETS, 1)}
        for k, p in enumerate(CHAR_PRESETS, 1):
            if k <= CHARS_STD:
                self.assertEqual([(size_pct(v), STR_FOLLOW) for v in char_preset_values(k)[3 * CHARS:]], got[p[0]])
        self.assertEqual(got["cp_giants"], [(400, 0)] * CHARS + [(100, 0)])
        self.assertEqual(got["cp_dwarfs"], [(25, 0)] * CHARS + [(100, 0)])
        self.assertEqual(got["cp_bullies"], [(50, 200)] * CHARS + [(100, 50)])
        self.assertEqual(got["cp_half"], [(120, 100), (100, 0)] * 3 + [(120, 100), (100, 0)])
        self.assertEqual(got["cp_goliath"], [(50, 0)] * CHARS + [(200, 0)])

    def test_kart_strength(self):
        from mhk2patch.consts import char_size_pack as pack
        chars = [0, 4, 2, 6]
        sizes = [100, 100, pack(200, 50), 100, pack(50, 200), 100, 150]
        args = (chars, sizes, pack(100, 150))
        self.assertEqual([model.kart_size(k, 1, *args) for k in range(4)], [100, 50, 200, 150])
        self.assertEqual([model.kart_strength(k, 1, *args) for k in range(4)], [150, 200, 50, 150])   # Hank: "wie Größe"
        self.assertEqual([model.kart_strength(k, 2, *args) for k in range(4)], [150, 150, 50, 150])
        self.assertEqual({model.kart_strength(k, 1, *args, counts=False) for k in range(4)}, {100})
        self.assertEqual(model.kart_strength(1, 1, chars, [0x7F64] * CHARS, 100), 100)     # a broken save

    def test_physics(self):
        # Größe 100: only what goes with the mass changes, each force and torque in the mass's proportion
        car = {0x60: 20.0, 0x64: 0.625, 0x70: 0.1, 0x84: 0.1, 0x90: 0.2, 0xA8: 20000.0, 0xE0: 0.542, 0x13C: 4.6,
               0x154: 1.8, 0x164: 2.0, 0x180: 0.5, 0x184: 170.0, 0x18C: 40.0, 0x1A8: 3.0, 0x1AC: 2.0, 0x1B0: 100.0}
        for strength in (50, 200):
            new = model.kart_scaled(100, car, strength)
            for off in car:
                m = strength / 100 if off in (0x60, 0x180, 0x1A8, 0x1AC, 0x1B0) else 1
                self.assertAlmostEqual(new[off], car[off] * m, places=4, msg=hex(off))
        # Größe and Stärke apart: the torques on the body go with the inertia (mass x size)
        new = model.kart_scaled(200, car, 50)
        self.assertAlmostEqual(new[0x60], 10.0)
        self.assertAlmostEqual(new[0x64], 1.25)
        self.assertAlmostEqual(new[0x180], 0.25)
        self.assertAlmostEqual(new[0x1B0], 100.0)
        # the drive per mass (mass x torque x diff ratio / radius) stays
        self.assertAlmostEqual(new[0x13C] / new[0x90], car[0x13C] / car[0x90], places=4)

    def test_custom_and_changes(self):
        from mhk2patch.consts import CHARS_STD, char_preset_values, char_size_pack as pack
        from mhk2patch.texts import text_overrides
        self.assertTrue(model.opp_custom(perchar=1, sizes=[100] * CHARS + [pack(100, 120)]))
        self.assertFalse(model.opp_custom(perchar=1, sizes=[pack(100)] * (CHARS + 1)))
        self.assertFalse(model.opp_custom(perchar=0, sizes=[pack(100, 200)] * (CHARS + 1)))
        for lang, want in (("de", "Schneemann: Stärke 50 %, Größe 200 %; Dein Kart: Stärke 150 %, Größe 50 %"),
                           ("en", "Snowman: strength 50 %, size 200 %; Your kart: strength 150 %, size 50 %")):
            t = dict(text_overrides(lang))
            v = list(char_preset_values(CHARS_STD))
            v[3 * CHARS + 4], v[-1] = pack(200, 50), pack(50, 150)
            self.assertEqual("".join(model.changes_chars(t, v)), want)
            v = list(char_preset_values(CHARS_STD))
            v[3 * CHARS:4 * CHARS] = [pack(100, 70)] * CHARS
            self.assertEqual(len(model.changes_chars(t, v)), 1)         # "Alle: ..."

    def test_tables_in_payload(self):
        from mhk2patch.consts import CHARS_ITEM_ROWS, KM_SIZE, ROW_CHAR_STR, STR_ROW
        from mhk2patch.payload import build_payload
        base = 0x008D6000
        code, _, labels = build_payload(base, (1.5, 1.6), (1.5, 2.0), version="1.14")
        at = labels["chars_item_rows"] - base
        self.assertEqual(code[at:at + len(CHARS_ITEM_ROWS)], bytes(CHARS_ITEM_ROWS))
        at = labels["tune_rows"] - base + 8 * (ROW_CHAR_STR - 1)
        self.assertEqual(code[at:at + 64], b"".join(v.to_bytes(2, "little") for v in STR_ROW) * 8)
        self.assertEqual(KM_SIZE["km_str"], KM_SIZE["km_size"])


class FiguresList(unittest.TestCase):
    """The row "Pro Fahrer" (Aus / An) and the list of "Fahrer" (2026-12-13): the own slots, "Geändert", the
    built-in presets of CHAR_PRESETS, each with all 29 values. The own slots: test_own_slots.py."""

    def test_row_and_storage(self):
        from mhk2patch.consts import (CHARS_OWN2, CHARS_OWN2_N, CHARS_OWN_N, CHARS_OWN_VALUES, CHARS_ON_MARK,
                                      CHARS_PRESET_ROWS, CHARS_PRESET_VALUE, CHARS_SIZE_MARK, PERCHAR_ROW, SIZE_STEPS, STR_FOLLOW, char_size_split,
                                      TEMPO_STEPS, char_preset_values)
        self.assertEqual((PERCHAR_OFF, PERCHAR_ON), (0, 1))       # a save's 1 of 1.14-pre6..pre23 ("An") stays "An"
        self.assertEqual(PERCHAR_ROW, (0, 1, 1, 0))
        self.assertEqual(CHARS_OWN_VALUES + 2 * CHARS_OWN_N, CHARS_ON_MARK)
        self.assertEqual(CHARS_PRESET_VALUE, CHARS_END)
        self.assertLessEqual(CHARS_OWN2 + CHARS_OWN2_N, CHARS_SIZE_MARK)   # in the free room, in front of FGSZ
        self.assertEqual(CHARS_PRESET_ROWS, ROW_LAST + 1 - ROW_CHAR_TEMPO)
        self.assertEqual(CHARS_OWN_N + CHARS_OWN2_N, CHARS_PRESET_ROWS)
        for k in range(1, len(CHAR_PRESETS) + 1):
            v = char_preset_values(k)
            self.assertEqual(len(v), CHARS_PRESET_ROWS)
            self.assertTrue(all(t in TEMPO_STEPS for t in v[:CHARS]))
            self.assertIn(1, v[2 * CHARS:3 * CHARS])                   # at least one character on
            for x in v[3 * CHARS:]:                                    # "Größe", with "Stärke" in the second byte
                size, strength = char_size_split(x)
                self.assertIn(size, SIZE_STEPS)
                self.assertIn(strength, (STR_FOLLOW,) + SIZE_STEPS)
                self.assertLess(x, 0x8000)                             # (a signed word in the table)

    def test_presets(self):
        from mhk2patch.consts import CHARS_DAVID, CHARS_PROS, CHARS_STD, DAVID_DU, DAVID_OPP, char_preset_values
        std = OPP_STANDARD
        keys = [p[0] for p in CHAR_PRESETS]
        self.assertEqual(keys[:4], ["cp_equal", "cp_rival", "cp_reverse", "cp_pros"])   # the presets of 1.14-pre24..pre40 first
        rival = char_preset_values(2)
        self.assertEqual(rival[:2 * CHARS], (std,) * 4 + (200,) + (std,) * 2 + (1,) * CHARS)
        self.assertEqual(char_preset_values(CHARS_STD), (std,) * CHARS + (0,) * CHARS + (1,) * CHARS + (100,) * (CHARS + 1))
        self.assertEqual(keys, ["cp_equal", "cp_rival", "cp_reverse", "cp_pros", "cp_giants", "cp_dwarfs", "cp_david", "cp_snowmen", "cp_chaos", "cp_std",
                                "cp_goliath", "cp_bullies", "cp_hens", "cp_half", "cp_mouse"])       # the numbers are in the saves: a new one goes to the end
        self.assertEqual(keys[CHARS_STD - 1], "cp_std")
        for k in range(1, len(keys) + 1):                               # every other preset drives improved, "Halb und halb" in part
            if keys[k - 1] not in ("cp_std", "cp_half"):
                self.assertEqual(char_preset_values(k)[CHARS:2 * CHARS], (1,) * CHARS)
        half = char_preset_values(1 + keys.index("cp_half"))            # moorhuhn, moorfrosch, schneemann, hank
        self.assertEqual(half[:2 * CHARS], (120, std, 120, std, 120, std, 120) + (1, 0, 1, 0, 1, 0, 1))
        self.assertEqual(char_preset_values(1 + keys.index("cp_hens"))[2 * CHARS:], (1, 1, 0, 0, 0, 0, 0) + (100,) * (CHARS + 1))
        mouse = char_preset_values(1 + keys.index("cp_mouse"))
        self.assertEqual(mouse[:CHARS], char_preset_values(3)[:CHARS])
        self.assertEqual(mouse[3 * CHARS:], (200, 170, 60, 80, 100, 50, 90, 100))
        self.assertEqual(len({char_preset_values(k) for k in range(1, len(keys) + 1)}), len(keys))      # so the values name one entry
        self.assertEqual(char_preset_values(CHARS_PROS)[:2 * CHARS], (150,) * CHARS + (1,) * CHARS)
        david = char_preset_values(CHARS_DAVID)
        self.assertEqual((set(david[3 * CHARS:4 * CHARS]), david[-1]), ({DAVID_OPP}, DAVID_DU))
        self.assertEqual(david[2 * CHARS:3 * CHARS], (1,) * CHARS)
        snow = char_preset_values(1 + keys.index("cp_snowmen"))
        self.assertEqual(snow[2 * CHARS:3 * CHARS], (0, 0, 0, 0, 1, 0, 0))             # only Schneemann on
        for k in range(1, 5):                                           # the old presets: all on, size 100
            self.assertEqual(char_preset_values(k)[2 * CHARS:], (1,) * CHARS + (100,) * (CHARS + 1))

    def test_list_layout(self):
        from mhk2patch.consts import (FIGL_COLUMNS, FIGL_ENTRIES, FIGL_ITEM_BACK, FIGL_ITEM_EDIT, FIGL_ITEM_RANDOM,
                                      FIGL_ITEMS, FIGL_N, FIGL_NAV_N, LIST_ALL, LIST_LAST_ITEM, LIST_OWN0, figl_nav)
        own = tuple(range(LIST_OWN0, LIST_ALL))
        self.assertEqual(FIGL_COLUMNS[0], own + (0,))                   # the own slots, then "Geändert"
        self.assertEqual(FIGL_N, len(CHAR_PRESETS) + 1)
        self.assertEqual(sorted(e for e, _, _ in FIGL_ENTRIES), list(range(FIGL_N)) + list(own))
        nav = figl_nav()
        self.assertEqual(len(nav), 4 * FIGL_NAV_N)
        up, down, left, right = (nav[w * FIGL_NAV_N:(w + 1) * FIGL_NAV_N] for w in range(4))
        for k, (_, col, y) in enumerate(FIGL_ENTRIES):
            for way in (left, right):                                   # left / right: another column, an entry
                self.assertLess(way[k], FIGL_ITEMS)
                self.assertNotEqual(FIGL_ENTRIES[way[k]][1], col)
            self.assertIn(down[k], range(FIGL_NAV_N))
        row = (FIGL_ITEM_RANDOM, FIGL_ITEM_EDIT, FIGL_ITEM_BACK)
        for n, k in enumerate(row):
            self.assertEqual((up[k], down[k]), (LIST_LAST_ITEM, LIST_LAST_ITEM))
            self.assertEqual((left[k], right[k]), (row[n - 1], row[(n + 1) % 3]))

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
        eq = preset_tempos(1)
        for cls, most in (("150 cc", 0.02), ("200 cc", 0.02), ("250 cc", 0.06)):
            tops = [top(cls, c, eq[c]) for c in range(CHARS)]
            stock = [top(cls, c, 100) for c in range(CHARS)]
            self.assertLess(max(tops) / min(tops) - 1, most)
            self.assertGreater(max(stock) / min(stock) - 1, 0.12)

    def test_equal_pace_per_class_and_tuning(self):
        """Gleich schnell computed for the race's values (model.equal_tempos, chars_equal): within 1 %
        in 50..200 cc and in the tuning presets whose karts are not at the speed wall, 6 % in 250 cc;
        Formel 1 all near 100 % (there the drag, not the gearing, sets the top speed: the old fixed
        tempos made Kröt 30 % faster)."""
        from mhk2patch.consts import EQ_TEMPO_MIN, TEMPO_MAX, TUNE_PRESETS
        presets = dict(TUNE_PRESETS)

        def spread(values, tempos):
            tops = [model.top_speed(model.equal_values(values, tempos[c]), c) for c in range(CHARS)]
            return max(tops) / min(tops) - 1
        for name, most in (("50 cc", 0.01), ("100 cc", 0.01), ("150 cc", 0.01), ("200 cc", 0.01), ("250 cc", 0.06),
                           ("Formel 1", 0.01), ("Rakete", 0.01), ("Rallye", 0.01), ("300 cc", 0.01),
                           ("Maximale Energie", 0.01)):
            eq = model.equal_tempos(presets[name])
            self.assertTrue(all(EQ_TEMPO_MIN <= t <= TEMPO_MAX for t in eq), name)
            self.assertLess(spread(presets[name], eq), most, name)
        f1 = model.equal_tempos(presets["Formel 1"])
        self.assertLessEqual(max(f1), 106)
        self.assertGreater(spread(presets["Formel 1"], preset_tempos(1)), 0.25)
        self.assertEqual(model.equal_tempos(presets["150 cc"]), [100, 100, 144, 122, 103, 175, 113])
        self.assertEqual(model.equal_tempos(presets["250 cc"]), [100, 100, 116, 107, 103, 146, 116])

    def test_equal_values_and_class_values(self):
        from mhk2patch.consts import TUNE_PRESETS
        self.assertEqual(model.equal_values((155, 200, 1, 2, 3, 4, 5, 6), 100), [155, 200, 1, 2, 3, 4, 5, 6])
        self.assertEqual(model.equal_values((155, 200, 1, 2, 3, 4, 5, 6), 150)[:2], [167, 300])
        self.assertEqual(model.equal_values((360, 50, 1, 2, 3, 4, 5, 6), 101)[:2], [361, 50])
        self.assertEqual(model.class_values(2), list(dict(TUNE_PRESETS)["150 cc"]))
        self.assertEqual(model.class_values(7), list(dict(TUNE_PRESETS)["250 cc"]))
        self.assertEqual(model.class_values(5, (1, 2, 3, 4, 5, 6, 7, 8, 9)), [1, 2, 3, 4, 5, 6, 7, 8])

    def test_reverse_turns_the_top_speed_order(self):
        """Umgekehrt: the slower a character's top speed at 100 %, the higher its Tempo."""
        from mhk2patch.consts import TUNE_PRESETS
        stock = [model.top_speed(list(dict(TUNE_PRESETS)["150 cc"]), c) for c in range(CHARS)]
        rev = preset_tempos(3)
        for a in range(CHARS):
            for b in range(CHARS):
                if stock[a] < stock[b] - 0.01:
                    self.assertGreater(rev[a], rev[b])

    def test_old_saves(self):
        self.assertEqual(model.chars_convert(0, 0), (0, 0))
        self.assertEqual(model.chars_convert(1, 0), (1, 0))             # "Eigene" of pre24..pre40, "An" before
        for old, preset in ((2, 1), (3, 2), (4, 3), (5, 4)):            # Gleich schnell .. Profis
            self.assertEqual(model.chars_convert(old, 0), (PERCHAR_ON, preset))
            self.assertEqual(CHAR_PRESETS[preset - 1][0], ("cp_equal", "cp_rival", "cp_reverse", "cp_pros")[preset - 1])
        self.assertEqual(model.chars_convert(9, 0), (0, 0))             # broken
        self.assertEqual(model.chars_convert(1, len(CHAR_PRESETS)), (1, len(CHAR_PRESETS)))

    def test_texts(self):
        from mhk2patch.consts import (FIGL_N, TXT_CHARS_BUTTON_PRESET, TXT_FIGL_INFO0,
                                      TXT_FIGL_NAME0, TXT_PERCHAR_ROW)
        from mhk2patch.texts import text_overrides
        for lang in ("de", "en"):
            lines = dict(text_overrides(lang))
            names = [lines[TXT_FIGL_NAME0 + e] for e in range(FIGL_N)]
            self.assertEqual(len(set(names)), FIGL_N)
            self.assertTrue(all(len(n) < 0x40 for n in names))         # tune_text's buffer
            for e in range(FIGL_N):
                self.assertIn(names[e] + ":", lines[TXT_FIGL_INFO0 + e])
                self.assertLessEqual(lines[TXT_FIGL_INFO0 + e].count("<br>"), 2)      # three lines fit above the buttons
            self.assertEqual(lines[TXT_PERCHAR_ROW + 1].count("%s"), 1)
            self.assertLess(len(lines[TXT_PERCHAR_ROW + 1] % max(names, key=len)), 0x40)
        de = dict(text_overrides("de"))
        self.assertEqual((de[TXT_PERCHAR_ROW], de[TXT_PERCHAR_ROW + 1]), ("Pro Fahrer: Aus", "Pro Fahrer: %s"))
        self.assertEqual(de[TXT_FIGL_NAME0], "Geändert")
        self.assertEqual(de[TXT_CHARS_BUTTON_PRESET], "Alle Vorlagen")


class ChampCustom(unittest.TestCase):
    """Championship lists of own "Gegner" settings (#41 point 3): model.opp_custom and the table
    entries they use (champ_index)."""
    STD = [OPP_STANDARD] * CHARS
    ON = [1] * CHARS

    def test_stock(self):
        self.assertFalse(model.opp_custom())
        self.assertFalse(model.opp_custom(7, OPP_STANDARD, PERCHAR_OFF, [150] * CHARS, [0] * CHARS))  # "Pro Fahrer" off

    def test_karts_and_tempo(self):
        self.assertTrue(model.opp_custom(karts=8))
        self.assertTrue(model.opp_custom(karts=6))
        self.assertTrue(model.opp_custom(karts=KARTS_RANDOM))
        self.assertTrue(model.opp_custom(tempo=0))
        self.assertTrue(model.opp_custom(tempo=100))

    def test_hidden_rows(self):
        """What the pages hide does not count (user, 2026-12-23): "Tempo" with "Pro Fahrer" on, "Spezial-Items" with
        "Pro Item" on. "Verbesserte Gegner" never does."""
        for tempo in (-50, 0, 100, 200):
            self.assertTrue(model.opp_custom(tempo=tempo))
            self.assertFalse(model.opp_custom(tempo=tempo, perchar=PERCHAR_ON, char_tempo=self.STD, char_on=self.ON))
            self.assertFalse(model.opp_custom(tempo=tempo, perchar=PERCHAR_ON, peritem=1, special=50))
            self.assertTrue(model.opp_custom(karts=8, tempo=tempo, perchar=PERCHAR_ON))        # a shown row still counts
            self.assertTrue(model.ach_hundred(4, 1, 50, 100, tempo=tempo, perchar=PERCHAR_ON))
            self.assertFalse(model.ach_hundred(4, 1, 50, 100, tempo=tempo))
        # Kopf an Kopf: the character's values, not the hidden rows
        self.assertFalse(model.ach_rival(0, 1, 2, tempo=200, new_value=6, perchar=PERCHAR_ON, char_tempo=self.STD, char_smart=[0] * CHARS))
        self.assertTrue(model.ach_rival(0, 1, 2, tempo=0, new_value=0, perchar=PERCHAR_ON, char_tempo=[200] * CHARS, char_smart=[1] * CHARS))
        # the race
        self.assertEqual(model.opp_tempo(self.STD, 3, 200, 30), 30)

    def test_perchar(self):
        self.assertFalse(model.opp_custom(perchar=PERCHAR_ON, char_tempo=self.STD, char_on=self.ON))
        self.assertFalse(model.opp_custom(perchar=PERCHAR_ON))
        tempo = list(self.STD)
        tempo[4] = 100
        self.assertTrue(model.opp_custom(perchar=PERCHAR_ON, char_tempo=tempo, char_on=self.ON))
        off = list(self.ON)
        off[2] = 0
        self.assertTrue(model.opp_custom(perchar=PERCHAR_ON, char_tempo=self.STD, char_on=off))
        from mhk2patch.consts import CHARS_STD, char_preset_values
        self.assertFalse(model.opp_custom(perchar=PERCHAR_ON, char_tempo=list(char_preset_values(CHARS_STD)[:CHARS]),
                                          char_on=self.ON, sizes=[100] * 8))
        for k in range(1, CHARS_STD):                       # every other built-in preset races as custom
            v = char_preset_values(k)
            self.assertTrue(model.opp_custom(perchar=PERCHAR_ON, char_tempo=list(v[:CHARS]),
                                             char_on=list(v[2 * CHARS:3 * CHARS]), sizes=list(v[3 * CHARS:])))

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
    """The column "Größe" and the row "Du" of "Fahrer" (#41 point 4, a first step of #19)."""
    SIZES = [100, 50, 200, 120, 90, 150, 60]

    def test_rows_and_storage(self):
        from mhk2patch.consts import (CHAR_SIZE_VALUES, CHARS_COLS, CHARS_ITEM_DU, CHARS_ITEM_ROWS, CHARS_OWN_VALUES,
                                      CHARS_SIZE_MARK, CHARS_X_COLS, ROW_CHAR_ON, ROW_CHAR_SIZE, ROW_SIZE_DU,
                                      SIZE_DU_VALUE, SIZE_ROW, SIZE_STD, TXT_CHAR_SIZE_INFO, TXT_CHARS_HEADS,
                                      TXT_INFO, TXT_SIZE_DU_INFO)
        self.assertEqual(SIZE_ROW, (25, 208, 10, SIZE_STD))
        self.assertEqual(SIZE_STD, 100)
        self.assertEqual((ROW_CHAR_SIZE, ROW_SIZE_DU, ROW_LAST), (35, 42, 42))
        for c in range(CHARS):
            self.assertEqual(row_offset(ROW_CHAR_SIZE + c), CHAR_SIZE_VALUES + 4 * c)
        self.assertEqual(row_offset(ROW_SIZE_DU), SIZE_DU_VALUE)
        self.assertEqual(CHAR_SIZE_VALUES, row_offset(ROW_CHAR_ON) + 4 * CHARS)   # the old rows stay where they were
        self.assertLessEqual(SIZE_DU_VALUE + 4, CHARS_SIZE_MARK)
        self.assertEqual(CHARS_SIZE_MARK + 4, CHARS_OWN_VALUES)
        self.assertEqual(CHARS_COLS[3], ROW_CHAR_SIZE)                    # right of "Verbessert"
        self.assertEqual(len(CHARS_X_COLS), len(CHARS_COLS))
        self.assertEqual(len(TXT_CHARS_HEADS), len(CHARS_COLS))
        self.assertEqual(CHARS_ITEM_ROWS[3 * CHARS:CHARS_ITEM_DU + 1], tuple(range(ROW_CHAR_SIZE, ROW_SIZE_DU + 1)))
        self.assertEqual(CHARS_ITEM_ROWS[CHARS_ITEM_DU], ROW_SIZE_DU)    # "Du" below Hank's "Größe"
        self.assertEqual(TXT_INFO[ROW_CHAR_SIZE - 1:ROW_LAST], (TXT_CHAR_SIZE_INFO,) * CHARS + (TXT_SIZE_DU_INFO,))

    def test_plan_room(self):
        """Karts above 200 % on Bergwerk drive through the middle of the timber frames; all others keep their line."""
        from mhk2patch import consts as P
        room = lambda p, lat, size=400, level=P.GATE_LEVEL: model.plan_room(size, level, p, lat)
        for p in (0.1, 0.269, 0.5, 0.85, 0.99):
            self.assertEqual([room(p, 1.1, size) for size in (25, 100, P.SIZE_FINE)], [1.1] * 3)
            self.assertEqual(room(p, 1.1, level=5), 1.1)
        self.assertEqual([room(p, lat) for p in (0.1, 0.249, 0.281, 0.7, 0.9) for lat in (-0.2, 0.5, 1.1)], [P.ROOM_LAT[0], 0.5, P.ROOM_LAT[1]] * 5)
        for lat in (-0.2, 0.5, 1.1):                        # in the frames: whatever the dodging says
            self.assertAlmostEqual(room(0.269, lat), 0.60)
            self.assertAlmostEqual(room(0.8492, lat), 0.555)
            self.assertAlmostEqual(room(0.8510, lat), 0.425)
            self.assertAlmostEqual(room(0.8501, lat), 0.49)
        places = [p for p, lat in P.PLAN_ROOMS]
        self.assertEqual(places, sorted(set(places)))
        self.assertEqual([lat for p, lat in P.PLAN_ROOMS if not (0 <= lat <= 1 or lat == -1)], [])

    def test_kart_size(self):
        chars = [0, 4, 2, 6, 1, 5, 3, 4, 2]
        sizes = self.SIZES
        self.assertEqual([model.kart_size(k, 1, chars, sizes, 130) for k in range(9)],
                         [130, 90, 200, 60, 50, 150, 120, 90, 200])
        # two players: both human karts have "Du"
        self.assertEqual([model.kart_size(k, 2, chars, sizes, 70) for k in range(4)], [70, 70, 200, 60])
        # not counting (Pro Fahrer off, a time trial, a challenge): every kart 100 %
        self.assertEqual({model.kart_size(k, 1, chars, sizes, 130, counts=False) for k in range(9)}, {100})
        # a broken save
        self.assertEqual(model.kart_size(0, 1, chars, sizes, 220), 100)
        self.assertEqual(model.kart_size(1, 1, chars, [20] * CHARS, 100), 100)

    def test_steps(self):
        """Left / right on "Größe" and "Stärke": tens up to 200 %, then 25, the ends stop."""
        from mhk2patch.consts import SIZE_STEPS, STR_FOLLOW
        self.assertEqual(SIZE_STEPS[:4] + SIZE_STEPS[-9:], (25, 30, 40, 50, 200, 225, 250, 275, 300, 325, 350, 375, 400))
        for s in (50, 100, 150, 200, 300, 400):
            self.assertIn(s, SIZE_STEPS)
        self.assertEqual([model.size_step(v, 1) for v in (25, 100, 200, 375, 400)], [30, 110, 225, 400, 400])
        self.assertEqual([model.size_step(v, -1) for v in (25, 30, 100, 225)], [25, 25, 90, 200])
        self.assertEqual(model.size_step(25, -1, strength=True), STR_FOLLOW)
        self.assertEqual(model.size_step(STR_FOLLOW, 1, strength=True), 25)

    def test_grid(self):
        """The start grid: the game's 3 units a place up to 150 %, more for larger neighbours."""
        self.assertEqual(model.grid_ways([100] * 4), [0, 3, 6, 9])
        self.assertEqual(model.grid_ways([25, 150, 50, 200, 100]), [0, 3, 6, 9, 12.3])
        self.assertEqual(model.grid_ways([400] * 3), [0, 8.8, 17.6])
        self.assertAlmostEqual(model.grid_ways([400, 25, 400])[-1], 9.34)

    def test_finish_times(self):
        # the user's race of 2026-12-20 (Sumpf): 1.58 laps back, 210.05 s -> not 0.06 s behind
        t = model.finish_times([(3, 3.49, [70.0, 70.0, 70.05]), (1, 1.91, [100.0]), (1, 1.91, [101.0]), (1, 1.90, [99.0])])
        s = [sum(x) for x in t]
        self.assertAlmostEqual(s[1], 210.05 * 3 / 1.42, places=2)          # 7:24 at its mean pace
        self.assertEqual(t[1][0], 100.0)                                   # a finished lap stays
        self.assertEqual(s, sorted(s))
        self.assertEqual(len(set(s)), 4)
        # just behind: the distance at its pace; one that stands on the grid, behind the line
        near, stands = model.finish_times([(3, 3.02, [50, 50, 50]), (2, 3.0, [50.5, 50.5]), (0, -0.03, [])])[1:]
        self.assertAlmostEqual(sum(near), 150 + 0.02 * 150 / 2.98, places=3)
        self.assertAlmostEqual(sum(stands), 150 + 3 * 150, places=3)
        self.assertTrue(all(x > 0 for x in near + stands))
        # a missed start line (progress a lap ahead of its laps), a car that was through before
        t = model.finish_times([(3, 3.4, [40, 40, 40]), (3, 3.02, [50, 50, 50]), (1, 2.9, [50])])
        self.assertGreater(sum(t[2]), 150)

    def test_finish_order(self):
        # the user's race of 2026-12-20 (Burg): the player 14th with 02:59:94, the computer kart over
        # the line in the same frame 15th with 02:59:93
        order, t = model.finish_order([(True, [70.10, 51.21, 58.63]), (False, [70.40, 51.00, 58.53])])
        self.assertEqual(order, [0, 1])
        self.assertEqual(t[0], [70.10, 51.21, 58.63])                     # the player's time stays
        self.assertGreaterEqual(sum(t[1]), sum(t[0]))
        self.assertLess(sum(t[1]) - sum(t[0]), 0.005)                     # shown the same
        # a human kart behind faster times moves up: past the computer and the other player
        karts = [(False, [60, 60, 60.03]), (True, [60, 60, 60.02]), (False, [60, 60, 60.01]), (True, [60, 60, 60.0])]
        order, t = model.finish_order(karts)
        self.assertEqual(order, [3, 1, 0, 2])
        self.assertEqual(t[1], [60, 60, 60.02])
        self.assertEqual(t[3], [60, 60, 60.0])
        s = [sum(t[k]) for k in order]
        self.assertTrue(all(b > a - model.FINISH_SLACK for a, b in zip(s, s[1:])))
        # equal and right-way-round totals stay as they are
        karts = [(False, [50, 50, 50]), (True, [50, 50, 50]), (False, [50, 50, 50.01])]
        self.assertEqual(model.finish_order(karts), ([0, 1, 2], [list(x[1]) for x in karts]))

    def test_water_low(self):
        low = model.WATER_LOW
        self.assertEqual([model.water_low(level) for level in range(1, 9)], [0, low, 0, low, 0, low, 0, low])
        # the wheels of a kart of 200 % whose chassis rests on the deck (0.2 under it), 0.18 above
        # the plane: clear by more than the 0.05 a body digs into the road in a step at 60 FPS
        self.assertGreater(0.18 + low - 0.1 * 2, 0.05)

    def test_kart_scaled(self):
        car = {0x60: 20.0, 0x64: 0.625, 0x68: 0.2, 0x6C: 0.555, 0x90: 0.2, 0x94: 0.2, 0xE0: 0.542,
               0xE4: -0.1, 0x10C: 0.46, 0x13C: 6.0 / 1.3, 0x154: 1.4 * 1.3, 0x180: 0.5, 0x1F8: 0.0,
               0x200: -0.28, 0x184: 170.0, 0x110: 1.0, 0xA8: 20000.0, 0x1A8: 3.0, 0x1B0: 100.0}
        self.assertEqual(model.kart_scaled(100, car), car)
        self.assertEqual(model.kart_scaled(200, car, 200), model.kart_scaled(200, car))     # "wie Größe"
        for size in (50, 200):
            s = size / 100
            new = model.kart_scaled(size, car)
            for off in (0x60, 0x64, 0x6C, 0x90, 0xE0, 0xE4, 0x10C, 0x13C, 0x180):
                self.assertAlmostEqual(new[off], car[off] * s, places=5)
            # the ground clearance less the contact margin (0.01 at every size) grows with the kart
            clear = lambda c, k: 0.2 * k + 0.1 * k - c[0x68] - 0.01
            self.assertAlmostEqual(clear(new, s), clear(car, 1) * s, places=5)
            for off in (0x184, 0x110, 0x154, 0x200):                # steering, brakes, torque, display offset stay
                self.assertEqual(new[off], car[off])
            self.assertAlmostEqual(new[0xA8], car[0xA8] / s, places=1)   # springs per mass: sag x s
            self.assertAlmostEqual(new[0x1A8], car[0x1A8] * s * s, places=4)   # torques as the inertia
            self.assertAlmostEqual(new[0x1B0], car[0x1B0] * s * s, places=3)
        # every wheel offset (4 x 3 floats) and nothing past them (the brakes at +110h)
        wheels = next(n for off, n, _ in model.KSIZE_SCALED if off == 0xE0)
        self.assertEqual(0xE0 + 4 * wheels, 0x110)
        # the gearing: engine speed ~ v * diff ratio / radius and drive force ~ torque * diff ratio
        # per mass stay as at 100 %
        for size in (50, 200):
            new = model.kart_scaled(size, car)
            self.assertAlmostEqual(new[0x13C] / new[0x94], car[0x13C] / car[0x94], places=4)
            self.assertAlmostEqual(new[0x154] * new[0x13C] / new[0x60], car[0x154] * car[0x13C] / car[0x60], places=4)

    def test_kart_inertia_camera(self):
        self.assertEqual(model.kart_inertia(100, (1.0, 2.0, 3.0)), (1.0, 2.0, 3.0))
        for got, want in zip(model.kart_inertia(200, (1.0, 2.0, 3.0)), (4.0, 8.0, 12.0)):
            self.assertAlmostEqual(got, want)
        off, focus, far = model.kart_camera(200, (0.0, 0.5, -3.5), (0.0, 0.6, 0.0))
        self.assertEqual((off, focus), ((0.0, 1.0, -7.0), (0.0, 1.2, 0.0)))
        self.assertAlmostEqual(far, 2 * math.hypot(0.5, 3.5))
        self.assertEqual(model.kart_camera(100, (0.0, 0.5, -3.5), (0.0, 0.6, 0.0))[:2], ((0.0, 0.5, -3.5), (0.0, 0.6, 0.0)))
        off, focus, far = model.kart_camera(50, (0.0, 0.5, -3.5), (0.0, 0.6, 0.0))   # smaller: root of s
        self.assertEqual(off, (0.0, 0.5 * 0.71, -3.5 * 0.71))
        self.assertAlmostEqual(far, 0.71 * math.hypot(0.5, 3.5), places=5)
        self.assertAlmostEqual(model.kart_camera(70, (0.0, 0.0, -1.0), (0.0, 0.0, 0.0))[2], 0.84)

    def test_upright_roll(self):
        ahead, side = (1.0, 0.0, 0.0), (0.0, 0.6, 0.8)
        self.assertEqual(model.upright_roll(50, 6.25, ahead, side), (0, 0, 0))
        for got, want in zip(model.upright_roll(25, 6.25, ahead, side), (-7 * 6.25 * 0.8, 0, 0)):  # as the game's own, -up.z
            self.assertAlmostEqual(got, want)
        self.assertEqual(model.upright_roll(25, 6.25, ahead, (-0.6, 0.8, 0.0))[0], 0)               # nose up: nothing

    def test_contact_deep(self):
        self.assertFalse(model.contact_deep(200, 5))
        for size in (225, 300, 400):
            deck = 0.23 * size / 100                                # the middle over the road, the springs pressed in
            self.assertTrue(model.contact_deep(size, deck + 0.18 + model.WATER_LOW))    # the plane under the bridge of Sumpf
            self.assertFalse(model.contact_deep(size, 0.285 * size / 100))              # standing on it
            self.assertTrue(model.contact_deep(size, deck + 0.19 + model.WATER_LOW))    # the water at the ramp of Bergwerk

    def test_kart_camera_back(self):
        self.assertEqual(model.kart_camera_back(100), (0.6, 4.0, 0.5))             # as in the game
        ball, speed, near = model.kart_camera_back(50)
        self.assertAlmostEqual(ball, 0.6 * 0.71)
        self.assertEqual((speed, near), (4.0, 0.5))
        self.assertEqual(model.kart_camera_back(200), (0.6, 8.0, 1.0))
        self.assertEqual(model.kart_camera_back(400), (0.6, 16.0, 2.0))
        for size in (50, 60, 70, 85, 100, 150, 200):    # over flat road the ball stays clear of it
            s = size / 100.0
            height = 0.285 * s + model.kart_camera(size, (0.0, 0.5, -3.5), (0.0, 0.6, 0.0))[1][1]
            self.assertGreater(height, 1.3 * model.kart_camera_back(size)[0])

    def test_kart_reach_obst(self):
        self.assertEqual(model.kart_reach(100, 1.6), 1.6)
        self.assertAlmostEqual(model.kart_reach(50, 1.0), 0.7)
        self.assertAlmostEqual(model.kart_reach(200, 2.0), 2.6)
        for drop, reach in ((2.0, 1.0), (3.0, 2.0), (3.0, 1.6), (3.0, 1.3)):
            self.assertLess(model.kart_reach(200, reach), drop)     # not hit by its own item
        self.assertEqual(model.kart_obst(100, 0.5, 0.01, 0.35, 0.3), (0.5, 0.01, 0.35, 0.3))
        start, length, left, width = model.kart_obst(200, 0.5, 0.01, 0.35, 0.3)
        self.assertAlmostEqual(start + length / 2, 0.5 + 0.01 / 2)        # the same middle
        self.assertAlmostEqual(left + width / 2, 0.35 + 0.3 / 2)
        self.assertAlmostEqual(length, 0.02)
        self.assertAlmostEqual(width, 0.6)
        start, length, left, width = model.kart_obst(50, 0.5, 0.01, 0.35, 0.3)
        self.assertAlmostEqual(left + width / 2, 0.5)
        self.assertAlmostEqual(width, 0.15)

    def test_kart_steer(self):
        for angle in (-80.0, -3.0, 0.0, 1.5, 40.0, 80.0):
            stock = math.tan(math.radians(angle))
            self.assertEqual(model.kart_steer(100, angle), stock)
            for size in (50, 70, 150, 200):
                # the curvature, tangent / wheelbase, as at 100 % at every angle
                self.assertAlmostEqual(model.kart_steer(size, angle) / (size / 100), stock, places=9)

    def test_custom(self):
        std = [100] * (CHARS + 1)
        self.assertFalse(model.opp_custom(perchar=1, sizes=std))
        self.assertTrue(model.opp_custom(perchar=1, sizes=[100] * CHARS + [120]))       # "Du"
        self.assertTrue(model.opp_custom(perchar=1, sizes=[100, 50] + [100] * (CHARS - 1)))
        self.assertTrue(model.opp_custom(perchar=1, sizes=[200] * (CHARS + 1)))
        self.assertFalse(model.opp_custom(perchar=0, sizes=[200] * (CHARS + 1)))        # "Pro Fahrer" off: no sizes
        self.assertTrue(model.opp_custom(perchar=0, size=50))                           # ... but the row "Größe"
        self.assertFalse(model.opp_custom(perchar=1, size=50))                          # hidden

    def test_size_all(self):
        from mhk2patch import consts as K
        for pct in K.SIZE_STEPS:
            self.assertEqual(model.size_all(K.size_code(pct)), pct)
            for off in ({"perchar": 1}, {"opened": False}, {"marked": False}):
                self.assertEqual(model.size_all(K.size_code(pct), **off), 100)
        self.assertEqual([model.size_all(v) for v in (0, -1, 24, 209, 0x7FFFFFFF)], [100] * 5)     # a broken save
        self.assertEqual(K.row_offset(K.ROW_SIZE_ALL), K.SIZE_ALL_VALUE)
        self.assertEqual((K.SIZE_ALL_VALUE, K.SIZE_ALL_MARK), (0x2C00, 0x2C04))         # in the save files of the players


if __name__ == "__main__":
    unittest.main()
