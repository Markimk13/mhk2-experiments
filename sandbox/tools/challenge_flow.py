"""The challenge menu from end to end in a sandbox game (no keyboard, focus or mouse).

usage: challenge_flow.py <build dir> <out dir> [--random [--draws N]] [--tuned]

--tuned: the player has own tuning values (with marker), 200 cc, Insel and character 5 before the test.
--draws N: after the first random draw, N more presses of "Zufall", each compared with challenge_draw(),
the set and challenge_medals(); each with another preset and driver.

<build dir>: a patcher output (MHK2-XXL.exe, data\\MK2\\text-de.csv, ...), e.g. builds\\ch; MHK2_LANG=en for English (use_words). The tool makes
a test build of it (prep_class5.py) in a free game folder, puts the build's text files there
for the run, and restores the fixtures (settings.dat, phantoms) before and after.

Steps (pictures in <out dir>):
1. Page 4 ("Rennmodus"): item 3 must be the button "Herausforderung".
2. "Herausforderung" -> the tab Level, then Täglich (page 32h), today's challenge drawn (since 1.14). "Täglich"
   (--random: "Zufall") -> the draw: compares GameParameters and the challenge block with the
   patcher's challenge_draw() for the seed.
3. "Weiter" -> the race. The stretch is shortened to 0.006 of the path (8 to 20 m), so full throttle finishes before a bend.
   Checks: settings.dat written at the race start holds the player's own settings.
4. After the finish: the result overlay's "Weiter" leads to the result list (no name entry); daily:
   data\\Phantom\\daily-<day>.mhk2 and the best time in GameParameters.
5. "Herausforderungen" (1.14; before "Hauptmenü"): back on the challenge page with the same challenge; "Zurück": the
   player's settings are back in GameParameters, the challenge is off.
6. Daily only: "Täglich" again shows the best time, and the race loads the phantom of the day,
   driven by the challenge's character.
7. The pause page of a challenge race (daily: the second race; random: a new draw): the line with
   the challenge (date and best time / seed) and track and driver behind the values.
The result overlay (page 0Eh) shows the total only, no lap lines.
"""
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "tools"))
import gametexts
import ghostlib as G
import ghosttest as T
import classtest as C
import harness as H
import patch_200cc as P
import pause_look as PL
from mhk2patch import kana, model

MENU_INJ = 0x00884F10          # one-shot back, select, left, right (test builds)
TRACKS = ("Moorhuhn X", "Winter", "Insel", "Ägypten", "Fabrik", "Bergwerk", "Burg", "Sumpf")
CHARS = ("Moorhuhn", "Lesshuhn", "Moorfrosch", "Pumpkin", "Schneemann", "Kröt", "Hank")
CH_FIELDS = (("class", 0x10), ("mode", 0x1C), ("track", 0x20), ("phys", 0x4C), ("char", 0x58))
LIST_PAGES = (P.PAGE_CHL, P.PAGE_LV, P.PAGE_WK)    # the tabs with a list: their items have the numbers CHL_ITEM_*
TAB_PAGES = {P.PAGE_LV: P.CH_TAB_LEVEL, P.PAGE_WK: P.CH_TAB_DAILY, P.PAGE_CH: P.CH_TAB_RANDOM, P.PAGE_CHL: P.CH_TAB_LIST}
results = []
LANG = ["de"]                  # use_words(): the language of the build
WORDS, TEXT = {}, {}           # use_words(): the language's words in place of the German ones written here, the build's texts


def pieces(text):
    """The words of a text between its tags, numbers and colons."""
    return [s.strip() for s in re.split(r"<[^>]*>|%[0-9.]*[a-z%]|[:,;/]|(?<=\s)\s+", text) if s.strip(" .")]


def use_words(build):
    """The checks speak German; w() gives the word of the language the test runs in (gametexts.language). Both come from the build's texts: the German one
    and that of the same id have the same pieces. The game's own texts stay as they are."""
    global CHARS
    TEXT.update(gametexts.read(build, gametexts.language(T.GAME)))
    first = [v for k, v in vars(P).items() if k.startswith("TXT_CH") and isinstance(v, int)]
    german = dict(P.text_overrides("de", "1.14"))
    for n in sorted(german, key=lambda n: (n not in first, n)):                    # the challenges' own texts count first
        a, b = pieces(german[n]), pieces(TEXT.get(n, ""))
        if len(a) == len(b):
            for x, y in zip(a, b):
                WORDS.setdefault(x, y)
    LANG[0] = "de" if TEXT[P.TXT_CH_RETURN] == german[P.TXT_CH_RETURN] else "en"
    CHARS = tuple(TEXT.get(P.TXT_CH_CHAR0 + k, CHARS[k]) for k in range(7))


def w(german):
    return WORDS.get(german, german)


def date_text(day):
    """A day as the build's pages show it."""
    d, m, y = P.challenge_date(day)
    return re.search(r"%02d(.)%02d\1%d", TEXT[P.TXT_CH_DRAW_DATE])[0] % (d, m, y)


def preset_name(k):
    return "Mix %d" % (k - P.CH_PRESET_MIX + 1) if k >= P.CH_PRESET_MIX else TEXT.get(P.preset_text_id(k), P.TUNE_PRESETS[k][0])


def check(name, ok, detail=""):
    results.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name + (": " + detail if detail else ""))


def f32(g, a):
    return struct.unpack("<f", g.read(a, 4))[0]


def i32(g, a):
    return struct.unpack("<i", g.read(a, 4))[0]


