"""The patch's texts (the language files), the preset names, the tuning page's navigation table and the
trophy page's layout."""
import re
import unittest

import helpers  # noqa: F401 - puts tools on sys.path
import mhk2patch.consts as K
from mhk2patch import kana
from mhk2patch.lang import ENCODINGS
from mhk2patch.consts import PICK_LAST_ITEM, PICK_NAV_N, TUNE_PRESETS, hsv_key, hsv_parts, pick_nav, preset_text_id
from mhk2patch.consts import TROPHY_MSG_LINE, TROPHY_N, TROPHY_Y_BACK, TROPHY_Y_BACK_MAX, TROPHY_Y_MSG
from mhk2patch.consts import RES_CLASS_FRAME, RES_CLASS_RIGHT, TXT_RES_CLASS, TXT_RES_CUSTOM, TXT_RES_CUSTOM2, TXT_RES_TUNE
from mhk2patch.model import trophy_layout, trophy_step
from mhk2patch.text_check import in_game
from mhk2patch.texts import TEXTS, text_overrides


# The scaled texts that the menu never selects, so they need no <marker> tags (test_scaled_markers):
# a constant of consts/ (an id or several), (constant, n) for n ids from it on, or a range of ids.
NOT_SELECTABLE = {
    "titles, headings and names beside the items": [
        ("TXT_PICK_HEAD0", 4), ("TXT_EDIT_CAPTION0", 2), "TXT_EDIT_CHANGED", "TXT_EDIT_CHANGED_SMALL", "TXT_EDIT_TITLE_SMALL",
        "TXT_CHARS_HEADS", ("TXT_CHARS_NAME", 2),
        ("TXT_FIGL_HEAD0", 4), ("TXT_ITML_HEAD0", 4), ("TXT_ITEMD_HEAD0", 3), "TXT_ITEMD_NAME_FMT", "TXT_VERSION", ("TXT_SHOT_HINT", 3), "TXT_HS_DRIVER",
        "TXT_VARS_HEAD", "TXT_VNAME_INFO", ("TXT_VARS_COL0", K.VARS_HEADS_TXT),
        ("TXT_TV_NAME", 2), "TXT_TV_INFO", "TXT_PICK_NONE", "TXT_OWN_EMPTY", "TXT_CHL_EMPTY", "TXT_CHL_COUNT", "TXT_CHL_CELL", "TXT_LV_PAGER_ONE",
        ("TXT_TP_POINTS", 6), ("TXT_TP_TIME", 4), "TXT_TP_TIME_WIN", "TXT_TP_CONF_INFO", ("TXT_TP_HUD_BEAT", 2), "TXT_TP_HUD_LAST", "TXT_RACE_AGAIN", "TXT_RACE_DONE", "TXT_RACE_OFF", range(1315, 1317), range(1315 + K.TXT_CH_NEXT_DAY, 1317 + K.TXT_CH_NEXT_DAY), range(1306 + K.TXT_CH_NEXT_DAY, 1307 + K.TXT_CH_NEXT_DAY), range(1345, 1346), ("TXT_TP_R_LEFT", 3), "TXT_TP_R_NEW_TRAPS", ("TXT_TP_R_TIE", 2), "TXT_TP_P_HEAD", "TXT_TP_LEVEL"],
    "explanations and lines of values": [
        "TXT_INFO", "TXT_HINT", ("TXT_FIGL_INFO0", K.FIGL_N + 1), ("TXT_ITML_INFO0", K.ITML_N + 1), "TXT_ITEMD_LINE",
        "TXT_ITEMD_LINE2", "TXT_VARS_LINE", "TXT_VARS_INFO_DEL", "TXT_VARS_INFO_NEW", "TXT_VARS_INFO_SHARE", "TXT_VARS_INFO_NUM", ("TXT_VARS_LOOK0", len(K.VAR_LOOKS)),
        "TXT_ITEMD_TIME_INFO", "TXT_SIZE_DU_INFO", "TXT_OWN_VALUES", "TXT_LIMIT", "TXT_LIMIT_LOW",
        "TXT_LIMIT_OVER", "TXT_TOP", "TXT_CHAMP_OPP_VALUES", "TXT_CHAMP_OPP_SMALL", "TXT_EDIT_FULL", "TXT_ERW_CONF_INFO",
        ("TXT_CONF_RESET_INFO0", 2),
        ("TXT_TOUR_TEXT0", K.TOUR_PAGES), ("TXT_TOUR_GOAL0", K.TOUR_STEPS + 3), ("TXT_TOUR_PICK0", len(K.TOUR_PRESETS)),
        "TXT_ERW_ROW_LABEL", "TXT_TRAP_HUD", ("TXT_TRAP_LABEL", 2), ("TXT_TR_FIXED", 3), ("TXT_TP_SUM", 4), ("TXT_TRAPS_SET", 2), ("TXT_CH_R_WON", 2), ("TXT_CH_R_TIME_MEDAL", 3), ("TXT_CH_R_STARS", 3), "TXT_TP_R_LOST", ("TXT_TP_FIN_WON", 3), "TXT_TP_ASK"],
    "challenges: the draw, the best time, the medals": [
        ("TXT_CH_ROW2", K.CH_ROWS), "TXT_CH_P_MEDALS",
        "TXT_CH_DRAW", "TXT_CH_TOP_TWO", "TXT_CH_DRAW_SEED", "TXT_CH_DRAW_DATE", "TXT_CH_BEST", "TXT_CH_BEST_NONE", "TXT_CH_BEST_ANY",
        "TXT_CH_BEST_ANY_NONE", "TXT_CH_KNOWN", "TXT_CONF_CHL_ALL", "TXT_CH_KNOWN_NONE", "TXT_CH_MEDALS", "TXT_LV_STATUS",
        "TXT_LV_WHY", "TXT_CHU_OFF", ("TXT_CHU_WHY0", 5), ("TXT_CHU_NEW0", 5), ("TXT_CHU_WON0", 5), range(K.TXT_CH_R_GOLD, K.TXT_CH_R_NONE + 1), "TXT_CH_R_NEW_HEAD",
        "TXT_CHL_DAY", "TXT_CH_R_TIME", ("TXT_CH_R_TIME_NEW", 2), ("TXT_CH_R_NAME", 4), ("TXT_CH_R_MEDAL", 3), ("TXT_CH_R_LACK", 3)],
    "stats and achievements": [
        "TXT_ST_L1", "TXT_ST_L2", "TXT_ST_L3", "TXT_ST_N1", "TXT_ST_N2", "TXT_ST_N3", "TXT_ACH_DONE", "TXT_ACH_DESCF",
        ("TXT_ACH_PROG0", 4), "TXT_ACH_PRESETS"],
    "the race's display and messages, the results": [
        "TXT_CH_LEFT", range(K.TXT_CH_START[1], K.TXT_CH_START[1] + 1), range(K.TXT_HUD_LAPS + 1, K.TXT_HUD_LAPS + 3), range(K.TXT_HUD_LAPS + 4, K.TXT_HUD_LAPS + 6), "TXT_LAPS_LINE_SMALL", "TXT_LAPS_ALL_SMALL", "TXT_SPEED", "TXT_ST_POPUP", ("TXT_CH_FIN_GOLD", 3), ("TXT_CH_HUD_MEDAL", 3), ("TXT_DR_HUD", K.CHARS), ("TXT_FINISH_PLACE", K.KARTS_MAX - 7),
        "TXT_KART_PLACE", "TXT_RS_TT", "TXT_RS_RACE"],
    "lines on the pause page": [
        "TXT_PAUSE_CLASS", "TXT_PAUSE_PRESET", "TXT_PAUSE_PHYS", "TXT_PAUSE_TOP", "TXT_PAUSE_LINES", "TXT_PAUSE_LINES_SMALL", "TXT_ERW_ROW_HINT", "TXT_ERW_ROW_GAP", "TXT_TAB_KEYS", range(K.TXT_HOT0 + 1, K.TXT_HOT0 + 8),
        "TXT_CH_P_NAME", "TXT_CH_P_DAILY", "TXT_CH_P_SEED", "TXT_CH_P_BEST", "TXT_CH_P_BEST_NONE", "TXT_CH_VALUES", "TXT_CH_TOP"],
}


