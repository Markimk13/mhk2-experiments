"""The language files, their check for translators, the setting "Sprache" (1.14)."""
import os
import struct
import sys
import tempfile
import unittest

import helpers  # noqa: F401 - puts tools on sys.path
import mhk2patch.consts as K
import race_recorder as R
from mhk2patch.game_texts import game_lines, game_texts, text_file, text_name
from mhk2patch.text_check import buffer_faults, file_faults, read_texts, tags, text_signature
from mhk2patch.texts import TEXTS, text_overrides

sys.path.insert(0, os.path.join(helpers.ROOT, "sandbox", "tools"))
import gametexts                                               # noqa: E402

ENGLISH = text_file("en", "1.14").encode("cp1252")
GERMAN = text_file("de", "1.14").encode("cp1252")


class Files(unittest.TestCase):
    def test_no_faults(self):
        for data in (GERMAN, ENGLISH):
            self.assertEqual(file_faults(data, ENGLISH), [])

    def test_the_same_texts(self):
        de, en = read_texts(GERMAN)[0], read_texts(ENGLISH)[0]
        self.assertEqual(de.keys(), en.keys())
        for n in de.keys() - {K.TXT_CREDITS}:
            self.assertEqual((len(de[n]), text_signature(de[n][0])[0], len(tags(de[n][0]))),
                             (1, text_signature(en[n][0])[0], len(tags(en[n][0]))), n)

    def test_every_text_of_the_game(self):
        """A text is in the files or in GAME_NO_TEXT, which have no words."""
        ids = set(read_texts(ENGLISH)[0])
        self.assertEqual(K.STOCK_TEXT_IDS - ids, K.GAME_NO_TEXT)
        self.assertEqual({n for n, _ in game_lines("de")} & {n for n, _ in text_overrides("de")}, set())
        self.assertEqual(K.LANG_OWN, {n for n, _ in game_lines("en")})

    def test_read_as_written(self):
        """The game's reader (read_texts mirrors it) gets every text back, also one with ; or quotes."""
        for lang, data in (("de", GERMAN), ("en", ENGLISH)):
            want = {}
            for n, text in game_lines(lang) + text_overrides(lang, "1.14"):
                want.setdefault(n, []).append(text)
            self.assertEqual(read_texts(data), (want, []))
        self.assertEqual(read_texts(b'5;"a;b ""c"""\r\n6;x;y\r\n# 7;z\r\n'), ({5: ['a;b "c"'], 6: ["x"]}, []))

    def test_own_language_name(self):
        self.assertEqual([dict(text_overrides(lang))[K.TXT_LANG_NAME] for lang in TEXTS], ["Deutsch", "English"])

    def test_probe(self):
        """The text that tells the language of the game's data is another one in each language."""
        self.assertEqual(len({game_texts(lang)[K.LANG_PROBE] for lang in TEXTS}), len(TEXTS))


