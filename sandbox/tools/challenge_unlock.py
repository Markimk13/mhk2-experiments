"""The challenges open step by step (1.14, payload/challenge_unlock.py) in a sandbox game: the button, the tabs, "Speichern", "Seed eingeben", the months,
what two players can draw and choose, the line above the tabs, the intro page, old saves. No keyboard, focus or mouse. Each part about a minute.
usage: challenge_unlock.py <build dir> <out dir> [stages] [two] [two3] [intro] [won] [ach] [ach3]     (German or English build; MHK2_LANG for another language)

stages  no championship, then 0, 8, 16, 24, 32, 40 levels with bronze, "Alles freigeschaltet" on and off: every page, against model.challenge_stage.
two, two3  the first three stages and the others for two players: the levels drawn, the offers, the presets of the row, the chance of a Mix.
intro   the page after championship 2 of 150 cc, once; none for who has driven challenges, whose open parts are not new; a save without the marker.
won     level 1.8 driven to bronze: the line on the result page, the tab behind it.
ach, ach3  the achievements of the challenges: "?" until they are possible; "Alle Level geschafft" not by a look.
last       the medal of the 48th level: "Alle Level geschafft".
"""
import os
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_flow as F
import challenge_levels as L
import challenge_tabs as TB
import challenge_two as TWO
import classtest as C
import doc_shots as D
import gametexts
import ghostlib as G
import ghosttest as T
from mhk2patch import kana, model

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
OUT = [""]
TABS = (P.PAGE_LV, P.PAGE_WK, P.PAGE_CH, P.PAGE_CHL)            # in the order of CH_TAB_*
SAVES = os.path.join(T.GAME, P.STR_CHL_FILE)


def shot(g, name):
    time.sleep(0.35)
    g.shot(os.path.join(OUT[0], name + ".png"))


def km(g, name, k=0):
    return i32(g, C.km_field(name, C.MOUSE_EXE) + 4 * k)


def put(g, level=5, medals=0, done=0, free=False, saves=()):
    """A player with this class and bronze in the first levels, on the page of the race modes."""
    L.put_file(L.FILE, [L.level_entry(k, 3) for k in range(medals)]) if medals else os.path.exists(L.FILE) and os.remove(L.FILE)
    L.put_file(SAVES, [D.entry(*e) for e in saves]) if saves else os.path.exists(SAVES) and os.remove(SAVES)
    g.write(g.gp + 0xFD08, struct.pack("<i", level))
    g.write(g.gp + P.TOUR_MARK, struct.pack("<4I", P.TOUR_MAGIC, P.TOUR_STEPS, P.TOUR_DONE_START | done, 0))
    g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", P.UNLOCK_MAGIC if free else 0))
    g.write(C.km_field("km_mode2", C.MOUSE_EXE), bytes(4))
    g.write(C.km_field("km_lvlist", C.MOUSE_EXE), bytes(4))
    g.page(0)
    time.sleep(0.3)
    g.page(P.PAGE_MODE)
    time.sleep(0.5)


def items(g):
    """The page's items (type, y, text); in Japanese a byte is a kana."""
    its = C.items(g, raw=True)
    if gametexts.language(T.GAME) != "ja":
        return its
    return [(ty, y, kana.unpack(b"".join(c.encode("latin-1" if "\x80" <= c < "\xA0" else "cp1252") for c in s))) for ty, y, s in its]


def item(g, k):
    """(type, text without tags, grey)"""
    ty, _, s = items(g)[k]
    return ty, C.untag(s).strip(), P.BUTTON_GREY in s


def at_y(g, y):
    return [C.untag(s).strip() for _, yy, s in items(g) if round(yy) == y]


def text(n):
    return C.untag(F.TEXT[n]).strip()


def done(g):
    return g.u32(g.gp + P.TOUR_DONE) >> P.CH_STAGES[0]


def news(stage, seen, free):
    if free:
        return []
    if stage and not seen >> stage - 1 & 1:
        return [text(P.TXT_CHU_NEW0 + stage - 1)]
    return [text(P.TXT_CHU_WHY0 + stage)] if stage < 5 else []


def tabs_are(g, name, page, stage, free):
    its = items(g)
    tab0 = P.CH_ITEM_LEVEL if page == P.PAGE_CH else P.CHL_ITEM_TAB0
    seed = P.CH_ITEM_SEED if page == P.PAGE_CH else P.CHL_ITEM_SEED
    want = [stage >= (0, 1, 3, 2)[k] for k in range(4)]
    got = [its[tab0 + k][0] == 1 for k in range(4)]
    grey = [P.BUTTON_GREY in its[tab0 + k][2] for k in range(4)]
    xs = [f32(g, g.u32(g.menu + 0x134) + (tab0 + k) * P.MENU_ITEM_SIZE + 0x24) for k in range(4)]
    check("%s: the tabs open %s" % (name, want), got == want and grey == [not w for w in want], repr((got, grey)))
    check("... side by side, the locked ones too", all(b - a > 40 for a, b in zip(xs, xs[1:])), repr(xs))
    check("... 'Seed eingeben' %s" % ("open" if stage >= 4 else "grey"), (its[seed][0] == 1, P.BUTTON_GREY in its[seed][2]) == (stage >= 4, stage < 4), repr(its[seed]))
    got = at_y(g, P.CH_Y_NEWS)
    check("... the line above the tabs", got == news(stage, done(g), free), "%r, wanted %r" % (got, news(stage, done(g), free)))


