"""The walkthrough: where a save starts, which step is open, what opens the next one (model.tour_*), the
short tuning page, the texts."""
import re
import unittest

import helpers  # noqa: F401 - puts tools on sys.path
import mhk2patch.consts as K
from mhk2patch.model import (challenge_presets_out, challenge_roll_offers, challenge_stage, challenge_two_levels, tour_convert, tour_convert2, tour_faster, tour_goal, tour_keeps_values, tour_open, tour_start, tour_win,
                             tour_win_tune, tour_win_vars)
from mhk2patch.texts import TEXTS, text_overrides


class Tour(unittest.TestCase):
    def test_start_of_an_old_save(self):
        self.assertEqual(tour_start(0, 0), (0, 0))
        self.assertEqual(tour_start(2, 0b11), (1, 0))                  # championships won before: "Gegner" is open
        self.assertEqual(tour_start(5, 0x3F), (K.TOUR_STEPS, K.TOUR_DONE_START))
        step, done = tour_start(5, 0x3F)
        self.assertTrue(all(tour_open(n, step, done, 5) for n in range(1, K.TOUR_PAGES + 1)))
        self.assertFalse(any(tour_open(n, step, done, 5) for n in K.CH_STAGES))     # the challenges go by their medals
        self.assertEqual(tour_start(4, 0x20), (0, 0))                  # bit 5 comes from the tuning values

    def test_open(self):
        for step in range(K.TOUR_STEPS + 1):
            self.assertEqual([n for n in range(1, K.TOUR_STEPS + 1) if tour_open(n, step, 0, 0)],
                             list(range(1, step + 1)))
        self.assertFalse(tour_open(K.TOUR_TUNE, 6, K.TOUR_DONE_ALL, 4))      # the class follows the level only
        self.assertTrue(tour_open(K.TOUR_TUNE, 0, 0, 5))
        self.assertFalse(tour_open(K.TOUR_TUNE_ALL, 6, 0, 5))
        self.assertTrue(tour_open(K.TOUR_TUNE_ALL, 0, 1 << K.TOUR_TUNE_ALL, 5))
        self.assertTrue(all(tour_open(n, 0, 0, 0, free=True) for n in range(1, K.TOUR_PAGES + 1)))
        # the tuning class's middle step: a save of 1.14-pre98 to pre106 with the whole page has no bit of it
        self.assertTrue(tour_open(K.TOUR_TUNE_MORE, 0, 1 << K.TOUR_TUNE_ALL, 5))
        self.assertTrue(tour_open(K.TOUR_TUNE_MORE, 0, 1 << K.TOUR_TUNE_MORE, 5))
        self.assertFalse(tour_open(K.TOUR_TUNE_ALL, 6, 1 << K.TOUR_TUNE_MORE, 5))
        self.assertFalse(tour_open(K.TOUR_TUNE_MORE, 6, 0, 5))

    def test_win(self):
        self.assertEqual(tour_win(0, False), 1)                        # the first win needs no change
        for step in range(1, K.TOUR_STEPS):
            self.assertEqual((tour_win(step, False), tour_win(step, True)), (step, step + 1))
        self.assertEqual(tour_win(K.TOUR_STEPS, True), K.TOUR_STEPS)

    def test_win_in_the_tuning_class(self):
        more, whole = 1 << K.TOUR_TUNE_MORE, 1 << K.TOUR_TUNE_ALL
        self.assertEqual((tour_win_tune(0, False), tour_win_tune(0, True)), (0, more))
        self.assertEqual((tour_win_tune(more, True), tour_win_tune(more, False)), (more, more | whole))
        self.assertEqual((tour_win_tune(whole, True), tour_win_tune(whole, False)), (whole, whole))

    def test_values_of_the_middle_step(self):
        for _, p in K.TUNE_PRESETS:
            self.assertTrue(tour_keeps_values(p))
            self.assertTrue(tour_keeps_values((50, 1000) + tuple(p[2:])))
            self.assertFalse(tour_keeps_values(tuple(p[:7]) + (p[7] + 1,)))
        self.assertEqual(TEXTS["de"]["rows"][:K.TOUR_EDIT_ROWS], ("Übersetzung", "Motorkraft"))

    def test_middle_step_layout(self):
        xs = sorted(x + K.TOUR_PICK_SHIFT for x in K.PICK_X[1:])
        self.assertEqual(xs, [-190.0, 0.0, 190.0])
        last = K.EDIT_Y0_SHORT + K.EDIT_Y_STEP_SHORT * (K.TOUR_EDIT_ROWS - 1)
        self.assertGreaterEqual(K.TUNE_Y_LIMIT["kart"] - (last + 30), 20)

    def test_edit_buttons(self):
        own, builtin = [b[1] for b in K.EDIT_BUTTONS], [b[2] for b in K.EDIT_BUTTONS if b[2]]
        self.assertEqual(len(own), 5)
        self.assertEqual({y for _, y in own}, {K.EDIT_Y_UPPER, K.EDIT_Y_LOWER})
        # a built-in preset: Kopie speichern and Zurück as the two buttons of a tab, Zurücksetzen in the middle below (user, 2026-12-23)
        self.assertEqual(builtin, [(-K.TAB_X_ALL, K.EDIT_Y_UPPER), (0.0, K.EDIT_Y_LOWER), (K.TAB_X_ALL, K.EDIT_Y_UPPER)])

    def test_reset_buttons(self):
        # an edit page goes back to the preset, a tab to the game (user, 2026-12-23): two words
        for lang, edit, tab in (("de", "Zurücksetzen", "Standardwerte"), ("en", "Reset", "Defaults")):
            self.assertEqual((TEXTS[lang]["edit_buttons"][3], TEXTS[lang]["erw_std"]), (edit, tab))

    def test_first_order_of_the_steps(self):
        # what each step of 1.14-pre98 to pre105 had opened, and what it has now
        O, K_, I, C, P, E = "opponents", "karts", "items", "characters", "per item", "everything"
        new = {K.TOUR_OPP: {O}, K.TOUR_KARTS: {K_}, K.TOUR_CHARS: {C}, K.TOUR_ITEMS: {I, "edit characters"}, K.TOUR_PERITEM: {P},
               K.TOUR_EVERYTHING: {E}}
        old = {1: {O}, 2: {K_}, 3: {I}, 4: {C}, 5: {P, "edit characters"}, 6: {E}}
        for step in range(7):
            now, pend = tour_convert(step, 0)
            self.assertLessEqual(set().union(*(old[n] for n in range(1, step + 1))),
                                 set().union(*(new[n] for n in range(1, now + 1))), step)
            self.assertEqual((now, pend), (4, 1 << K.TOUR_CHARS) if step == 3 else (step, 0))
        self.assertEqual(tour_convert(3, 1 << 3), (4, 1 << K.TOUR_ITEMS | 1 << K.TOUR_CHARS))
        self.assertEqual(tour_convert(4, 1 << 4 | 1 << 9), (4, 1 << K.TOUR_CHARS | 1 << 9))
        self.assertEqual(tour_convert(5, 1 << 5 | 1 << 7), (5, 1 << 5 | 1 << 7))

    def test_faster(self):
        self.assertEqual([tour_faster(K.OPP_STANDARD, c) for c in range(6)], [False] * 6)
        self.assertEqual([tour_faster(50, c) for c in range(6)], [True] * 3 + [False] * 3)
        self.assertEqual([tour_faster(105, c) for c in range(6)], [True] * 6)
        self.assertFalse(tour_faster(-10, 0))

    def test_goal(self):
        self.assertEqual(tour_goal(0, 0, 0, 1), K.TXT_TOUR_GOAL0)
        self.assertEqual(tour_goal(3, 0, 5, 5), K.TXT_TOUR_GOAL_TUNE)
        self.assertEqual(tour_goal(3, 1 << K.TOUR_TUNE_MORE, 5, 5), K.TXT_TOUR_GOAL_TUNE + 1)
        self.assertEqual(tour_goal(3, 1 << K.TOUR_TUNE_ALL, 5, 5), K.TXT_TOUR_GOAL0 + 3)
        self.assertEqual(tour_goal(3, 0, 5, 4), K.TXT_TOUR_GOAL0 + 3)
        self.assertEqual(tour_goal(K.TOUR_STEPS, 0, 4, 2), K.TXT_TOUR_GOAL_VARS)
        self.assertEqual(tour_goal(K.TOUR_STEPS, 1 << K.TOUR_VARS, 4, 2), K.TXT_TUNING_HIDDEN)
        self.assertEqual(tour_goal(0, 0, 0, 1, free=True), K.TXT_TUNING_HIDDEN)

    def test_variants(self):
        bit = 1 << K.TOUR_VARS
        self.assertEqual(K.TOUR_DONE_ALL & (K.TOUR_DONE_OLD | bit), K.TOUR_DONE_OLD | bit)
        for step in range(K.TOUR_STEPS + 1):                            # own values with "Pro Item", all steps open
            for peritem in (False, True):
                for preset in (K.ITEMS_CHANGED, 1, 2, K.LIST_OWN0, K.LIST_OWN0 + 7):
                    opens = step == K.TOUR_STEPS and peritem and (preset == K.ITEMS_CHANGED or preset >= K.LIST_OWN0)
                    self.assertEqual(tour_win_vars(step, 0, peritem, preset), bit if opens else 0)
        self.assertFalse(tour_open(K.TOUR_VARS, K.TOUR_STEPS, K.TOUR_DONE_OLD, 5))
        self.assertTrue(tour_open(K.TOUR_VARS, K.TOUR_STEPS, bit, 0))
        self.assertTrue(tour_open(K.TOUR_VARS, 0, 0, 0, free=True))
        # a save from before: one with everything open has the variants too, any other goes on where it was
        self.assertEqual(tour_convert2(K.TOUR_STEPS, K.TOUR_DONE_OLD, 0), (K.TOUR_DONE_OLD | bit, bit))
        for step, done in ((K.TOUR_STEPS, 0), (3, K.TOUR_DONE_OLD), (0, 0)):
            self.assertEqual(tour_convert2(step, done, 4), (done, 4))

    def test_page_number_is_free(self):
        pages = {n: v for n, v in vars(K).items() if n.startswith("PAGE_") and isinstance(v, int) and v < 0x100}
        self.assertEqual([n for n, v in pages.items() if v == K.PAGE_TOUR], ["PAGE_TOUR"])
        self.assertEqual([n for n, v in pages.items() if v == K.PAGE_VARS], ["PAGE_VARS"])

    def test_short_tuning_page(self):
        self.assertEqual([TEXTS["de"]["presets"][p] for p in K.TOUR_PRESETS],
                         ["300 cc", "Rakete", "Glatteis", "Mondfahrt", "Schnecke"])
        ys = K.tour_pick_ys()
        shown = [k for k, y in enumerate(ys) if y]
        self.assertEqual(len(shown), len(K.TOUR_PRESETS))
        self.assertGreaterEqual(K.PICK_Y_VALUES - max(ys) - 25, 20)    # clear of the sentence
        nav, n = K.tour_nav(), K.PICK_NAV_N
        self.assertEqual(len(nav), 4 * n)
        usable = set(shown) | {K.PICK_ITEM_RANDOM, K.PICK_ITEM_NEXT, K.PICK_ITEM_BACK}
        for item in usable:
            for way in range(4):
                self.assertIn(nav[way * n + item], usable | {K.PICK_LAST_ITEM})
        # every preset is reached with "down" from the first one
        at, seen = min(shown, key=lambda k: ys[k]), []
        while at in shown:
            seen.append(at)
            at = nav[n + at]
        self.assertEqual((sorted(seen), at), (shown, K.PICK_ITEM_NEXT))

    def test_texts(self):
        for lang in TEXTS:
            t = dict(text_overrides(lang))
            for k in range(K.TXT_TOUR_TITLE0, K.TXT_ERW_V_BOX + 1):
                self.assertIn(k, t, (lang, k))
                self.assertNotIn(";", t[k], (lang, k))                  # a text file splits at ";"
                self.assertNotIn("*", t[k], (lang, k))
            for k in range(K.TOUR_PAGES):
                lines = re.sub("<(?!br)[^>]*>", "", t[K.TXT_TOUR_TEXT0 + k]).split("<br>")
                self.assertLessEqual(len(lines), 12, (lang, k))
                self.assertLessEqual(max(map(len, lines)), 62, (lang, k, max(lines, key=len)))

    def test_hidden_achievements(self):
        self.assertEqual(set(K.ACH_NEED), {*K.ACH_TUNING, *K.ACH_CHALLENGES})
        self.assertTrue(all(1 <= n <= K.CH_STAGES[-1] for n in K.ACH_NEED.values()))

    def test_challenges(self):
        self.assertEqual([n for n in range(6) if tour_open(K.TOUR_CH, 0, 0, n)], [3, 4, 5])      # championship 2 of 150 cc; no tuning class
        self.assertTrue(tour_open(K.TOUR_CH, 0, 1 << K.TOUR_CH, 0))
        self.assertTrue(tour_open(K.TOUR_CH, 0, 0, 0, free=True))
        self.assertEqual([challenge_stage(range(n)) for n in (1, 8, 9, 16, 17, 25, 33, 41, 48)], [0, 0, 1, 1, 2, 3, 4, 5, 5])
        self.assertEqual(challenge_stage((0, 32)), 4)                   # a later group is open: those before it too
        self.assertEqual(challenge_stage((0,), 1 << K.TOUR_CH_RANDOM), 3)
        self.assertEqual(challenge_stage((0,), 0, True), 5)
        for stage in range(6):
            levels = range(8 * stage + 1)
            self.assertEqual([n for n in K.CH_STAGES if tour_open(n, 0, 0, 3, levels=levels)], list(K.CH_STAGES[:stage]))
        # an old save's mark opens every step of the settings, none of the challenges
        self.assertEqual([n for n in range(1, 19) if K.TOUR_DONE_START >> n & 1], [7, 8, 9, 10, 11, 12])
        self.assertEqual([n for n in range(1, 19) if K.TOUR_DONE_ALL >> n & 1], list(range(7, 19)))

    def test_two_players(self):
        self.assertEqual([challenge_two_levels(s) for s in range(6)], [16, 24, 32, 40, 48, K.LV_ALL])
        names = [k for k in range(K.CH_N_NAMED) if not challenge_presets_out(0) >> k & 1]
        self.assertEqual(sorted(TEXTS["de"]["presets"][k] for k in names),
                         sorted([TEXTS["de"]["presets"][k] for k in K.TOUR_PRESETS] + ["50 cc", "100 cc", "150 cc", "200 cc", "250 cc"]))
        self.assertEqual([k for k in range(32) if challenge_presets_out(1) >> k & 1 and k < K.CH_N_NAMED], [k for k in range(K.CH_N_NAMED) if TEXTS["de"]["presets"][k:k + 1] == ("Maximale Energie",)])
        self.assertTrue(challenge_presets_out(2) >> K.CH_LIM_MIX & 1)
        self.assertEqual(challenge_presets_out(3), 0)
        for track in range(8):
            for state in range(1, 200, 7):
                first = challenge_roll_offers(track, 0, state, 0)
                self.assertEqual(len(set(first)), 3)
                self.assertTrue(set(first) <= set(names), (track, state, first))
                self.assertEqual(challenge_roll_offers(track, 2, state, 3), challenge_roll_offers(track, 2, state))

    def test_challenge_texts(self):
        for lang in TEXTS:
            t = dict(text_overrides(lang))
            for k in range(K.TXT_CHU_TAB0, K.TXT_CHU_WON0 + 5):
                self.assertIn(k, t, (lang, k))
                self.assertNotIn(";", t[k])
                self.assertEqual(t[k].count("%"), 2 if k >= K.TXT_CHU_WON0 else 0, (lang, t[k]))
            for k in range(3):                                          # a locked tab: the look of a grey button, so that tab_place counts it
                self.assertTrue(t[K.TXT_CHU_TAB0 + k].startswith("<color %s>" % K.BUTTON_GREY))


if __name__ == "__main__":
    unittest.main()
