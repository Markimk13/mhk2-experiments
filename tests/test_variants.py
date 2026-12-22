"""The variants of the items (1.14, issue #43): how settings.dat holds them, the two an item has by itself, the steps on
their page, the draw, the page's layout; the small assembler (payload/ops.py) their code is written with."""
import itertools
import random
import struct
import unittest

import helpers
import mhk2patch.consts as K
from mhk2patch import model
from mhk2patch.payload.ops import encode
from mhk2patch.texts import TEXTS, text_overrides

EMPTY = bytes(K.VAR_BLOCK)


def cell(col, item):
    return K.ITEM_CELLS.index((col, item))


def some_variants(rnd, item, n):
    """n random variants an own slot can hold."""
    chances = sorted(rnd.sample(range(0, 101, 5), n - 1)) if n > 1 else []
    parts = [b - a for a, b in zip([0] + chances, chances + [100])]
    out = []
    for c in parts:
        strengths = tuple(rnd.randrange(0, K.item_cell_table(K.ITEM_CELLS[k])[1] + 1) for k in K.var_cells(item))
        out.append((c, rnd.choice(K.VAR_NEW_LOOKS), strengths))
    return out


class Storage(unittest.TestCase):
    def test_places(self):
        """The blocks lie in the championship highscores of class numbers that no list uses, inside the file, apart."""
        spans = [(K.var_block(k), K.var_block(k) + K.VAR_BLOCK) for k in range(1 + K.LIST_SLOTS)] + [(K.VAR_MARK, K.VAR_MARK + 4)]
        for (a0, a1), (b0, b1) in itertools.combinations(spans, 2):
            self.assertTrue(a1 <= b0 or b1 <= a0)
        used = set(K.CH_USED) | set(K.CH_CUSTOM_USED)
        for a, b in spans:
            self.assertLessEqual(b, 0xFD0C)
            for n in range((a - K.CHAMP_TABLE) // K.CHAMP_ENTRY, (b - 1 - K.CHAMP_TABLE) // K.CHAMP_ENTRY + 1):
                self.assertNotIn(n, used)
        self.assertEqual(K.VAR_ITEM, 2 + K.VAR_REC * (K.VAR_MAX - 1))
        self.assertEqual(K.VAR_BLOCK, K.VAR_ITEM * K.ITEMS_N)

    def test_two_by_themselves(self):
        """A save, slot or preset from before has "Normal" and "Spezial": three times the values that the special items
        grew by, at their chance, gold and large."""
        for special in (0, 5, 30, 70, 100):
            for item in range(K.ITEMS_N):
                values = list(K.item_std_values())
                values[cell(K.ITEM_COL_SPECIAL, item)] = special
                normal, strong = model.var_load(values, EMPTY, item)
                self.assertEqual((normal[0], strong[0]), (100 - special, special))
                self.assertEqual((normal[1], strong[1]), (0x10, 0x22))         # as in the game; gold + large
                for k, a, b in zip(K.var_cells(item), normal[2], strong[2]):
                    col = K.ITEM_CELLS[k][0]
                    grows = col in (K.ITEM_COL_SIZE, K.ITEM_COL_DUR) or (col, item) == (K.ITEM_COL_REACH, 0)
                    self.assertEqual((a, b), (values[k], values[k] * (3 if grows else 1)))

    def test_special_at_400(self):
        for item in range(K.ITEMS_N):
            values = [K.item_cell_table(c)[3] * (4 if c[0] in (K.ITEM_COL_SIZE, K.ITEM_COL_DUR, K.ITEM_COL_REACH) else 1)
                      for c in K.ITEM_CELLS]
            for k, b in zip(K.var_cells(item), model.var_load(values, EMPTY, item)[1][2]):
                if K.var_mult(K.ITEM_CELLS[k]) == 3:
                    self.assertEqual(b, 12 * K.item_cell_table(K.ITEM_CELLS[k])[3])
                    self.assertLess(b, 0x8000)

    def test_presets_play_as_before(self):
        for k in range(1, len(K.ITEM_PRESETS) + 1):
            values = K.item_preset_values(k)
            for item in range(K.ITEMS_N):
                self.assertEqual(model.var_load(values, EMPTY, item)[1][0], values[cell(K.ITEM_COL_SPECIAL, item)])

    def test_presets_with_variants(self):
        """The built-in presets with variants (item_preset_block): the last ones, their blocks as var_save writes them."""
        for k in range(1, len(K.ITEM_PRESETS) + 1):
            values, block = list(K.item_preset_values(k)), K.item_preset_block(k)
            self.assertEqual(len(block), K.VAR_BLOCK)
            self.assertEqual(any(block), k >= K.ITEMS_VAR0, k)
            self.assertEqual(model.vars_custom(block), k >= K.ITEMS_VAR0, k)
            for item in range(K.ITEMS_N):
                v = model.var_load(values, block, item)
                self.assertEqual(model.var_save(values, block, item, v), (values, block))
                self.assertEqual(sum(c for c, _, _ in v), 100)
                self.assertTrue(all(c >= 0 and c % K.VAR_CHANCE_STEP == 0 for c, _, _ in v))
                looks = [look for _, look, _ in v]
                self.assertEqual(len(set(looks)), len(looks))
                self.assertTrue(set(looks) <= set(K.VAR_NEW_LOOKS))
                for _, _, strengths in v:
                    for c, x in zip(K.var_cells(item), strengths):
                        lo, hi, _, _ = K.item_cell_table(K.ITEM_CELLS[c])
                        self.assertTrue(lo <= x <= hi, (k, item, c, x))
        trap = K.ITEM_TRAPS[1]
        mix = [p[0] for p in K.ITEM_PRESETS].index("ip_trapmix") + 1
        got = model.var_load(list(K.item_preset_values(mix)), K.item_preset_block(mix), trap)
        size, hit = (K.var_cells(trap).index(cell(c, trap)) for c in (K.ITEM_COL_SIZE, K.ITEM_COL_HIT))
        self.assertEqual([(c, s[size], K.item_pct((K.ITEM_COL_HIT, trap), s[hit])) for c, _, s in got],
                         [(40, 100, 100), (30, 50, 200), (30, 300, 50)])

    def test_round_trip(self):
        rnd = random.Random(5)
        for _ in range(400):
            values, block = list(K.item_std_values()), EMPTY
            want = {}
            for item in rnd.sample(range(K.ITEMS_N), 3):
                want[item] = some_variants(rnd, item, rnd.randint(1, K.VAR_MAX))
                values, block = model.var_save(values, block, item, want[item])
                self.assertEqual(len(block), K.VAR_BLOCK)
            for item, v in want.items():
                self.assertEqual(model.var_load(values, block, item), v)

    def test_the_two_are_stored_as_nothing(self):
        """Changing back to the two of before gives the same bytes, so a preset is recognised again."""
        for item in range(K.ITEMS_N):
            values = list(K.item_std_values())
            values[cell(K.ITEM_COL_SPECIAL, item)] = 30
            v = model.var_load(values, EMPTY, item)
            self.assertEqual(model.var_save(values, EMPTY, item, v), (values, EMPTY))
            more = model.var_add(v)
            v2, b2 = model.var_save(values, EMPTY, item, more)
            self.assertNotEqual(b2, EMPTY)
            self.assertEqual(v2[cell(K.ITEM_COL_SPECIAL, item)], 0)
            self.assertEqual(model.var_save(v2, b2, item, model.var_delete(more, 2)), (values, EMPTY))

    def test_locked(self):
        """Until the walkthrough opens them: the two, no strength above 400 %."""
        rnd = random.Random(1)
        values, block = model.var_save(list(K.item_std_values()), EMPTY, 4, some_variants(rnd, 4, 5))
        values[cell(K.ITEM_COL_SIZE, 4)] = 900
        v = model.var_load(values, block, 4, locked=True)
        self.assertEqual((len(v), v[0][2][0], v[1][2][0]), (2, 400, 1200))

    def test_garbage(self):
        block = bytes([200]) + bytes(K.VAR_BLOCK - 1)
        self.assertEqual(len(model.var_load(list(K.item_std_values()), block, 0)), 2)


class Steps(unittest.TestCase):
    def test_chances_stay_100(self):
        rnd = random.Random(3)
        for n in range(1, K.VAR_MAX + 1):
            c = [100] + [0] * (n - 1)
            for _ in range(500):
                v, way = rnd.randrange(n), rnd.choice((-1, 1))
                new = model.var_chance_step(c, v, way)
                self.assertEqual(sum(new), 100)
                self.assertTrue(all(x >= 0 and x % K.VAR_CHANCE_STEP == 0 for x in new))
                if n > 1 and 0 < c[v] < 100:
                    self.assertEqual(new[v] - c[v], way * K.VAR_CHANCE_STEP)
                c = new

    def test_every_chance_can_be_0_and_100(self):
        for n in range(2, K.VAR_MAX + 1):
            for v in range(n):
                c = [100] + [0] * (n - 1)
                for way, want in ((1, 100), (-1, 0), (1, 100)):
                    for _ in range(20):
                        c = model.var_chance_step(c, v, way)
                    self.assertEqual(c[v], want)

    def test_add_and_delete(self):
        v = [(100, K.VAR_LOOK_STD, (100, 100))]
        while len(v) < K.VAR_MAX:
            v = model.var_add(v)
            self.assertEqual(len({look for _, look, _ in v}), len(v))          # every mark once
            self.assertEqual(sum(c for c, _, _ in v), 100)
        while len(v) > 1:
            v = model.var_delete(v, len(v) - 1)
            self.assertEqual(sum(c for c, _, _ in v), 100)
        self.assertEqual(model.var_add([(0, 0x10, (1,)), (100, 0x22, (3,))])[2][0], 0)


class Draw(unittest.TestCase):
    def test_no_rand_where_it_decides_nothing(self):
        def never(_):
            raise AssertionError("a draw")
        self.assertEqual(model.var_draw([100, 0, 0], never), 0)
        self.assertEqual(model.var_draw([100], never), 0)
        self.assertEqual(model.var_draw([0, 0, 100], never), 2)

    def test_exact(self):
        """Over the hundred results of rand() % 100 every variant comes exactly as often as it says."""
        rnd = random.Random(9)
        for _ in range(200):
            chances = [c for c, _, _ in some_variants(rnd, 4, rnd.randint(2, 5))]
            if 100 in chances:
                continue
            got = [model.var_draw(chances, lambda m, r=r: r) for r in range(100)]
            self.assertEqual([got.count(v) for v in range(len(chances))], chances)

    def test_special_as_before(self):
        """With the two of before the same rand() gives "Spezial" as before: rand() % 100 < its percent."""
        for p in (5, 30, 70):
            for r in range(100):
                self.assertEqual(model.var_draw([100 - p, p], lambda m: r), int(r < p))

    def test_own_settings(self):
        std = list(K.item_std_values())
        self.assertFalse(model.vars_custom(EMPTY))
        for v, want in (([(100, 0x11, (100,) * 3)], False), ([(100, 0x10, (100,) * 3), (0, 0x22, (300,) * 3)], False),
                        ([(95, 0x10, (100,) * 3), (5, 0x22, (100,) * 3)], True)):
            self.assertEqual(model.vars_custom(model.var_save(std, EMPTY, 5, v)[1]), want)


class Page(unittest.TestCase):
    def test_layout(self):
        self.assertGreaterEqual(K.VARS_Y_INFO - (K.VARS_Y0 + K.VARS_Y_STEP * K.VARS_ROW_DEL + 20), 20)
        self.assertGreaterEqual(K.VARS_Y_BUTTONS - (K.VARS_Y_INFO + 54), 20)
        last = 400 + K.VARS_X0 + K.VARS_X_STEP * (K.VAR_MAX - 1)
        self.assertLessEqual(last + 60, 800)
        # one column or five: the names keep the same distance, and all of it is in the middle
        for n in range(1, K.VAR_MAX + 1):
            names = 800 + K.VARS_X_NAMES + 60 * (K.VAR_MAX - n)
            first = 400 + K.VARS_X0 + 60 * (K.VAR_MAX - n)
            self.assertEqual(first - names, 400 + K.VARS_X0 - 800 - K.VARS_X_NAMES)

    def test_texts(self):
        for lang in TEXTS:
            t = dict(text_overrides(lang, lines_only=True))
            for k in range(K.TXT_VARS, K.TXT_VARS_END):
                self.assertIn(k, t, (lang, k))
            for k in list(range(K.TXT_VARS_COLOR0, K.TXT_VARS_END)) + [K.TXT_VARS_PCT, K.TXT_VARS_STR, K.TXT_VARS_SECS, K.TXT_VARS_NEVER,
                                                                       K.TXT_VARS_N, K.TXT_VARS_SPECIAL, K.TXT_VARS_DEL]:
                text = t[k].replace("%s", "120 s") % ((1200,) if "%d" in t[k] else ())
                self.assertLess(len(text), 0x40 if k in (K.TXT_VARS_N, K.TXT_VARS_SPECIAL) else 0x80, (lang, k))
            btn = t[K.TXT_VARS_BTN_FMT] % " / ".join(["20"] * 5)
            self.assertLess(len(btn), 0x80)
            for name in TEXTS[lang]["item_names"]:
                self.assertLess(len(t[K.TXT_VARS_TITLE] % name), 0x80)


class Ops(unittest.TestCase):
    def test_encodings(self):
        for text, blob, shown in (
                ("mov eax,[ebp+ecx*4+0x00000010]", "8B 84 8D 10 00 00 00", "mov         eax,dword ptr [ebp+ecx*4+00000010h]"),
                ("mov byte [edi],0", "C6 07 00", "mov         byte ptr [edi],0"),
                ("cmp [edi+4],100", "83 7F 04 64", "cmp         dword ptr [edi+4],64h"),
                ("movzx eax,word [esi+4]", "0F B7 46 04", "movzx       eax,word ptr [esi+4]"),
                ("lea edx,[edx+edx-3]", "8D 54 12 FD", "lea         edx,[edx+edx-3]"),
                ("push [esp+20]", "FF 74 24 14", "push        dword ptr [esp+14h]"),
                ("shl eax,5", "C1 E0 05", "shl         eax,5"),
                ("mov eax,[0x884F80]", "8B 05 80 4F 88 00", "mov         eax,dword ptr ds:[00884F80h]"),
                ("fidiv word [ebp+4]", "DE 75 04", "fidiv       word ptr [ebp+4]"),
                ("ret 4", "C2 04 00", "ret         4")):
            got, line = encode(text)
            self.assertEqual((got.hex(" ").upper(), line), (blob, shown), text)


if __name__ == "__main__":
    unittest.main()