def stages(g):
    put(g, level=2)
    ty, s, grey = item(g, P.MODE_ITEM_CH)
    check("before championship 2 of 150 cc: 'Herausforderung' grey, with the reason", ty == 0 and grey and at_y(g, P.MODE_Y_WHY) == [text(P.TXT_CHU_OFF)], repr((ty, s, at_y(g, P.MODE_Y_WHY))))
    shot(g, "mode_locked")
    way = []
    for _ in range(5):
        way.append(C.sel(g))
        TB.key(g, "down")
    check("... the keys go past it", P.MODE_ITEM_CH not in way and P.MODE_ITEM_BACK in way, repr(way))
    for free in (False, True):
        for stage, medals in enumerate((0, 8, 16, 24, 32, 40)):
            if free and stage:
                break
            put(g, level=2 if free else 3, medals=medals, free=free)
            name = "free" if free else "stage%d" % stage
            stage = 5 if free else stage
            check("%s: 'Herausforderung' is a button, no reason" % name, item(g, P.MODE_ITEM_CH)[0] == 1 and not at_y(g, P.MODE_Y_WHY), repr(item(g, P.MODE_ITEM_CH)))
            press(g, P.MODE_ITEM_CH, wait=0.6)
            check("%s: the page of the levels" % name, g.menu_state() == P.PAGE_LV, "%02X" % g.menu_state())
            shot(g, name + "_level")
            tabs_are(g, name, P.PAGE_LV, stage, free)
            save = item(g, P.CHL_ITEM_DELETE)
            check("... 'Speichern' %s" % ("open" if stage >= 2 else "grey"), (save[0] == 1, save[2]) == (stage >= 2, stage < 2) and save[1] == text(P.TXT_CH_SAVE), repr(save))
            # Q / E round the tabs that are open
            seq = []
            for _ in range(sum(stage >= n for n in (0, 1, 3, 2))):
                TB.tap(g, 1 << 9)
                seq.append(g.menu_state())
                if len(seq) < 4 and g.menu_state() != P.PAGE_LV:
                    tabs_are(g, "%s, page %02X" % (name, g.menu_state()), g.menu_state(), stage, free)
                    if stage in (1, 2, 3):
                        shot(g, "%s_%02X" % (name, g.menu_state()))
            want = [TABS[k] for k in range(4) if stage >= (0, 1, 3, 2)[k]]
            check("%s: E goes through the open tabs" % name, seq == want[1:] + want[:1], repr(["%02X" % s for s in seq]))
            check("%s: what was used is not new any more%s" % (name, ", nothing while all is free" if free else ""), done(g) == (0 if free else sum(1 << n - 1 for n in (1, 2, 3) if stage >= n)), bin(done(g)))
            # the months
            time.sleep(0.2)
            L.to_list(g, 1)
            med = L.medals_of(g, 24)
            check("%s: this month %s" % (name, "open" if stage >= 5 else "locked"), med == [0 if stage >= 5 else P.LV_LOCKED] * 24, repr(med))
            if stage < 5:
                check("... with its reason", at_y(g, P.CH_Y_MEDALS) == [text(P.TXT_LV_WHY) % (5, 8)], repr(at_y(g, P.CH_Y_MEDALS)))
            if stage in (0, 5):
                shot(g, name + "_month")
            L.to_list(g, 0)
    # the switch off again: as the levels say
    put(g, level=3, medals=8)
    press(g, P.MODE_ITEM_CH, wait=0.6)
    tabs_are(g, "'Alles freigeschaltet' off again", P.PAGE_LV, 1, False)
    # what was there stays: saved challenges keep their tab, a bit its stage
    put(g, level=2, medals=0, done=1 << P.TOUR_CH, saves=D.SAVED)
    press(g, P.MODE_ITEM_CH, wait=0.6)
    its = items(g)
    check("saved challenges from before: their tab and 'Speichern' stay open, no other", [its[P.CHL_ITEM_TAB0 + k][0] for k in range(4)] == [1, 0, 0, 1] and item(g, P.CHL_ITEM_DELETE)[0] == 1, repr(its[P.CHL_ITEM_TAB0:P.CHL_ITEM_TAB0 + 4]))
    shot(g, "old_saved")
    put(g, level=3, medals=16)
    press(g, P.MODE_ITEM_CH, wait=0.6)
    press(g, P.CHL_ITEM_TAB0 + P.CH_TAB_LIST, wait=0.6)
    check("an empty list without 'Seed eingeben': 'Zurück' is selected below", item(g, P.CHL_ITEM_SEED)[0] == 0 and g.menu_state() == P.PAGE_CHL, repr(C.sel(g)))
    TB.key(g, "down")
    check("... and down from the tab goes there", C.sel(g) == P.CHL_ITEM_BACK, repr(C.sel(g)))
    shot(g, "empty_list")