class TabLook(unittest.TestCase):
    def test_rows(self):
        # every page with tabs once; only Rennmodus has the lines below, both as wide as the tabs
        self.assertEqual(sorted(row[0] for row in K.TAB_LOOK), sorted([K.PAGE_MODE, *K.TAB_ITEM0, K.PAGE_CH, K.PAGE_LV, K.PAGE_WK, K.PAGE_CHL]))
        for page, _, count, _, line, top, bottom, gap, line2 in K.TAB_LOOK:
            self.assertEqual((line, line2), (K.MODE_Y_LINE_TABS, K.MODE_Y_LINE_BACK) if page == K.PAGE_MODE else (0, 0))
            self.assertEqual(count, 2 if page == K.PAGE_MODE else 4)
            self.assertLess(top, bottom)
            self.assertGreaterEqual(gap, 65)              # a » and the upright line with its clear space on each side


def not_selectable():
    ids = set()
    for names in NOT_SELECTABLE.values():
        for name in names:
            name, n = name if isinstance(name, tuple) else (name, 1)
            v = getattr(K, name) if isinstance(name, str) else tuple(name)
            ids.update(v.values() if isinstance(v, dict) else v if isinstance(v, (tuple, list)) else range(v, v + n))
    return ids


def markers_fit(text):
    """The text's one <scale> holds both <marker> tags and all the text a player sees. In front of it
    only a name with its colon may stand, which tune_cut_value drops. A smaller name in the middle of its row
    (<valign center>) has a space on each side that gives the row its height."""
    if text.startswith("<valign center>"):
        text = re.sub("<scale [^>]*> </scale>", " ", text[len("<valign center>"):]).strip()
    if text.endswith("]<scale 0.01><marker><marker></scale></scale>") or text.endswith("]</color><scale 0.01><marker><marker></scale></scale>"):
        return "[" in text                                   # an arrow item with its own arrows, always there: the menu's are as small as nothing
    if K.CHL_ROW_FILL in text:                               # a row of a challenge list: letters that nobody sees, a colour tag on each side (%s)
        text = text.replace(K.CHL_ROW_FILL, "").replace("%s<marker>", "<marker>").replace("<marker>%s", "<marker>")
    m = re.fullmatch(r"(?:[^<>:]+: )?((?:<[^>]*>)*)<scale [^>]*>(.*)</scale>((?:</[^>]*>)*)", text)
    return bool(m) and "scale" not in m[2] and m[2].count("<marker>") == text.count("<marker>") == 2 \
        and not re.sub("<[^>]*>", "", m[2].split("<marker>")[0] + m[2].split("<marker>")[2])