class Check(unittest.TestCase):
    """patch_200cc.py --check-text finds what a translator can get wrong."""
    def faults(self, old, new):
        self.assertEqual(ENGLISH.count(old), 1)
        return file_faults(ENGLISH.replace(old, new), ENGLISH)

    def test_faults(self):
        for old, new, fault in (
                (b"\r\n203;Settings", b"", "text 203: missing"),
                (b"\r\n203;", b"\r\n99;x\r\n203;", "text 99: the game has no such text"),
                (b"\r\n203;", b"\r\n203;x\r\n203;", "text 203: there twice"),
                (b">Lap %d/3<", b">Lap %s/3<", "text 100: other placeholders than the English text (%d, %s, their order; a percent sign is %%)"),
                (b">Lap %d/3<", b">Lap %d/3 100%<", "text 100: other placeholders than the English text (%d, %s, their order; a percent sign is %%)"),
                (b"\r\n201;Race Mode", b"\r\n201;<b>Race Mode", "text 201: other tags than the English text (<...>)"),
                (b"\r\n201;Race Mode", b"\r\n201;<scale 0.8>Race Mode", "text 201: a <scale ...> without its </scale>"),
                (b"\r\n201;Race Mode", "\r\n201;Čačka".encode("cp1250"), "text 201: the game's font has no È"),
                (b"\r\n201;Race Mode", b"\r\n201 Race Mode", "line")):
            found = self.faults(old, new)
            self.assertTrue(any(f.startswith(fault) for f in found), (fault, found))
        self.assertIn("saved as UTF-8", file_faults(b"\xEF\xBB\xBF" + ENGLISH, ENGLISH)[0])

    def test_smaller(self):
        """A translator may make a long text smaller: a size of its own is no fault."""
        for new in (b"\r\n201;<scale 0.8>Race Mode</scale>", b"\r\n201;<scale 0.8>Race</scale> Mode"):
            self.assertEqual(self.faults(b"\r\n201;Race Mode", new), [])

    def test_encoding(self):
        """A language outside Windows-1252 names its encoding in a # line, which the game skips."""
        polish = "203;Łódź".encode("cp1250")
        for line in (b"# encoding: windows-1250\r\n", b"5;a\n#Encoding:Windows-1250 \n"):
            texts, faults = read_texts(line + polish)
            self.assertEqual((texts[203], faults), (["Łódź"], []))
        self.assertEqual(read_texts(polish)[0][203], [polish[4:].decode("cp1252")])
        self.assertIn("only windows-1250", read_texts(b"# encoding: utf-8\r\n" + polish)[1][0])
        self.assertEqual(file_faults(b"# encoding: windows-1252\r\n" + ENGLISH, ENGLISH), [])
        found = file_faults(b"# encoding: windows-1250\r\n" + ENGLISH.replace(b"\r\n203;Settings", b"\r\n" + polish), ENGLISH)
        self.assertEqual(found, ["text 203: the game's font has no ó Ł ź"])

    def test_too_long(self):
        """Every text whose length the patch's memory limits is named when it is too long."""
        texts = dict(text_overrides("en", "1.14"))
        self.assertEqual(buffer_faults(texts), [])
        for n in (K.TXT_CH_CHAR0, K.TXT_SIZE_DU_NAME, K.TXT_PICK_CHANGED, K.TXT_CH_RANDOM_NAME, K.preset_text_id(3)):
            found = buffer_faults({**texts, n: texts[n] + "x" * 600})
            self.assertTrue(any(str(n) in f for f in found), (n, found[:3]))

    def test_signature(self):
        self.assertEqual(text_signature("%d.%02d s"), text_signature("%d %d"))
        self.assertNotEqual(text_signature("%d %s")[0], text_signature("%s %d")[0])
        self.assertEqual(text_signature("50 %% of all"), (0, 0))
        self.assertEqual(text_signature("50 % of all"), (0, 1))


class Setting(unittest.TestCase):
    def test_place(self):
        """The room behind the settings of the two players, still in the unused entry; nothing else is there."""
        self.assertEqual(K.LANG_MARK, K.TP_SET + 4)
        self.assertLessEqual(K.LANG_MARK + 4, K.DAILY_ENTRY + 0xB4)
        with open(os.path.join(helpers.SANDBOX_FIXTURES, "settings.dat"), "rb") as f:
            self.assertNotEqual(f.read()[K.LANG_MARK - 2:K.LANG_MARK], b"LG")         # an old save has no language (the unused entry's own value is there)

    def test_recorder(self):
        """The race recorder reads the same field."""
        self.assertEqual(R.LANGUAGE_AT, K.LANG_MARK - 4)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "settings.dat")
            self.assertIsNone(R.set_language(path))
            with open(path, "wb") as f:
                f.write(bytes(0x3000))
            self.assertIsNone(R.set_language(path))
            for lang in ("de", "en"):
                gametexts.set_language(path, lang)
                self.assertEqual(R.set_language(path), lang)
            with open(path, "rb") as f:
                f.seek(K.LANG_MARK - 4)
                self.assertEqual(struct.unpack("<I", f.read(4))[0], K.LANG_MAGIC << 16 | K.LANG_EN)

    def test_page(self):
        """The settings page: a row for each named item, the lines apart and above "Zurück"."""
        self.assertEqual(len(K.OPTIONS_Y_SWITCHES), K.OPTIONS_ITEM_BACK - K.OPTIONS_ITEM_LANG)
        self.assertEqual({b - a for a, b in zip(K.OPTIONS_Y_SWITCHES, K.OPTIONS_Y_SWITCHES[1:])}, {34})
        self.assertGreater(K.OPTIONS_Y_BACK, K.OPTIONS_Y_SWITCHES[-1] + 34)
        names = [n for n, _ in text_overrides("de") if K.TXT_OPT_NAMES <= n < K.TXT_OPT_NAMES + 2 * len(K.OPTIONS_NAMED)]
        self.assertEqual(len(names), 2 * len(K.OPTIONS_NAMED))

    def test_names_of_files(self):
        """The game finds a file by "text-<two letters>.csv"; one of an older patch (text-20.csv) is none of them."""
        self.assertEqual([text_name(lang) for lang in TEXTS], ["text-de.csv", "text-en.csv"])


if __name__ == "__main__":
    unittest.main()
