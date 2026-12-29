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


def some_variants(rnd, item, n, total=None):
    """n random variants an own slot can hold; total 100: their shares add up to it, as in the builds with chances in %."""
    if total:
        cuts = sorted(rnd.sample(range(0, 101, 5), n - 1)) if n > 1 else []
        shares = [b - a for a, b in zip([0] + cuts, cuts + [100])]
    else:
        shares = [rnd.randrange(0, 101, 5) for _ in range(n)]
    out = []
    for c in shares:
        strengths = tuple(rnd.randrange(0, K.item_cell_table(K.ITEM_CELLS[k])[1] + 1) for k in K.var_cells(item))
        out.append((c, K.look_num(rnd.choice(K.VAR_NEW_LOOKS), rnd.randint(1, K.NUM_MAX)), strengths))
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

    def test_places_of_the_names(self):
        """Every item of every set has its own room, in entries that no list, no block and no marker uses."""
        size = K.VNAME_ITEM
        spans = [(K.vname_item(k, i), K.vname_item(k, i) + size) for k in range(1 + K.LIST_SLOTS) for i in range(K.ITEMS_N)]
        self.assertEqual([b - spans[0][0] for _, b in spans[:K.ITEMS_N]], [size * (i + 1) for i in range(K.ITEMS_N)])     # (keep_itml: in one piece)
        first = [(K.vname0_item(k, i), K.vname0_item(k, i) + K.VNAME_LEN) for k in range(1 + K.LIST_SLOTS) for i in range(K.ITEMS_N)]
        self.assertEqual([b - first[0][0] for _, b in first[:K.ITEMS_N]], [K.VNAME_LEN * (i + 1) for i in range(K.ITEMS_N)])
        for a, b in first:                                  # (zeros in every save with VAR_MARK: vars_defaults fills the runs)
            self.assertTrue(any(run <= a and b <= run + K.VAR_RUN_SIZE for run in K.VAR_RUNS))
        spans += first
        spans += [(K.var_block(k), K.var_block(k) + K.VAR_BLOCK) for k in range(1 + K.LIST_SLOTS)]
        spans += [(m, m + 4) for m in (K.VAR_MARK, K.VNAME_MARK)]
        spans.sort()
        for (_, end), (start, _) in zip(spans, spans[1:]):
            self.assertLessEqual(end, start)
        others = K.HS_USED - set(K.HS_VNAMES) | {b + t for b in K.HS_BASES for t in range(8)}
        for a, b in spans:
            if a < K.CHAMP_TABLE:
                self.assertFalse({(a - 0x234) // 0xB4, (b - 1 - 0x234) // 0xB4} - set(K.HS_VNAMES))
                self.assertFalse(others & set(K.HS_VNAMES))
            else:
                self.assertFalse({(a - K.CHAMP_TABLE) // K.CHAMP_ENTRY, (b - 1 - K.CHAMP_TABLE) // K.CHAMP_ENTRY} & (K.CH_USED | K.CH_CUSTOM_USED))
                self.assertLessEqual(b, K.CHAMP_TABLE + 60 * K.CHAMP_ENTRY)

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
            self.assertEqual(any(block), k in K.ITEM_BLOCKS, k)
            self.assertEqual(model.vars_custom(block), k in K.ITEM_BLOCKS, k)
            self.assertEqual({p[0] for p in K.ITEM_PRESETS[K.ITEMS_VAR0 - 1:]}, set(K.ITEM_PRESET_VARS) | {"ip_triple"})
            for item in range(K.ITEMS_N):
                v = model.var_load(values, block, item)
                self.assertEqual(model.var_save(values, block, item, v), (values, block))
                self.assertEqual(sum(c for c, _, _ in v), 100)
                self.assertTrue(all(c >= 0 and c % K.SHARE_ROW[2] == 0 for c, _, _ in v))
                looks = [look for _, look, _ in v]
                self.assertEqual(len(set(looks)), len(looks))
                self.assertTrue({look & 0xFF for look in looks} <= set(K.VAR_NEW_LOOKS))
                self.assertEqual(len({look & 0xFF for look in looks}), len(looks))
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

    def test_presets_of_one_item(self):
        """"Raketenhagel", "Glibberschlacht", "Nur Löcher", "Klein, aber oho": which items come, their variants."""
        number = {p[0]: k for k, p in enumerate(K.ITEM_PRESETS, 1)}
        load = lambda key, item: model.var_load(list(K.item_preset_values(number[key])), K.item_preset_block(number[key]), item)

        def pcts(key, item, col):
            at = K.var_cells(item).index(cell(col, item))
            return [(c, K.item_pct((col, item), s[at])) for c, _, s in load(key, item)]
        self.assertEqual([number[n] for n in ("ip_slime", "ip_rockets", "ip_holes", "ip_smallbig")], [16, 17, 18, 19])
        self.assertEqual(K.item_preset_values(17)[:8], (80, 0, 0, 20, 0, 0, 0, 0))
        self.assertEqual(K.item_preset_block(16)[3 * K.VAR_ITEM:4 * K.VAR_ITEM], bytes(K.VAR_ITEM))      # the shield: as the game has it
        self.assertEqual([c for c, _, _ in load("ip_rockets", 3)], [100, 0])
        self.assertEqual(pcts("ip_rockets", 0, K.ITEM_COL_SPEED), [(35, 100), (25, 300), (15, 50), (15, 100), (10, 600)])
        self.assertEqual(pcts("ip_slime", 1, K.ITEM_COL_SIZE), [(35, 100), (25, 50), (20, 400), (10, 100), (10, 800)])
        self.assertEqual(sorted(pcts("ip_holes", 4, K.ITEM_COL_SIZE)), [(20, 50), (20, 100), (20, 200), (20, 300), (20, 400)])
        for item in K.ITEM_ATTACK:
            self.assertEqual(pcts("ip_smallbig", item, K.ITEM_COL_HIT), [(20, 100), (40, 400), (40, 25)])
            self.assertEqual(pcts("ip_smallbig", item, K.ITEM_COL_SIZE if item else K.ITEM_COL_REACH), [(20, 100), (40, 50), (40, 300)])
        self.assertEqual(pcts("ip_smallbig", 1, K.ITEM_COL_REACH), [(20, 100), (40, 100), (40, 100)])      # (only the Lenkrakete's is its size)

    def test_numbers_of_presets(self):
        """"Anzahl" of the built-in presets (the user 2026-12-29)."""
        number = {p[0]: k for k, p in enumerate(K.ITEM_PRESETS, 1)}
        nums = lambda key, item: [K.var_num(look) for _, look, _ in
                                  model.var_load(list(K.item_preset_values(number[key])), K.item_preset_block(number[key]), item)]
        self.assertEqual([nums("ip_chaos", i) for i in range(8)], [[3, 1]] * 8)
        self.assertEqual([nums("ip_trapchaos", i) for i in range(8)], [[3, 1] if i in K.ITEM_TRAPS else [1, 1] for i in range(8)])
        self.assertEqual([nums("ip_triple", i) for i in range(8)], [[3, 3]] * 8)
        self.assertEqual(K.item_preset_values(number["ip_triple"]), K.item_preset_values(K.ITEMS_STD))
        self.assertEqual((nums("ip_slime", 1), nums("ip_rockets", 0), nums("ip_rockets", 3)), ([1, 5, 1, 1, 1], [1, 3, 1, 1, 1], [1, 1]))
        size = K.var_cells(4).index(cell(K.ITEM_COL_SIZE, 4))
        holes = model.var_load(list(K.item_preset_values(number["ip_holes"])), K.item_preset_block(number["ip_holes"]), 4)
        self.assertEqual({s[size]: K.var_num(look) for _, look, s in holes}, {50: 5, 100: 1, 200: 3, 300: 1, 400: 1})
        lucky = [tuple(nums("ip_lucky", i)) for i in range(8)]
        self.assertEqual((len(set(lucky)), {n for v in lucky for n in v}), (8, {1, 2, 3, 4, 5}))      # all mixed up
        for key in set(number) - set(K.ITEM_PRESET_NUMS):
            self.assertEqual({n for i in range(8) for n in nums(key, i)}, {1}, key)

    def test_number(self):
        """"Anzahl" in the free bits of a look: a save from before has 1 everywhere, garbage counts as 1."""
        for look in K.VAR_LOOKS:
            self.assertEqual(K.look_unpack(look), look)
            for n in range(1, K.NUM_MAX + 1):
                self.assertEqual((K.look_pack(K.look_num(look, n)) & ~K.NUM_BITS, K.var_num(K.look_unpack(K.look_pack(K.look_num(look, n))))), (look, n))
        for byte in range(256):
            self.assertTrue(1 <= K.var_num(K.look_unpack(byte)) <= K.NUM_MAX)
        for item in range(K.ITEMS_N):
            values = list(K.item_std_values())
            for nums in itertools.product(range(1, K.NUM_MAX + 1), repeat=2):          # the two by themselves: only their numbers are stored
                v = model.var_default(values, item, 30, nums)
                cells, block = model.var_save(values, EMPTY, item, v)
                self.assertEqual((model.var_load(cells, block, item), cells[cell(K.ITEM_COL_SPECIAL, item)]), (v, 30))
                self.assertEqual(any(block), nums != (1, 1))
                self.assertEqual(block[K.VAR_ITEM * item] & K.VAR_COUNT_MASK, 0)
                self.assertEqual(model.vars_custom(block), nums[0] > 1)
                self.assertEqual(model.var_load(cells, block, item, locked=True), v)      # a preset has them while the variants are locked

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

    def test_the_bytes_of_before(self):
        """A block of the builds with chances in percent: "Normal" has what the others leave of 100, and that is written back
        byte by byte, so an own slot or a preset is recognised again."""
        rnd = random.Random(8)
        for _ in range(300):
            item, n = rnd.randrange(K.ITEMS_N), rnd.randint(1, K.VAR_MAX)
            v = [(c, look & 0xFF, s) for c, look, s in some_variants(rnd, item, n, 100)]
            old = bytes([n, v[0][1]]) + b"".join(
                struct.pack("<BB4H", c, look, *(model.var_words(item, st) + (0,) * 4)[:4]) for c, look, st in v[1:])
            block = EMPTY[:K.VAR_ITEM * item] + old.ljust(K.VAR_ITEM, b"\0") + EMPTY[K.VAR_ITEM * (item + 1):]
            values = list(K.item_std_values())
            for k, x in zip(K.var_cells(item), v[0][2]):
                values[k] = x
            self.assertEqual(model.var_load(values, block, item), v)
            if n != 2 or v != model.var_default(values, item, v[1][0]):
                self.assertEqual(model.var_save(values, EMPTY, item, v)[1], block)

    def test_rocket_without_speed(self):
        """A variant of the Lenkrakete of the builds before "Tempo": zeros behind its two strengths, 100 % now."""
        old = bytes([2, 0x10]) + struct.pack("<BB4H", 30, 0x11, 150, 300, 0, 0)
        v = model.var_load(list(K.item_std_values()), old.ljust(K.VAR_BLOCK, b"\0"), 0)
        self.assertEqual(v[1], (30, 0x11, (150, 300, 100)))
        self.assertEqual(model.var_save(list(K.item_std_values()), EMPTY, 0, v)[1][:len(old)], old)

    def test_share_of_normal(self):
        """Any share of "Normal" beside any others; the first byte keeps the number of variants."""
        for n in range(1, K.VAR_MAX + 1):
            for share in range(0, 101, 5):
                for other in (0, 5, 100):
                    v = [(share, 0x10, (100,) * 3)] + [(other, 0x11, (50,) * 3)] * (n - 1)
                    values, block = model.var_save(list(K.item_std_values()), EMPTY, 0, v)
                    self.assertEqual(block[0] & K.VAR_COUNT_MASK, n)
                    self.assertEqual(model.var_load(values, block, 0), v)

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
    def test_share(self):
        self.assertEqual([model.var_share_step(c, w) for c, w in ((0, -1), (0, 1), (10, 1), (10, -1), (100, 1), (12, 1), (12, -1))],
                         [0, 5, 15, 5, 100, 15, 10])

    def test_percent(self):
        self.assertEqual([model.var_pct([70, 30, 10], v) for v in range(3)], [64, 27, 9])
        self.assertEqual([model.var_pct([0, 0, 0], v) for v in range(3)], [100, 0, 0])
        # 100 % only for one that always comes, 0 % only for one that never does
        for shares in itertools.product((0, 5, 50, 100), repeat=4):
            for v, c in enumerate(shares):
                pct = model.var_pct(shares, v)
                self.assertEqual(pct == 100, c == sum(shares) and (c > 0 or v == 0), shares)
                if any(shares):
                    self.assertEqual(pct == 0, c == 0, shares)

    def test_add_and_delete(self):
        v = [(100, K.look_num(K.VAR_LOOK_STD, 4), (100, 100))]
        while len(v) < K.VAR_MAX:
            old, v = v, model.var_add(v)
            self.assertEqual(len({look for _, look, _ in v}), len(v))          # every mark once
            self.assertEqual((v[:-1], v[-1][0], v[-1][2], K.var_num(v[-1][1])), (old, K.VAR_SHARE_NEW, old[-1][2], K.var_num(old[-1][1])))
        while len(v) > 1:
            old, v = v, model.var_delete(v, 1)
            self.assertEqual(v, old[:1] + old[2:])


class Draw(unittest.TestCase):
    def test_no_rand_where_it_decides_nothing(self):
        def never(_):
            raise AssertionError("a draw")
        self.assertEqual(model.var_draw([100, 0, 0], never), 0)
        self.assertEqual(model.var_draw([100], never), 0)
        self.assertEqual(model.var_draw([0, 0, 100], never), 2)
        self.assertEqual(model.var_draw([0, 5, 0], never), 1)
        self.assertEqual(model.var_draw([0, 0, 0], never), 0)

    def test_exact(self):
        """Over the results of rand() % the sum every variant comes exactly as often as its share says."""
        rnd = random.Random(9)
        for n in range(400):
            shares = [c for c, _, _ in some_variants(rnd, 4, rnd.randint(2, 5), 100 if n % 2 else None)]
            total = sum(shares)
            if total in shares or not total:
                continue
            got = [model.var_draw(shares, lambda m, r=r: self.assertEqual(m, total) or r) for r in range(total)]
            self.assertEqual([got.count(v) for v in range(len(shares))], shares)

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
        self.assertGreaterEqual(K.VARS_Y_INFO - (K.VARS_Y0 + K.VARS_Y_STEP * (K.VAR_MAX - 1) + 30), 20)
        self.assertGreaterEqual(K.VARS_Y_BUTTONS - (K.VARS_Y_INFO + 70), 20)
        # the largest picture with its tile keeps clear of the row above and below
        self.assertLessEqual(K.PIC_SIZE * max(K.ICON_SIZES) * (K.GLOW_BOX[3] - K.GLOW_BOX[1] + 2 * K.GLOW_GROW), K.VARS_Y_STEP)
        for item in range(K.ITEMS_N):
            xs, names = K.vars_x(item)
            self.assertEqual(len(xs), 4 + len(K.var_cells(item)))
            self.assertGreaterEqual(names - K.VARS_W_NAMES // 2, 12)
            self.assertLessEqual(xs[-1] + K.VARS_W_DEL // 2, 788)
            self.assertGreaterEqual(min(b - a for a, b in zip([names] + xs, xs)), 70)
            self.assertLessEqual(abs(names - K.VARS_W_NAMES // 2 + xs[-1] + K.VARS_W_DEL // 2 - 800), 1)            # in the middle of the page
            row = K.vars_x_row(item)
            self.assertEqual((len(row), row[K.VARS_COL_DEL], row[K.VARS_COL_NAME]), (K.VARS_COLS, xs[-1] - 400, names - 400))

    def test_names_fit(self):
        """The widest name of eight letters in small letters, and one just not small, with the arrows, in the names' column."""
        px = lambda name, scale: K.name_width(name) * scale / 0.6 / 0.86 + 2 * 25 * scale
        self.assertGreater(K.name_width("W" * K.VNAME_LEN), K.VARS_NAME_WIDE)
        self.assertLessEqual(px("W" * K.VNAME_LEN, 0.38), K.VARS_W_NAMES)
        self.assertLessEqual(K.VARS_NAME_WIDE * 0.5 / 0.6 / 0.86 + 25, K.VARS_W_NAMES)

    def test_looks(self):
        """Left and right go round all nine; the texts name each, the usual one as such."""
        self.assertEqual(sorted(K.VAR_LOOKS), sorted(K.VAR_NEW_LOOKS))
        for lang, std, gold in (("de", "ohne Farbe, normal groß (wie im Spiel)", "gold, groß"), ("en", "no color, normal size (as in the game)", "gold, large")):
            t = dict(text_overrides(lang))
            looks = [t[K.TXT_VARS_LOOK0 + k] for k in range(9)]
            self.assertEqual(len(set(looks)), 9)
            self.assertIn(std + "<br>", looks[K.VAR_LOOKS.index(K.VAR_LOOK_STD)])
            self.assertIn(gold + "<br>", looks[K.VAR_LOOKS.index(K.VAR_LOOK_SPECIAL)])

    def test_picture_paths(self):
        self.assertLess(len(K.PIC_HUD % "trackline"), K.PIC_NAME)

    def test_texts(self):
        for lang in TEXTS:
            t = dict(text_overrides(lang))
            for k in range(K.TXT_VARS, K.TXT_VARS_END):
                self.assertIn(k, t, (lang, k))
            for k in [K.TXT_VARS_LOOK, K.TXT_VARS_PCT, K.TXT_VARS_STR, K.TXT_VARS_SECS, K.TXT_VARS_NEVER, K.TXT_VNAME_SMALL, K.TXT_VARS_DEL]:
                text = t[k].replace("%s", "120 s") % ((1200,) if "%d" in t[k] else ())
                self.assertLess(len(text), 0x80, (lang, k))
            # the usual names (20h bytes on the stack), in large letters
            for name in [t[K.TXT_VARS_NORMAL], t[K.TXT_VARS_SPECIAL]] + [t[K.TXT_VARS_N] % v for v in range(2, K.VAR_MAX + 1)]:
                self.assertLess(len(name), 0x20)
                self.assertLessEqual(K.name_width(name), K.VARS_NAME_WIDE)
            self.assertLess(len(t[K.TXT_VNAME_PROMPT] % (t[K.TXT_VARS_N] % 5)), 0x80)
            self.assertLess(len(t[K.TXT_VARS_SHARE] % (100, 100)), 0x80)
            self.assertLess(len(t[K.TXT_VARS_INFO_SHARE] % ("W" * K.VNAME_LEN)), 512)          # VARS_INFO_BUF
            self.assertLess(max(map(len, TEXTS[lang]["item_names"])) + 2 + K.VNAME_LEN, 0x40)     # LN_NAME of itemd_line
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