class Texts(unittest.TestCase):
    def test_no_key_twice(self):
        """A second text of the same name in texts.py would quietly take the place of the first."""
        import ast
        from mhk2patch import texts
        with open(texts.__file__, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Dict):
                names = [k.value for k in node.keys if isinstance(k, ast.Constant)]
                self.assertEqual(sorted({n for n in names if names.count(n) > 1}, key=str), [], "line %d" % node.lineno)

    def test_same_ids_in_every_language(self):
        ids = {lang: [i for i, _ in text_overrides(lang, "1.13")] for lang in TEXTS}
        for lang, lang_ids in ids.items():
            self.assertEqual(lang_ids, ids["de"], lang)

    def test_no_id_twice(self):
        ids = [i for i, _ in text_overrides("de", "1.13")]
        twice = sorted({i for i in ids if ids.count(i) > 1})
        self.assertEqual(twice, [])

    def test_lines_fit_the_csv(self):
        for lang in TEXTS:
            for i, text in text_overrides(lang, "1.13"):
                self.assertNotIn("\n", text, (lang, i))
                self.assertNotIn(";", text, (lang, i))      # the text would end there
                kana.pack(text) if lang in ENCODINGS else text.encode("cp1252")       # the game reads cp1252, or kana

    def test_tags_balanced(self):
        for lang in TEXTS:
            for i, text in text_overrides(lang, "1.13"):
                for tag in ("color", "scale", "font"):
                    self.assertEqual(len(re.findall("<%s[ >]" % tag, text)), text.count("</%s>" % tag),
                                     (lang, i, tag, text))
                self.assertEqual(text.count("<marker>") % 2, 0, (lang, i, text))

    def test_scaled_markers(self):
        # the menu writes the arrows of the selected item in place of the <marker> tags; without the
        # tags they stand outside the text, at full size (fn 0x411300: buttons and arrow items)
        labels = not_selectable()
        old = set(labels)                                # (a text can need a smaller size in some languages only)
        for lang in TEXTS:
            texts = dict(text_overrides(lang, "1.13"))
            scaled = {i for i, text in texts.items() if "<scale" in text}
            wrong = sorted(i for i in scaled - labels if not markers_fit(texts[i]))
            self.assertFalse(wrong, "\n%s: scaled texts without <marker> tags around the text:\n%s\n"
                             "Can the player select it (a button or an arrow item)? Write "
                             "<scale 0.7><marker> text <marker></scale>.\nIs it never selected (a label, an explanation, "
                             "the race, the pause)? Add its id to NOT_SELECTABLE."
                             % (lang, "\n".join("  %d  %s" % (i, texts[i]) for i in wrong)))
            old -= {i for i in scaled if "<marker>" not in texts[i]}
        self.assertFalse(sorted(old), "ids in NOT_SELECTABLE that are no scaled text without <marker> tags in any language")

    def test_result_class_line_fits(self):
        # res_class: the formats take one or two %s, and the longest line (an own slot's name of
        # 15 characters or the longest preset name, two lines of "Gegner") fits its buffer of 80h
        for lang, t in TEXTS.items():
            texts = dict(text_overrides(lang, "1.13"))
            cls, tune, custom, custom2 = (texts[i] for i in (TXT_RES_CLASS, TXT_RES_TUNE, TXT_RES_CUSTOM, TXT_RES_CUSTOM2))
            self.assertEqual([s.count("%s") for s in (cls, tune, custom, custom2)], [1, 2, 1, 1], lang)
            self.assertIn("<br>", custom2)
            names = list(t["presets"]) + ["W" * 15, t["pick_changed"]]
            longest = max(len(in_game(cls % (custom2 % (tune % (t["tuning"], n))))) for n in names)
            self.assertLess(longest, RES_CLASS_FRAME // 2, lang)
        self.assertLess(RES_CLASS_RIGHT, 800)          # the label's x (the right edge - 800) is negative


class Menu(unittest.TestCase):
    def test_preset_text_ids_unique(self):
        ids = [preset_text_id(n) for n in range(len(TUNE_PRESETS))]
        self.assertEqual(len(set(ids)), len(ids))

    def test_pick_nav_stays_on_the_page(self):
        nav = pick_nav()
        self.assertEqual(len(nav), 4 * PICK_NAV_N)
        self.assertTrue(all(b < PICK_NAV_N or b == PICK_LAST_ITEM for b in nav))   # FEh: the entry selected last

    def test_no_field_twice(self):
        names = [name for name, _ in K.KART_MEM]
        self.assertEqual([name for name in names if names.count(name) > 1], [])

    def test_version_order(self):
        order = ["1.12", "1.13-pre1", "1.13-pre54", "1.13", "1.14-pre1", "2.0-pre1"]
        self.assertEqual(sorted(order, key=hsv_key), order)

    def test_version_above_a_byte(self):
        self.assertEqual(hsv_parts("1.14-pre254"), (1, 14, 254))
        self.assertEqual(hsv_parts("1.14-pre255"), (1, 14, 254))        # FFh would be the release
        self.assertEqual(hsv_parts("1.14-pre1000"), (1, 14, 254))
        self.assertEqual(hsv_parts("1.14"), (1, 14, 0))
        self.assertLess(hsv_key("1.14-pre1000"), hsv_key("1.14"))


if __name__ == "__main__":
    unittest.main()


class TrophyPage(unittest.TestCase):
    """model.trophy_layout: the championship trophy page with achievement labels and the game's
    unlock message (glyphs: a 0.75 label y+8..y+26, a full line y+10..y+31, Weiter y+11..y+30;
    the title's glyphs from 119)."""

    def test_stock_without_labels(self):
        for lines in (0, 1, 2):
            ys, msg, back = trophy_layout(0, lines)
            self.assertEqual(ys, [])
            self.assertEqual(msg, TROPHY_Y_MSG if lines else None)
            self.assertEqual(back, TROPHY_Y_BACK)

    def test_one_to_four_labels(self):
        for n in range(1, 5):
            for lines in (0, 1, 2):
                ys, msg, back = trophy_layout(n, lines)
                self.assertEqual(ys, [400 + 30 * k for k in range(n)])
                self.assertGreaterEqual(back + 11 - (ys[-1] + 26), 20, (n, lines))   # Weiter clear
                self.assertLessEqual(back, TROPHY_Y_BACK_MAX)
                if lines:
                    bottom = msg + 31 + TROPHY_MSG_LINE * (lines - 1)
                    self.assertGreaterEqual(msg + 10, 20)                       # on the screen
                    self.assertGreaterEqual(119 - bottom, 20, (n, lines))       # clear of the title
                    self.assertLess(bottom, ys[0])
        self.assertEqual(trophy_layout(3, 2), ([400, 430, 460], 14, 500))
        self.assertEqual(trophy_layout(4, 1), ([400, 430, 460, 490], 64, 525))

    def test_more_labels_closer(self):
        for n in range(5, TROPHY_N + 1):
            ys, _, back = trophy_layout(n, 2)
            self.assertLessEqual(back, TROPHY_Y_BACK_MAX)
            self.assertGreaterEqual(back + 11 - (ys[-1] + 26), 20, n)
            self.assertEqual(trophy_step(n), (ys[1] - ys[0], back))
        self.assertEqual(trophy_step(5), (26, 539))
