"""Computer karts per character (issue #41): the row "Pro Figur" of "Gegner", the page "Figuren",
where their values sit in GameParameters, and which kart drives improved."""
import unittest

import helpers  # noqa: F401  (puts tools/ on the path)
from mhk2patch import model
from mhk2patch.consts import (CHAR_SMART_VALUES, CHAR_TEMPO_VALUES, CHARS, CHARS_BASE, CHARS_END, CHARS_MARK,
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
        self.assertEqual(ROW_LAST, ROW_CHAR_SMART + 2 * CHARS - 1)     # "An" behind "Verbessert"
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
        self.assertEqual(ROW_LAST, ROW_CHAR_ON + CHARS - 1)
        for c in range(CHARS):
            self.assertEqual(row_offset(ROW_CHAR_ON + c), CHAR_ON_VALUES + 4 * c)
        self.assertEqual(CHAR_ON_VALUES, CHAR_SMART_VALUES + 4 * CHARS)   # the old values stay where they were
        self.assertLessEqual(CHARS_END, CHARS_ON_MARK)
        self.assertEqual(ON_ROW, (0, 1, 1, 1))                            # on by default
        self.assertEqual(CHARS_ITEM_ROWS[:CHARS], tuple(range(ROW_CHAR_ON, ROW_CHAR_ON + CHARS)))
        self.assertEqual(CHARS_ITEM_ROWS[CHARS:2 * CHARS], tuple(range(ROW_CHAR_TEMPO, ROW_CHAR_TEMPO + CHARS)))
        self.assertEqual(TUNE_LIMIT_ITEM["chars"], 3 * CHARS + 1)
        self.assertEqual(TXT_INFO[ROW_CHAR_ON - 1:], (TXT_CHAR_ON_INFO,) * CHARS)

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