def settings_of(g):
    vals = {n: g.u32(g.gp + off) for n, off in CH_FIELDS}
    vals["values"] = struct.unpack("<8i", g.read(g.gp + P.TUNE_VALUES, 32))
    return vals


def settings_in_file(path):
    d = open(path, "rb").read()
    vals = {n: struct.unpack_from("<I", d, off - 4)[0] for n, off in CH_FIELDS}
    vals["values"] = struct.unpack_from("<8i", d, P.TUNE_VALUES - 4)
    return vals


def press(g, item, key=1, wait=1.0):
    """Select an item of the current page and press 'select' (key 1) or 'back' (key 0)."""
    g.write(g.menu + 0x148, struct.pack("<i", item))
    g.write(MENU_INJ + 4 * key, struct.pack("<f", 1.0))
    time.sleep(wait)


def on_page(g, item):
    """Item CH_ITEM_* of page 22h: its number on the page shown (the lists have the buttons and the tabs behind their rows)."""
    if g.menu_state() not in LIST_PAGES:
        return item
    return item + (P.CHL_ITEM_TAB0 if item < P.CH_TABS else P.CHL_ITEM_SEED - P.CH_ITEM_SEED)


def week_time(day):
    """The best time of a day in the file of the weeks, 0.0 for none."""
    path = os.path.join(T.GAME, P.STR_WK_FILE)
    return P.challenge_week_times(open(path, "rb").read()).get(day, 0.0) if os.path.exists(path) else 0.0


def draw(g, item, wait=1.0):
    """Choose a tab of the challenge page by Enter so that it draws. On the active tab Enter goes down (1.14), so from there
    another tab comes first."""
    if TAB_PAGES.get(g.menu_state()) == item:
        press(g, on_page(g, P.CH_ITEM_LEVEL if item else P.CH_ITEM_RANDOM), wait=0.5)
    press(g, on_page(g, item), wait=wait)


def players(g, two):
    """The tab "1 Spieler" (0) or "2 Spieler" (1) of Rennmodus (page 4), by the right key."""
    import classtest as C
    if g.menu_state() != P.PAGE_MODE:
        g.page(P.PAGE_MODE)
        time.sleep(0.4)
    field = C.km_field("km_mode2")
    g.write(g.menu + 0x150, struct.pack("<f", 1e-6))            # a mouse moved before lets go (it is shown for 3 s)
    time.sleep(0.05)
    for _ in range(3):
        if i32(g, field) == two:
            return
        press(g, P.MODE_ITEM_PLAYERS, key=3, wait=0.4)
    raise SystemExit("FAIL: the tab of the players stays on %d" % i32(g, field))


def put_set(g, offers=True, chance=P.CH_CHANCE_DEFAULT, traps=False):
    """The settings of the two players, as tp_set writes them."""
    g.write(g.gp + P.TP_SET, struct.pack("<4B", offers, chance, traps, P.TP_SET_MAGIC))


def get_set(g):
    """(three offers, chance of a Mix, traps)"""
    return P.two_player_settings(g.u32(g.gp + P.TP_SET))


def open_two(g, wait=0.6):
    """The page of the challenge of two players, from anywhere in the menu."""
    players(g, 1)
    press(g, P.MODE_ITEM_CH, wait=wait)


def labels(build):
    """The routines' and tables' addresses of the build (labels.json in its folder, with the hash of the exe it belongs to; written when it
    is missing or of another exe). The exe itself is never written here: other tests read it meanwhile. The addresses come from the working
    tree's patcher, so a build that differs from what it builds now is refused."""
    path = os.path.join(build, "labels.json")
    with open(os.path.join(build, "MHK2-XXL.exe"), "rb") as f:
        exe = f.read()
    sha = hashlib.sha256(exe).hexdigest()
    try:
        lab = json.load(open(path))
    except (OSError, ValueError):
        lab = {}
    if lab.get("sha256") != sha:
        from mhk2patch import pe
        import paths
        patched = pe.patch_exe(paths.original_exe(), (pe.FACTOR_200, pe.FACTOR_250), (pe.PULL_200, pe.PULL_250), P.patch_version())[0]
        if len(patched) != len(exe) or sum(a != b for a, b in zip(patched, exe)) > 8:      # (8: its version number, of a commit before)
            raise SystemExit("%s is not what the working tree's patcher builds: its addresses are not known. Build it anew." % build)
        lab = {n: x for n, x in pe.patch_exe.labels.items() if isinstance(x, int)}
        lab["sha256"] = sha
        with open("%s.%d" % (path, os.getpid()), "w") as f:
            json.dump(lab, f)
        os.replace(f.name, path)                       # whole or not at all: other tests may read it now
    lab.pop("sha256")
    return lab


def pick(g):
    """(preset, driver) of the next random challenge: the choice in settings.dat (CH_PICK), else 250 cc and the player's driver.
    CH_PRESET_MIX: a Mix, whichever."""
    v = g.u32(g.gp + P.CH_PICK)
    preset, char = (v & 0xFF, v >> 8 & 0xFF) if v >> 16 == P.CH_PICK_MAGIC else (P.TUNE_PRESET_DEFAULT, 0xFF)
    own = g.u32(P.CH_SAVE + 4 * P.CH_SWAP.index(0x58)) if g.u32(P.CH_ACTIVE) else g.u32(g.gp + 0x58)
    return preset if preset in P.CH_PRESET_ORDER else P.TUNE_PRESET_DEFAULT, char if char < 7 else own