def two(g, only=(0, 1, 2)):
    for stage in only:
        medals = 8 * stage
        put(g, level=3, medals=medals)
        g.write(C.km_field("km_tpseed", C.MOUSE_EXE), bytes(4))
        TWO.open_tab(g)
        out = model.challenge_presets_out(stage)
        allowed = [k for k in P.CH_PRESETS if not out >> k & 1]
        seeds, offered = set(), set()
        for _ in range(25):
            press(g, TWO.MID, wait=0.12)
            seeds.add(km(g, "km_tpseed"))
            offered |= set(g.read(C.km_field("km_offers", C.MOUSE_EXE), 3))
        all_levels = {seed: k for k, (seed, _) in enumerate(P.CH_LEVEL_KEYS)}
        places = [all_levels.get(s, 99) for s in seeds]
        n = model.challenge_two_levels(stage)
        check("stage %d: two players draw from %d levels" % (stage, n), all(p < n or (p == 99 and n == P.LV_ALL) for p in places) and len(places) > 8 and max(places) >= min(n, 48) // 2, repr(sorted(places)))
        check("... the offers", {p for p in offered if p < P.CH_PRESET_MIX} <= set(allowed) and (stage >= 3 or max(offered) < P.CH_PRESET_MIX) and len(offered) > 5, repr(sorted(offered)))
        shot(g, "two_stage%d" % stage)
        got = at_y(g, P.CH_Y_NEWS)
        check("... why 'Seed eingeben' is grey", got == ([text(P.TXT_CHU_WHY0 + 3)] if stage < 4 else []), repr(got))
        TWO.rules(g)
        its = items(g)
        check("... 'Mix-Chance' on 'Regeln'", (its[P.TR_ITEM_CHANCE][0] == 3) == (stage >= 3 and i32(g, g.gp + P.TP_SET) & 0xFF == 1), repr(its[P.TR_ITEM_CHANCE]))
        if stage in (0, 3):
            shot(g, "rules_stage%d" % stage)
        press(g, P.TR_ITEM_BACK, wait=0.5)
        # all presets: once round the row
        old = g.u32(g.gp + P.TP_SET)
        g.write(g.gp + P.TP_SET, struct.pack("<I", P.TP_SET_DEFAULT & ~0xFF))
        TWO.open_tab(g) if g.menu_state() != P.PAGE_TP else None
        press(g, TWO.MID, wait=0.3)
        row = []
        for _ in range(24):
            g.write(g.menu + 0x148, struct.pack("<i", P.TP_ITEM_OFFER0))
            g.write(TB.O.MENU_INJ + 4 * TB.O.KEYS["right"], struct.pack("<f", 1.0))
            time.sleep(0.2)
            row.append(i32(g, P.CH_PRESET))
        want = {k for k in range(P.CH_N_NAMED) if not out >> k & 1}
        check("... the row of all presets: %d of them%s" % (len(want), "" if out else " and a Mix"), {p for p in row if p < P.CH_PRESET_MIX} == want and (max(row) >= P.CH_PRESET_MIX) == (not out), repr(row))
        g.write(g.gp + P.TP_SET, struct.pack("<I", old))


def two3(g):
    two(g, (3, 4, 5))


def page(g):
    g.write(C.km_field("km_tseen", C.MOUSE_EXE), bytes(4))
    g.page(0)
    time.sleep(0.6)
    return g.menu_state()


def bits(g):
    return g.u32(g.gp + P.TOUR_DONE), g.u32(g.gp + P.TOUR_PEND)


def intro(g):
    def start(level, ch, medals=0, mark=P.TOUR_MAGIC):
        put(g, level=level, medals=medals)
        g.write(g.gp + P.TOUR_DONE, struct.pack("<I", P.TOUR_DONE_START))
        g.write(g.gp + P.ST["ch"], struct.pack("<I", ch))
        g.write(g.gp + P.TOUR_MARK, struct.pack("<I", mark))
        return page(g)
    check("150 cc: no page", start(2, 0) == 0)
    st = start(3, 0)
    check("championship 2 of 150 cc won: the page of the challenges", st == P.PAGE_TOUR and km(g, "km_tour") == P.TOUR_CH, "%02X %r" % (st, km(g, "km_tour")))
    shot(g, "intro")
    press(g, 0, wait=0.5)
    check("... once", g.menu_state() == 0 and page(g) == 0)
    st = start(3, 5, 24)
    check("challenges driven before: no page, nothing is new", st == 0 and bits(g)[0] >> P.TOUR_CH & 63 == 0b001111 and bits(g)[1] == 0, repr((st, [hex(b) for b in bits(g)])))
    st = start(2, 5, 8, 0)
    check("a save without the marker, challenges driven in 150 cc: they stay open", bits(g)[0] >> P.TOUR_CH & 63 == 0b000011, repr([hex(b) for b in bits(g)]))
    st = start(5, 0, 0, 0)
    check("... with the tuning class and none driven: the page comes", bits(g)[0] >> P.TOUR_CH & 63 == 1 and (st, km(g, "km_tour")) == (P.PAGE_TOUR, P.TOUR_CH), repr((st, [hex(b) for b in bits(g)])))


def won(g):
    put(g, level=3, medals=7)
    press(g, P.MODE_ITEM_CH, wait=0.6)
    check("the next level to do is 1.8", km(g, "km_lvsel") == 7, repr(km(g, "km_lvsel")))
    check("the race of level 1.8", L.start(g))
    g.write(P.CH_LEN, struct.pack("<f", 0.006))
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    ok, _ = F.finish_state(g)
    g.write(G.INJECT, bytes(12))
    time.sleep(0.4)
    shot(g, "won_result")
    want = text(P.TXT_CHU_WON0) % (2, 1)
    got = [C.untag(s).strip() for s in F.overlay_texts(g)]
    F.result_lines(g, "the result page")
    check("the result page: a new medal, and Täglich", ok and want in got, repr(got))
    g.select(0)
    time.sleep(0.8)
    shot(g, "won_list")
    F.leave(g)
    time.sleep(0.5)
    shot(g, "won_back")
    tabs_are(g, "back on the page", P.PAGE_LV, 1, False)


def ach(g, only=(0, 1, 2)):
    import ach_lists_test as A
    import stats_test as S
    for stage in only:
        put(g, level=3, medals=8 * stage)
        g.write(g.gp + P.ST["ach"], bytes(8))
        g.page(P.PAGE_STATS)
        time.sleep(0.4)
        hidden = []
        for key in P.ACH_CHALLENGES:
            A.page(g, key)
            names = [s for _, _, s in S.items(g)]
            hidden += [key] if P.TEXTS[F.LANG[0]]["ach"][key][0] not in " ".join(names) else []
        want = [k for k in P.ACH_CHALLENGES if P.ACH_NEED[k] > P.TOUR_CH + stage]
        check("stage %d: hidden %s" % (stage, ", ".join(want) or "none"), hidden == want, repr(hidden))
        if stage == 0:
            A.page(g, "lvall")
            shot(g, "ach_stage0")
    if only[0] == 0:
        return
    put(g, level=3, medals=48)
    A.page(g, "lvall")
    shot(g, "ach_all")
    check("48 levels with bronze: a look gives no achievement (they stay away after 'Erfolge zurücksetzen')", S.ach_bits(g) == 0, "%x" % S.ach_bits(g))


def last(g):
    """The medal of the 48th level."""
    import stats_test as S
    put(g, level=3, medals=47)
    g.write(g.gp + P.ST["ach"], bytes(8))
    press(g, P.MODE_ITEM_CH, wait=0.6)
    check("the next level to do is 6.8", km(g, "km_lvsel") == 47, repr(km(g, "km_lvsel")))
    check("the race of level 6.8", L.start(g) and not S.has(g, "lvall"))
    g.write(P.CH_LEN, struct.pack("<f", 0.006))
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    ok, _ = F.finish_state(g)
    g.write(G.INJECT, bytes(12))
    time.sleep(0.4)
    check("its medal: 'Alle Level geschafft', no Goldsammler", ok and S.has(g, "lvall") and not S.has(g, "lv48"), "%x" % S.ach_bits(g))
    shot(g, "last_result")


def ach3(g):
    ach(g, (3, 4, 5))


def main():
    build, out = sys.argv[1], sys.argv[2]
    OUT[0] = out
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    os.makedirs(out, exist_ok=True)
    F.use_words(build)
    L.LAB.update(F.labels(build))
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"],
                   check=True, stdout=subprocess.DEVNULL)
    kept = gametexts.install(build, T.GAME)
    try:
        for part in sys.argv[3:] or ("stages", "two", "two3", "intro", "won", "ach", "ach3", "last"):
            T.restore()
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                print("--", part, flush=True)
                globals()[part](g)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        gametexts.restore(kept)
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