def put_pick(g, preset, char):
    g.write(g.gp + P.CH_PICK, struct.pack("<I", P.CH_PICK_MAGIC << 16 | char << 8 | preset))


def python_draw(g, seed=None, day=None):
    """challenge_draw() of the challenge the game has drawn: with its preset (CH_PRESET) and the driver chosen."""
    return P.challenge_draw(g.u32(P.CH_SEED0) if seed is None else seed, g.u32(P.CH_DAY) if day is None else day,
                            i32(g, P.CH_PRESET), pick(g)[1])


def show(g, title):
    print("--", title, "page %02X" % g.menu_state())
    for n, (typ, y, text) in enumerate(C.items(g)):
        print("   %2d type %d y %4d  %s" % (n, typ, y, text[:110]))


def time_text(t):
    """A time the way the game's TIME_TEXT writes it (hundredths cut, as the run times show)."""
    return "%02d:%02d:%02d" % (int(t) // 60, int(t) % 60, int(t * 100) % 100)


def medals_check(g, seed, where, day=0):
    """The medal times of the draw against challenge_medals(); returns them."""
    got = struct.unpack("<3f", g.read(P.CH_MEDALS, 12))
    want = P.challenge_medals(seed, day, i32(g, P.CH_PRESET))
    track, preset = i32(g, g.gp + 0x20) if not seed else P.challenge_draw(seed, day, i32(g, P.CH_PRESET))[0], i32(g, P.CH_PRESET)
    none = 0 <= preset < P.CH_PRESET_MIX and not (P.CH_PACE_PRESET[track] + (0,))[preset]     # a pair without medals, Maximale Energie
    check("%s: the medal times match challenge_medals() and %s" % (where, "are 0 (a pair without medals)" if none else "rise gold < silver < bronze"),
          all(abs(a - b) < 1e-4 for a, b in zip(got, want)) and (got == (0, 0, 0) if none else 0 < got[0] < got[1] < got[2]),
          "game %s, python %s" % (["%.2f" % x for x in got], ["%.2f" % x for x in want]))
    return got


def finish_state(g, timeout=40):
    """Waits for the result overlay like wait_overlay and returns (reached, the car state the
    finish gave: 3 cheering / 4 not). The game moves the car on to state 5 soon after."""
    car, seen, t0 = g.car(), None, time.time()
    while time.time() - t0 < timeout:
        try:
            st = i32(g, car + 0x2D0)
            if seen is None and st in (3, 4):
                seen = st
            if g.race_phase() == 5 and g.overlay_state() == 0x0E:
                time.sleep(0.4)
                return True, seen
        except OSError:
            pass
        time.sleep(0.02)
    return False, seen


def overlay_texts(g):
    st = g.u32(g.u32(0x5E851C) + 4)
    texts = [t for _, t in PL.items(g, g.u32(st + 0x144))]
    if gametexts.language(T.GAME) == "ja":               # (a byte is a kana there)
        texts = [kana.unpack(b"".join(c.encode("latin-1" if "\x80" <= c < "\xA0" else "cp1252") for c in t)) for t in texts]
    return texts


def result_lines(g, name):
    """The lines of a result page for one player, as they stand there: the medal of this try, what is new, the times from fast to slow, those driven in the
    colour of their medal with the stars behind it, the next medal's white without stars, what is missing. The page must show the try, the best time and the medal times that are in the memory. Returns the medal: 0 gold .. 2 bronze, 3 none."""
    run, best, medals, new = f32(g, g.gp + P.PHANTOM_RUN + 0x58), f32(g, P.CH_BEST), struct.unpack("<3f", g.read(P.CH_MEDALS, 12)), i32(g, P.CH_NEWBEST) == 1
    cents = model.two_player_cents
    clock = lambda t: "%02d:%02d:%02d" % (t // 60, t % 60, cents(t) % 100)
    won = next((k for k in range(3) if run <= medals[k]), 3)
    rows = [(best, TEXT[P.TXT_CH_R_NAME + 3], next((k for k in range(3) if best <= medals[k]), 3))]
    got_medal = i32(g, C.km_field("km_chwon"))                      # 1: a new medal, else also the level that it opens (CH_WON_STAGE: and a part of the challenges)
    stage, got_medal = got_medal & P.CH_WON_STAGE, got_medal & ~P.CH_WON_STAGE
    if medals[0]:
        head, line = [TEXT[P.TXT_CH_R_GOLD + won]], []
        if got_medal or new:
            head.append(TEXT[P.TXT_CHU_WON0 + P.challenge_level_number(got_medal)[0] - 2 if stage else P.TXT_CH_R_WON + 1] % P.challenge_level_number(got_medal) if got_medal > 1 else TEXT[P.TXT_CH_R_WON if got_medal else P.TXT_CH_R_NEW])
        if won:
            rows.append((medals[won - 1], TEXT[P.TXT_CH_R_MEDAL + won - 1], 3))                    # (the limit is no time of the player's: white, no stars)
            gap = max(cents(run) - cents(medals[won - 1]), 1)
            line = [TEXT[P.TXT_CH_R_LACK + won - 1] % divmod(gap, 100)]
    else:
        head, line = [TEXT[P.TXT_CH_R_NEW_HEAD]] * new, []
    rows = [(run, TEXT[P.TXT_CH_R_NAME], won)] + sorted(rows, key=lambda r: r[0])
    cells = lambda t, what, k: (what, TEXT[P.TXT_CH_R_TIME_MEDAL + k] % clock(t), TEXT[P.TXT_CH_R_STARS + k]) if k < 3 else (what, TEXT[P.TXT_CH_R_TIME] % clock(t))
    want = head + [s for r in rows for s in cells(*r)] + line
    texts = overlay_texts(g)
    ours = {TEXT[n] for n in (P.TXT_CH_R_NEW, P.TXT_CH_R_NEW_HEAD, P.TXT_CH_R_WON, *range(P.TXT_CH_R_GOLD, P.TXT_CH_R_NONE + 1), *range(P.TXT_CH_R_NAME, P.TXT_CH_R_NAME + 4), *range(P.TXT_CH_R_MEDAL, P.TXT_CH_R_MEDAL + 3), *range(P.TXT_CH_R_STARS, P.TXT_CH_R_STARS + 3))}
    pattern = re.compile("|".join(re.escape(TEXT[n]).replace("%d", "[0-9]+").replace("%02d", "[0-9]+").replace("%s", "[0-9:-]+") for n in (P.TXT_CH_R_WON + 1, *range(P.TXT_CHU_WON0, P.TXT_CHU_WON0 + 5), P.TXT_CH_R_TIME, P.TXT_CH_R_TIME_NEW, *range(P.TXT_CH_R_TIME_MEDAL, P.TXT_CH_R_TIME_MEDAL + 3), *range(P.TXT_CH_R_LACK, P.TXT_CH_R_LACK + 3))))
    got = [t for t in texts if t in ours or pattern.fullmatch(t)]
    check("%s: %s" % (name, " | ".join(map(C.untag, want))), got == want, repr((texts, run, best, medals, new)) if got != want else "")
    return won


def ghost_char(g):
    """The character of the phantom car (byte +2ACh set) in the car list, or None."""
    cm = g.u32(0x5E8520)
    begin, end = g.u32(cm + 0x10), g.u32(cm + 0x14)
    for a in range(begin, end, 4):
        car = g.u32(a)
        if car and g.read(car + 0x2AC, 1)[0] == 1:
            return i32(g, car + 0x330)
    return None


def ticks():
    import ctypes
    return ctypes.windll.kernel32.GetTickCount()


def drawn_now(g):
    return g.u32(P.CH_SEED0), g.u32(P.CH_DAY), i32(g, P.CH_PRESET), g.u32(g.gp + 0x58)


def way_out(g):
    """The item of a challenge's result list that leads out of the race: 3 with a button for the next one, else 2."""
    return P.RESULT_ITEM_OUT if i32(g, C.km_field("km_chnextk")) else P.RESULT_ITEM_MENU


def pause_way(g, page):
    """The item of a challenge's pause page that leads out of the race: two behind the button for the next one, if there is one."""
    return P.PAUSE_ITEM_WAY[page] + (2 if i32(g, C.km_field("km_chnextk")) else 0)


def result_press(g, item):
    """Enter on an item of the result list. The way out behind a next one is a button of the patch: it reads "menu select" itself."""
    if item != P.RESULT_ITEM_OUT:
        return g.select(item)
    g.write(g.overlay() + 0x148, struct.pack("<i", item))
    g.write(MENU_INJ + 4, struct.pack("<f", 1.0))


def leave(g):
    """The way out of a challenge's result list: the challenge page that the race was started from. Returns (page, the same
    challenge is drawn and on)."""
    old, n0 = drawn_now(g), g.init_count()
    result_press(g, way_out(g))
    g.wait_menu(n0)
    time.sleep(1.0)
    return g.menu_state(), drawn_now(g) == old and i32(g, P.CH_ACTIVE) == 1


def to_main(g):
    """From a challenge page to the main menu; "Zurück" leads to page 4 and switches the challenge off."""
    press(g, P.CHL_ITEM_BACK if g.menu_state() != P.PAGE_CH else P.CH_ITEM_BACK, wait=0.6)
    page = g.menu_state()
    g.page(0)
    time.sleep(0.3)
    return page


def many_draws(g, n):
    bad, unmixed = [], []
    for k in range(n):
        preset = P.CH_PRESET_ORDER[k % len(P.CH_PRESET_ORDER)]
        put_pick(g, preset, k % 7)
        t0 = ticks()
        draw(g, P.CH_ITEM_RANDOM, wait=0.3)
        t1 = ticks()
        seed = g.u32(P.CH_SEED0)
        if not any(P.challenge_random_seed(t) == seed for t in range(t0 - 50, t1 + 50)):
            unmixed.append(seed)
        preset = g.u32(C.km_field("km_mix", C.MOUSE_EXE)) if preset == P.CH_PRESET_MIX else preset
        track, st, share, char, values = P.challenge_draw(seed, 0, preset, k % 7)
        drawn = settings_of(g)
        got_set = i32(g, P.CH_SET)
        got = struct.unpack("<3f", g.read(P.CH_MEDALS, 12))
        ok = ((drawn["track"], drawn["char"], drawn["values"]) == (track, char, values)
              and (i32(g, P.CH_PRESET), got_set) == (preset, preset ^ P.CH_PRESET_MIX)
              and all(abs(a - b) < 1e-4 for a, b in zip(got, P.challenge_medals(seed, 0, preset))))
        if not ok or not 100000 <= seed <= 899999:
            bad.append(seed)
    check("%d more random draws, each with another preset and driver chosen, match challenge_draw() and the medals" % n, not bad, "seeds %s" % bad[:5])
    check("each random seed is challenge_random_seed() of the tick count at the press",
          not unmixed, "seeds %s" % unmixed[:5])
    put_pick(g, P.TUNE_PRESET_DEFAULT, 0)                       # the race that follows needs medals: a pair may have none
    draw(g, P.CH_ITEM_RANDOM)


def pause_check(g, out, daily, drawn, start, length):
    menu, page = PL.pause(g)
    texts = [t for _, t in PL.items(g, menu)]
    way = texts[pause_way(g, page)]
    check("pause page %02X: its way out is 'Herausforderungen'" % page, way == TEXT[P.TXT_CH_RETURN], repr(texts[:8]))
    print("-- pause page %02X" % page)
    for t in texts:
        print("   ", t[:160])
    g.shot(os.path.join(out, "7_pause.png"))
    got, preset = PL.lines(g, menu), i32(g, P.CH_PRESET)
    name = preset_name(preset if preset >= 0 else i32(g, P.CH_SET) ^ P.CH_PRESET_MIX)           # (a tuning set of a daily one: its Mix)
    plain = lambda n, *args: C.untag(TEXT[n] % args if args else TEXT[n])
    seed = g.u32(P.CH_SEED0)
    track, st, share, char, values = python_draw(g)
    if daily:
        day = i32(g, P.CH_DAY)
        best = time_text(week_time(day))
        head = "%s: %s, %s %s" % (w("Tägliche Herausforderung"), date_text(day), w("Vorlage") + ":", name)
        check("pause: the best time in gold (the shortened stretch)", "<color %s>%s%s</color>" % (P.CH_MEDAL_COLORS[0], best, P.medal_stars(0)) in texts[-1], repr(texts[-1]))
        best = "%s %s%s" % (w("Bestzeit") + ":", best, P.medal_stars(0))
    else:
        head = "%s, %s %s" % (plain(P.TXT_CH_DRAW_SEED, seed // 1000, seed % 1000), w("Vorlage") + ":", name)
        best = "%s %s" % (w("Bestzeit") + ":", w("noch keine Zeit"))
        check("pause: the draw is that of the seed", (drawn["track"], drawn["char"], drawn["values"]) == (track, char, values))
    medals = struct.unpack("<3f", g.read(P.CH_MEDALS, 12))
    check("pause: the name and the preset, the top speed, a gap, the best time, the medal times, nothing else",
          len(got) == 4 and PL.gap_at(g, menu) == 2 and got[0] == head and got[1].startswith(w("Top speed") + ": ") and got[1].endswith(" km/h") and got[2] == best
          and got[3] == ", ".join("%s: %s" % (w(n), time_text(m)) for n, m in zip(("Gold", "Silber", "Bronze"), medals)), repr((got, head, best)))


def main():
    build, out = sys.argv[1], sys.argv[2]
    daily = "--random" not in sys.argv
    os.makedirs(out, exist_ok=True)
    use_words(build)
    exe = os.path.join(T.GAME, "ch_flow.exe")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    T.restore()
    for f in os.listdir(T.PH):
        if f.startswith("daily-"):
            os.remove(os.path.join(T.PH, f))
    g = G.Game(exe)
    try:
        run(g, out, daily)
    finally:
        g.kill()
        time.sleep(1.0)
        gametexts.restore(kept_texts)
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith("daily-"):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in results if not ok]
    print("%d checks, %d failed%s" % (len(results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


def ch_stats(g):
    """The stats' challenges and medals: (challenges, gold, silver, bronze, none)."""
    return struct.unpack("<5i", g.read(g.gp + P.ST["ch"], 20))


def run(g, out, daily):
    if "--tuned" in sys.argv:            # a player with own tuning values, marked, and 200 cc on Insel
        g.write(g.gp + P.TUNE_VALUES, struct.pack("<8i", 205, 300, 125, 75, 150, 125, 250, 125))
        for mark, magic in ((P.TUNE_MARK, P.TUNE_MAGIC), (P.VALUES8_MARK, P.VALUES8_MAGIC), (P.OPP_MARK, P.OPP_MAGIC)):
            g.write(g.gp + mark, struct.pack("<I", magic))   # the markers of a save from 1.9 on
        g.r.gp_i32(0x10, 3)
        g.r.gp_i32(0x20, 2)
        g.r.gp_i32(0x58, 5)
    own = settings_of(g)
    if g.u32(g.gp + P.TUNE_MARK) != P.TUNE_MAGIC:
        # a save from before the tuning class: the first draw gives the values their defaults
        # (tune_defaults), as the tuning page does
        own["values"] = tuple(row[3] for row in P.TUNE_ROWS[:P.PRESET_VALUES])
    print("player's settings:", own)
    # 1. page 4
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    show(g, "race mode")
    its = C.items(g)
    check("page 4 item 3 is the button 'Herausforderung'", len(its) > 3 and its[3][0] == 1 and w("Herausforderung") in its[3][2],
          repr(its[3] if len(its) > 3 else None))
    check("page 4 item 0 is the tab of one player", its[0][0] == 1 and w("1 Spieler") in its[0][2], repr(its[0]))
    g.shot(os.path.join(out, "1_mode.png"))
    # 2. the challenge page and the draw
    press(g, P.MODE_ITEM_CH)
    check("'Herausforderung' opens the tab Level, the first level drawn (1.14)", (g.menu_state(), i32(g, P.CH_ACTIVE), g.u32(P.CH_LEVEL)) == (P.PAGE_LV, 1, 1), "page %02X" % g.menu_state())
    draw(g, P.CH_ITEM_DAILY)
    check("Täglich: page 32h", g.menu_state() == P.PAGE_WK, "page %02X" % g.menu_state())
    show(g, "challenge page")
    g.shot(os.path.join(out, "2_page.png"))
    now_day = int((time.time() + 11644473600) // 86400)
    check("the tab Täglich with today's challenge drawn (1.14)",
          (i32(g, g.menu + 0x148), i32(g, P.CH_ACTIVE), i32(g, P.CH_DAY)) == (on_page(g, P.CH_ITEM_DAILY), 1, now_day),
          "sel %d active %d day %d" % (i32(g, g.menu + 0x148), i32(g, P.CH_ACTIVE), i32(g, P.CH_DAY)))
    draw(g, P.CH_ITEM_DAILY if daily else P.CH_ITEM_RANDOM)
    show(g, "after the draw")
    g.shot(os.path.join(out, "3_draw.png"))
    active, start, length = i32(g, P.CH_ACTIVE), f32(g, P.CH_START), f32(g, P.CH_LEN)
    day = i32(g, P.CH_DAY)
    seed0 = P.challenge_daily_seed(day) if daily else None
    now_day = int((time.time() + 11644473600) // 86400)
    if daily:
        check("the day is today (UTC)", day == now_day, "%d / %d" % (day, now_day))
    drawn = settings_of(g)
    check("a draw arms the challenge", active == 1)
    check("the selection stays on the tab after the draw (1.14)",
          i32(g, g.menu + 0x148) == on_page(g, P.CH_ITEM_DAILY if daily else P.CH_ITEM_RANDOM))
    check("class 5, time trial, 60 FPS physics", drawn["class"] == 5 and drawn["mode"] == 0
          and drawn["phys"] >> 8 == P.PHYS_MAGIC, str(drawn))
    if daily:
        track, st, share, char, values = P.challenge_draw(seed0, day)
        check("the draw matches challenge_draw()", (drawn["track"], drawn["char"], drawn["values"]) == (track, char, values)
              and abs(start - st) < 1e-6 and abs(length - share) < 1e-6,
              "game %s / %.4f / %.4f, python %s / %.4f / %.4f" % ((drawn["track"], drawn["char"], drawn["values"]), start, length,
                                                                (track, char, values), st, share))
    else:
        lo, step = P.CH_LEN_TAB[drawn["track"] + 8 * (P.challenge_short(g.u32(P.CH_SEED0)) is not None)]
        check("a random draw has the values of the preset and the driver chosen, its length is one of the track's 250",
              (drawn["char"], drawn["values"]) == python_draw(g)[3:]
              and lo - 1e-6 <= length <= lo + 249 * step + 1e-6, "%.4f" % length)
    lines = [s for t, _, s in C.items(g) if t == 0]
    check("the page shows the draw", any((date_text(day) if daily else P.challenge_seed_text(g.u32(P.CH_SEED0))) in s for s in lines) and (daily or any(w("Fahrer") + ":" in s for _, _, s in C.items(g))) and any(w("Vorlage") + ":" in s for _, _, s in C.items(g)))
    medals = medals_check(g, seed0 if daily else g.u32(P.CH_SEED0), "draw", day)
    mline = next((s for s in lines if ":" in s and all(w(n) in s for n in ("Gold", "Silber", "Bronze"))), "")   # without colour tags; not the counts above the list
    check("the page shows the medal times", all(w(n) + " " + time_text(m) in mline
                                                for n, m in zip(("Gold", "Silber", "Bronze"), medals)), repr(mline))
    if daily:
        check("no time yet today", f32(g, P.CH_BEST) == 0.0 and week_time(day) == 0.0)
    if not daily and "--draws" in sys.argv:
        many_draws(g, int(sys.argv[sys.argv.index("--draws") + 1]))
        drawn = settings_of(g)
        start, length = f32(g, P.CH_START), f32(g, P.CH_LEN)
    # 3. the race
    sfile = os.path.join(T.GAME, "settings.dat")
    n0 = g.init_count()
    press(g, on_page(g, P.CH_ITEM_NEXT), wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.5)
    check("'Weiter' starts the race", g.init_count() != n0)
    saved = settings_in_file(sfile)
    check("settings.dat holds the player's settings at the race start", saved == own,
          "file %s" % saved)
    check("GameParameters hold the challenge in the race", settings_of(g) == drawn,
          "race %s, draw %s" % (settings_of(g), drawn))
    g.write(P.CH_LEN, struct.pack("<f", 0.006))     # 8..20 m: the test does not steer, a bend may follow
    cm = g.u32(0x5E8520)
    t0 = time.time()
    while f32(g, cm + 0x20) <= 0.0 and time.time() - t0 < 60:
        time.sleep(0.05)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    time.sleep(0.3)
    g.shot(os.path.join(out, "4_race.png"))
    # the power can of every challenge: held after the start, fired with the fire key (the
    # game's input code writes the byte every frame, so the test writes it in a tight loop)
    car = g.car()
    held, active = struct.unpack("<2i", g.read(car + P.CAR_HELD_POWERUP, 8))
    check("the player holds a power can after the start", held == P.POWERUP_CAN, "held %d, active %d" % (held, active))
    ctl = g.u32(car + 0x1F4)
    t0 = time.time()
    while i32(g, car + P.CAR_HELD_POWERUP + 4) != P.POWERUP_CAN and time.time() - t0 < 3.0:
        for _ in range(50):
            g.write(ctl + 0x22, b"\x01")         # the controller's fire key (Car::Update 0x433113)
    held, active = struct.unpack("<2i", g.read(car + P.CAR_HELD_POWERUP, 8))
    check("the fire key fires the can (active 7, held none)", (held, active) == (-1, P.POWERUP_CAN),
          "held %d, active %d" % (held, active))
    g.shot(os.path.join(out, "4a_can.png"))
    ok, state = finish_state(g)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
    check("the stretch is finished", ok)
    if not ok:
        return
    run_time = f32(g, g.gp + P.PHANTOM_RUN + 0x58)
    check("the run has a time", 0.1 < run_time < 60, "%.2f s" % run_time)      # 8..20 m, with the can
    st1 = ch_stats(g)                       # (the fixture's stats block starts new at the first run)
    time.sleep(1.0)
    texts = overlay_texts(g)
    print("-- result overlay:", texts)
    g.shot(os.path.join(out, "4b_result.png"))
    check("result overlay: gold (the shortened stretch is far below it), a new best time", result_lines(g, "result overlay") == 0 and i32(g, P.CH_NEWBEST) == 1)
    check("... no lap lines, no 'Gesamt'", not any("Runde" in t or "Gesamt" in t for t in texts), repr(texts))
    line = [t for t in texts if w("Spitze") + ":" in t]
    check("result overlay: the line of the race below (top speed, average, crashes; no power-ups)",
          len(line) == 1 and w("Power-ups") not in line[0] and w("Unfälle") + ":" in line[0], repr(texts))
    check("a medal: the driver cheers (car state 3: winner.anm, 'RACE_finish')", state == 3, "state %s" % state)
    st = struct.unpack("<5I", g.read(g.gp + P.ST["ch"], 20))                 # ch, gold, silver, bronze, none (1.12)
    check("stats: one challenge, one gold medal, the achievement 'Gold!'", st == (1, 1, 0, 0, 0)
          and g.u32(g.gp + P.ST["ach"]) >> P.ACH["gold"] & 1 == 1, repr(st))
    if daily:
        check("stats: a daily streak of 1 and one day with gold",
              (i32(g, g.gp + P.ST["streak"]), i32(g, g.gp + P.ST["beststreak"]), i32(g, g.gp + P.ST["dgold"])) == (1, 1, 1))
    page = g.select(0)
    check("result 'Weiter' leads to the result list (no name entry)", page == 0x0F, "page %s" % page)
    time.sleep(1.0)
    texts = overlay_texts(g)
    print("-- result list:", texts)
    g.shot(os.path.join(out, "4d_list.png"))
    result_lines(g, "result list")
    check("result list: the buttons, the result lines and the title 'Herausforderung', no highscore table",
          texts[:way_out(g) + 1] == ["Rennen wiederholen", w("Speichern"), *([TEXT[P.TXT_CH_NEXT_LOCKED + P.TXT_CH_NEXT_DAY], ""] if daily else []), TEXT[P.TXT_CH_RETURN]]
          and any(w("Herausforderung") in t for t in texts)
          and not any("Rang" in t or "Highscore" in t or "Spieler" in t for t in texts), repr(texts))
    phantom = os.path.join(T.PH, "daily-%d.mhk2" % day)
    if daily:
        check("the phantom of the day is saved", os.path.exists(phantom))
        best = week_time(day)
        check("the best time of the day is kept in the file of the weeks", abs(best - run_time) < 1e-4, "%.2f (run %.2f)" % (best, run_time))
    else:
        check("a random challenge keeps its run as chal-current.mhk2 (1.12), no daily file",
              os.path.exists(os.path.join(T.PH, "chal-current.mhk2"))
              and not any(f.startswith("daily-") for f in os.listdir(T.PH)))
    # 4b. "Rennen wiederholen": the same stretch from its start again. Daily: with medal times below
    # any run, the result says "no medal" and gives the bronze time. Random: gold below the run,
    # silver and bronze above it: silver with the gold time (1.12)
    g.write(P.CH_MEDALS, struct.pack("<3f", 0.1, 0.2, 0.3) if daily else struct.pack("<3f", 0.1, 999.0, 999.5))
    g.select(0)
    time.sleep(4.0)
    car = g.car()
    prog = f32(g, car + 0x224)
    check("'Rennen wiederholen' starts at the challenge's start again", abs(prog - start) < 0.003 and f32(g, P.CH_DONE) < 0.003,
          "progress %.4f (start %.4f), done %.4f" % (prog, start, f32(g, P.CH_DONE)))
    t0 = time.time()
    while g.race_time() <= 0.0 and time.time() - t0 < 30:
        time.sleep(0.05)
    time.sleep(0.3)
    check("'Rennen wiederholen' gives the power can again", i32(g, g.car() + P.CAR_HELD_POWERUP) == P.POWERUP_CAN,
          "held %d" % i32(g, g.car() + P.CAR_HELD_POWERUP))
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    car, t0 = g.car(), time.time()              # fire it as in the first run (the test does not steer)
    ctl = g.u32(car + 0x1F4)
    while i32(g, car + P.CAR_HELD_POWERUP + 4) != P.POWERUP_CAN and time.time() - t0 < 3.0:
        for _ in range(50):
            g.write(ctl + 0x22, b"\x01")
    ok, state = finish_state(g)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
    check("the repeated stretch is finished", ok)
    if not ok:
        return
    st2 = ch_stats(g)
    check("stats: the repeated run counts no second challenge and no second medal (best run only)",
          (st2[0], sum(st2[1:])) == (st1[0], sum(st1[1:])), "%r -> %r" % (st1, st2))
    time.sleep(1.0)
    texts = overlay_texts(g)
    print("-- result overlay, second run:", texts)
    g.shot(os.path.join(out, "4c_result_again.png"))
    won = result_lines(g, "result overlay, second run")
    if daily:
        check("result overlay: no medal", won == 3, str(won))
        check("no medal: no cheering (car state 4, 'RACE_failure')", state == 4, "state %s" % state)
    else:
        check("result overlay: silver", won == 1, str(won))
        check("silver: the driver cheers (car state 3)", state == 3, "state %s" % state)
    if daily:
        run2 = f32(g, g.gp + P.PHANTOM_RUN + 0x58)
        best = week_time(day)
        check("second run: a new best time only when faster", (i32(g, P.CH_NEWBEST) == 1) == (run2 < run_time) and best == min(run_time, run2),
              "runs %.3f / %.3f, best %.3f" % (run_time, run2, best))
    check("again the result list", g.select(0) == 0x0F)
    if not daily:
        # 4c. "Speichern" on the result list (1.12): the list file gets the challenge with its best
        # time, the run becomes chal-<seed>-<preset>.mhk2
        menu = g.overlay()
        g.write(menu + 0x148, struct.pack("<i", 1))
        g.write(MENU_INJ + 4, struct.pack("<f", 1.0))
        time.sleep(1.0)
        texts = overlay_texts(g)
        check("result list: 'Speichern' becomes 'Gespeichert'", w("Gespeichert") in texts[1], repr(texts[:3]))
        seed = g.u32(P.CH_SEED0)
        lst = os.path.join(T.GAME, P.STR_CHL_FILE)
        raw = open(lst, "rb").read() if os.path.exists(lst) else b""
        best = f32(g, P.CH_BEST)
        check("the list file holds the challenge: day 0, its seed, its best time",
              len(raw) == P.CHL_ENTRY and struct.unpack_from("<IIf", raw) == (0, seed, best) and best > 0,
              "%d bytes, %r, best %.2f" % (len(raw), struct.unpack_from("<IIf", raw) if raw else None, best))
        ph = os.path.join(T.PH, "chal-%d-%d.mhk2" % (seed, i32(g, P.CH_PRESET)))
        check("its phantom chal-<seed>-<preset>.mhk2 is the run kept", os.path.exists(ph)
              and open(ph, "rb").read() == open(os.path.join(T.PH, "chal-current.mhk2"), "rb").read())
        check("CH_SAVED = 0", i32(g, P.CH_SAVED) == 0)
    # 5. back to the challenges, then out of them
    page, same = leave(g)
    check("back on the challenge page, the same challenge drawn", page == (P.PAGE_WK if daily else P.PAGE_CH) and same, "page %02X, %r" % (page, drawn_now(g)))
    check("... with its values", settings_of(g) == drawn, "%s, draw %s" % (settings_of(g), drawn))
    show(g, "back from the race")
    g.shot(os.path.join(out, "4e_back.png"))
    check("'Zurück' leads to page 4", to_main(g) == P.PAGE_MODE)
    check("the challenge is off", i32(g, P.CH_ACTIVE) == 0)
    check("the player's settings are back", settings_of(g) == own, str(settings_of(g)))
    if not daily:
        # 7. a new random draw, its race and the pause page
        g.page(P.PAGE_MODE)
        time.sleep(0.5)
        press(g, P.MODE_ITEM_CH)
        draw(g, P.CH_ITEM_RANDOM)
        drawn = settings_of(g)
        start, length = f32(g, P.CH_START), f32(g, P.CH_LEN)
        n0 = g.init_count()
        press(g, on_page(g, P.CH_ITEM_NEXT), wait=0.2)
        t0 = time.time()
        while g.init_count() == n0 and time.time() - t0 < 90:
            time.sleep(0.5)
        check("the race of the new draw starts", T.wait_racing(g))
        time.sleep(1.0)
        pause_check(g, out, False, drawn, start, length)
        return
    # 6. the daily challenge again: best time, ghost
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    press(g, P.MODE_ITEM_CH)
    draw(g, P.CH_ITEM_DAILY)
    show(g, "daily again")
    g.shot(os.path.join(out, "5_daily_again.png"))
    best = week_time(day)
    gold = ["<color %s>%s</color>" % (P.CH_MEDAL_COLORS[0], s) for s in (time_text(best), P.medal_stars(0).strip())]
    raw = [t for k, t in PL.items(g, g.menu) if k == 0]             # with the colour tags
    check("the best time of the day in its row, in gold with its stars (the shortened stretch)", all(any(s in t for t in raw) for s in gold), repr(raw))
    check("the same draw again", settings_of(g) == drawn, "now %s, first %s" % (settings_of(g), drawn))
    n0 = g.init_count()
    press(g, on_page(g, P.CH_ITEM_NEXT), wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.5)
    time.sleep(3.0)
    check("the race loads the phantom of the day", g.read(g.gp + 0x54, 1)[0] == 1)
    gc = ghost_char(g)
    check("the phantom drives the challenge's character", gc == drawn["char"], "phantom %s, draw %d" % (gc, drawn["char"]))
    g.shot(os.path.join(out, "6_ghost.png"))
    check("the race runs", T.wait_racing(g))
    time.sleep(1.0)
    # 7. the pause page
    pause_check(g, out, True, drawn, start, length)


if __name__ == "__main__":
    main()
