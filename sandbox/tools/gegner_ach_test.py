"""The achievements of the settings of "Gegner" (1.14, #41 point 6) in a sandbox game (no keyboard,
focus or mouse). Belongs in sandbox/tools/.

usage: gegner_ach_test.py <build dir> <out dir> [part ...]

parts (default all): rival pros david hundred reset look
- rival: Kopf an Kopf. Races won (places written, finish forced) against one computer kart at
  Tempo 200 % and improved, through the rows of "Gegner" and through "Pro Fahrer"; not earned at
  190 %, without "Verbessert", with two computer karts, or with the one kart's character slower.
- pros: Profis. A 250 cc race won against 49 computer karts with the preset "Profis"; not with 48,
  not with "Eigene" of the same values, not in 200 cc.
- david: David gegen Goliath. Championship races with "Pro Fahrer": "Du" 50 %, every character
  200 %, 6 computer karts: earned (km_szon, km_size checked); one character at 190 % (8 karts, so
  every character drives), 5 computer karts, "Du" 60 %, "Pro Fahrer" off: not.
- hundred: Hundert gegen 49 on the trophy page (km_n, km_pts written as after the fourth race):
  stock with 49 computer karts and 100 points (also with "Pro Fahrer" Eigene at stock values,
  "Startplatz" and "Verbessert" set, a "Tempo" that "Pro Fahrer" hides): earned, its label on the page; 97 points, 48 computer karts,
  Tempo 100 %, a size 190 %, a character off, 200 cc: not.
- reset: an old save (ACH4) with the old Tempo 200 % and three others: Tempo 200 %'s bit goes, the
  others and the counters stay, the marker becomes ACH5; a save of 1.12 drops it as before.
- look: pictures of the page of achievements with each new one and Erzfeind selected (earned and not), and with
  the tuning class locked ("?"). With an English build (patch_200cc.py --lang en) the texts are English.

<build dir>: a patcher output. The tool makes a test build of it (prep_class5.py) in a free game
folder, puts the build's text-20.csv there, and restores the fixtures before and after.
"""
import os
import shutil
import struct
import subprocess
import sys
import time

HERE = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(HERE, "ghostlib.py")):
    HERE = os.path.join(os.getcwd(), "sandbox", "tools")
sys.path.insert(0, HERE)
import challenge_flow as F
import classtest as C
import ghostlib as G
import ghosttest as T
import stats_test as S

P, check, i32 = F.P, F.check, F.i32
ST, ACH = P.ST, P.ACH
STD = P.OPP_STANDARD
KM = {}
NEW = ("hundred49", "rival200", "pros", "david")


def km_addrs(exe):
    """The addresses of the fields of .mod200d (KART_MEM) in this exe."""
    from mhk2patch.pe import PE
    data = open(exe, "rb").read()
    rva = next(r for n, r, *_ in PE(data).sections() if n.rstrip(b"\0") == P.KART_SECTION)
    at = 0x400000 + rva
    for field, size in P.KART_MEM:
        KM[field] = at
        at += size


def wi(g, off, *values):
    g.write(g.gp + off, struct.pack("<%di" % len(values), *values))


def gegner(g, karts=7, tempo=STD, new=0, startpos=0, perchar=0, char_tempo=None, char_smart=None, char_on=None,
           sizes=None, chars_preset=0):
    C.set_gegner(g, karts=karts, tempo=tempo, new=new, startpos=startpos, perchar=perchar, char_tempo=char_tempo,
                 char_on=char_on, sizes=sizes, chars_preset=chars_preset)
    wi(g, P.CHAR_SMART_VALUES, *(char_smart or [0] * P.CHARS))


def clear_ach(g):
    """No achievement earned, the save's markers current (a killed game saved nothing before)."""
    wi(g, ST["mark"], P.STATS_MAGIC)
    wi(g, ST["a_mark"], P.ACH_MAGIC)
    wi(g, ST["ach"], 0, 0)


def won_race(exe, cls, track, settings, mode=1):
    """A race with these Gegner settings, player 1 first at the finish. Returns (game, info)."""
    g = G.Game(exe)
    clear_ach(g)
    gegner(g, **settings)
    for i in range(4):                                    # a championship takes its track from its list
        wi(g, 0x28 + 4 * i, track)
    wi(g, P.GP_CHAMP_RACE, 0)
    wins0 = S.st_i(g, "wins")
    g.start_time_trial(cls, track, mode=mode)
    time.sleep(2.0)
    info = dict(km_n=g.u32(KM["km_n"]), szon=g.u32(KM["km_szon"]))
    info["sizes"] = list(g.read(KM["km_size"], info["km_n"]))
    info["chars"] = list(g.read(KM["km_char"], info["km_n"]))
    race = g.u32(0x5E8520)
    places = g.u32(race + 0x48)
    t0 = time.time()
    while time.time() - t0 < 0.5:                         # the race can sort the places again meanwhile
        g.write(places, struct.pack("<i", 0))
    g.force_finish((30.0, 30.0, 30.0))
    while time.time() - t0 < 1.5:
        g.write(places, struct.pack("<i", 0))
    time.sleep(1.5)
    info["won"] = S.st_i(g, "wins") - wins0
    return g, info


def short(info):
    return {k: v for k, v in info.items() if k not in ("sizes", "chars") or len(v) <= 12}


def race_case(exe, name, key, want, cls, track, settings, **kw):
    g, info = won_race(exe, cls, track, settings, **kw)
    try:
        got = S.has(g, key)
        others = [k for k in NEW if k != key and S.has(g, k)]
        check("%s: '%s' %s" % (name, key, "earned" if want else "not earned"),
              got == want and info["won"] == 1 and not others,
              "earned %s, others %s, %s" % (got, others, short(info)))
        return info
    finally:
        g.kill()


def rival(exe):
    print("-- Kopf an Kopf")
    race_case(exe, "rows: 1 computer kart, Tempo 200 %, Verbesserte Gegner 1 (150 cc)", "rival200", True, 2, 0,
              dict(karts=2, tempo=P.TEMPO_MAX, new=1))
    race_case(exe, "rows: Tempo 190 %", "rival200", False, 2, 0, dict(karts=2, tempo=190, new=1))
    race_case(exe, "rows: not improved", "rival200", False, 2, 0, dict(karts=2, tempo=P.TEMPO_MAX, new=0))
    race_case(exe, "rows: 2 computer karts", "rival200", False, 2, 0, dict(karts=3, tempo=P.TEMPO_MAX, new=6))
    race_case(exe, "Pro Fahrer Eigene: every character 200 %, improved (50 cc; rows at Standard)", "rival200", True,
              0, 0, dict(karts=2, perchar=P.PERCHAR_ON, char_tempo=[P.TEMPO_MAX] * 7, char_smart=[1] * 7))
    race_case(exe, "Pro Fahrer Eigene: 200 %, not improved (rows 200 % and 6 improved)", "rival200", False, 0, 0,
              dict(karts=2, tempo=P.TEMPO_MAX, new=6, perchar=P.PERCHAR_ON, char_tempo=[P.TEMPO_MAX] * 7))
    # the preset Rivale: Schneemann 200 % and improved, the others Standard
    rt, rs = list(P.CHAR_PRESETS[1][2]), list(P.CHAR_PRESETS[1][3])
    info = race_case(exe, "Pro Fahrer Rivale, only Schneemann on (tuning class)", "rival200", True, 5, 0,
                     dict(karts=2, perchar=P.PERCHAR_ON, chars_preset=2, char_tempo=rt, char_smart=rs,
                          char_on=[0, 0, 0, 0, 1, 0, 0]))
    check("... the computer kart is Schneemann", info["chars"][1:] == [4], repr(info["chars"]))
    info = race_case(exe, "Pro Fahrer Rivale, only Hank on (Standard)", "rival200", False, 5, 0,
                     dict(karts=2, perchar=P.PERCHAR_ON, chars_preset=2, char_tempo=rt, char_smart=rs,
                          char_on=[0, 0, 0, 0, 0, 0, 1]))
    check("... the computer kart is Hank", info["chars"][1:] == [6], repr(info["chars"]))


def pros(exe):
    print("-- Profis")
    pt, ps = list(P.CHAR_PRESETS[3][2]), list(P.CHAR_PRESETS[3][3])
    info = race_case(exe, "250 cc, 49 computer karts, Profis", "pros", True, 4, 2,
                     dict(karts=50, perchar=P.PERCHAR_ON, chars_preset=P.CHARS_PROS, char_tempo=pt, char_smart=ps))
    check("... 50 karts in the race", info["km_n"] == 50, repr(info["km_n"]))
    race_case(exe, "250 cc, 48 computer karts, Profis", "pros", False, 4, 2,
              dict(karts=49, perchar=P.PERCHAR_ON, chars_preset=P.CHARS_PROS, char_tempo=pt, char_smart=ps))
    race_case(exe, "250 cc, 49 computer karts, Eigene with the values of Profis", "pros", False, 4, 2,
              dict(karts=50, perchar=P.PERCHAR_ON, char_tempo=pt, char_smart=ps))
    race_case(exe, "200 cc, 49 computer karts, Profis", "pros", False, 3, 2,
              dict(karts=50, perchar=P.PERCHAR_ON, chars_preset=P.CHARS_PROS, char_tempo=pt, char_smart=ps))


def david(exe):
    print("-- David gegen Goliath")
    big = [200] * 7
    info = race_case(exe, "championship race, Du 50 %, every character 200 %, 6 computer karts", "david", True, 2, 3,
                     dict(karts=7, perchar=P.PERCHAR_ON, sizes=big + [50]))
    check("... km_szon 1, kart 0 at 50 %, the others at 200 %",
          info["szon"] == 1 and info["sizes"] == [50] + [200] * 6, repr(short(info)))
    one = list(big)
    one[4] = 190
    info = race_case(exe, "8 karts (every character drives), Schneemann 190 %", "david", False, 2, 3,
                     dict(karts=8, perchar=P.PERCHAR_ON, sizes=one + [50]))
    check("... Schneemann's kart at 190 %", 4 in info["chars"][1:] and 190 in info["sizes"], repr(short(info)))
    race_case(exe, "5 computer karts", "david", False, 2, 3, dict(karts=6, perchar=P.PERCHAR_ON, sizes=big + [50]))
    race_case(exe, "Du 60 %", "david", False, 2, 3, dict(karts=7, perchar=P.PERCHAR_ON, sizes=big + [60]))
    race_case(exe, "sizes set, Pro Fahrer off: no sizes in the race", "david", False, 2, 3,
              dict(karts=7, perchar=P.PERCHAR_OFF, sizes=big + [50]))


def hundred(exe):
    print("-- Hundert gegen 49")
    g = G.Game(exe)
    try:
        clear_ach(g)
        std = [STD] * 7
        cases = (
            ("stock, 49 computer karts, 100 points", True, 4, 50, 100, dict(karts=50)),
            ("Startplatz ganz hinten, Verbessert 6, Pro Fahrer Eigene at stock values", True, 4, 50, 100,
             dict(karts=50, startpos=1, new=6, perchar=P.PERCHAR_ON, char_tempo=std, char_smart=[1] * 7)),
            ("Pro Fahrer off with sizes and Tempo per character set", True, 4, 50, 100,
             dict(karts=50, perchar=P.PERCHAR_OFF, char_tempo=[150] * 7, sizes=[200] * 8)),
            ("Tempo 200 % and 6 improved hidden behind Pro Fahrer", True, 4, 50, 100,
             dict(karts=50, tempo=P.TEMPO_MAX, new=6, perchar=P.PERCHAR_ON, char_tempo=std)),
            ("97 points", False, 4, 50, 97, dict(karts=50)),
            ("48 computer karts", False, 4, 49, 100, dict(karts=49)),
            ("Tempo 100 %", False, 4, 50, 100, dict(karts=50, tempo=100)),
            ("Pro Fahrer Eigene, one size 190 %", False, 4, 50, 100,
             dict(karts=50, perchar=P.PERCHAR_ON, char_tempo=std, sizes=[100] * 6 + [190, 100])),
            ("Pro Fahrer Eigene, a character off", False, 4, 50, 100,
             dict(karts=50, perchar=P.PERCHAR_ON, char_tempo=std, char_on=[1] * 6 + [0])),
            ("200 cc", False, 3, 50, 100, dict(karts=50)),
        )
        for name, want, cls, karts, points, settings in cases:
            g.page(0)
            time.sleep(0.3)
            wi(g, ST["ach"], 0, 0)
            gegner(g, **settings)
            wi(g, 0x1C, 1)
            wi(g, 0x10, cls)
            wi(g, 0x24, 1)
            wi(g, 0x1FC, 0, 1, 2, 3, 4, 5, 6)
            g.write(KM["km_humans"], struct.pack("<i", 1))
            g.write(KM["km_n"], struct.pack("<i", karts))
            g.write(KM["km_pts"], struct.pack("<i", points))
            g.write(P.RT_TROPHY, struct.pack("<i", 0))           # a new championship's trophy
            g.page(0x1B)
            time.sleep(1.0)
            labels = [s for _, _, s in S.items(g)]
            got = S.has(g, "hundred49")
            label = any(s.endswith(P.TEXTS["de"]["ach"]["hundred49"][0]) or s.endswith(P.TEXTS["en"]["ach"]["hundred49"][0])
                        for s in labels)
            check("trophy page, %s: 'Hundert gegen 49' %s" % (name, "earned" if want else "not earned"),
                  got == want and label == want, repr(labels))
            if want and name.startswith("stock"):
                F.show(g, "trophy page")
                g.shot(os.path.join(OUT, "hundred_trophy.png"))
    finally:
        g.kill()


def reset(exe):
    print("-- the reset of Tempo 200 %")
    g = G.Game(exe)
    try:
        g.page(0)
        time.sleep(0.5)
        wi(g, ST["mark"], P.STATS_MAGIC)
        wi(g, ST["a_mark"], P.ACH_MAGIC_V4)
        old = sum(1 << P.ACH_V14.index(k) for k in ("m50", "tempo200", "boxes", "hits500"))
        wi(g, ST["ach"], old & 0xFFFFFFFF, old >> 32)
        wi(g, ST["a_hits"], 512)
        wi(g, ST["hits_given"], 7)
        wi(g, ST["a_used"], 44)
        g.page(P.PAGE_STATS)
        time.sleep(0.8)
        want = sum(1 << ACH[k] for k in ("m50", "boxes", "hits500"))
        check("a save of 1.13 / 1.14-pre (ACH4): Tempo 200 %'s bit goes, Meister 50 cc, Geschenkesammler and "
              "Power-up-Meister stay, the counters stay, marker ACH5",
              S.ach_bits(g) == want and S.st_i(g, "a_hits") == 512 and S.st_i(g, "a_used") == 44
              and g.u32(g.gp + ST["a_mark"]) == P.ACH_MAGIC,
              "bits %x want %x, a_hits %d, mark %x" % (S.ach_bits(g), want, S.st_i(g, "a_hits"), g.u32(g.gp + ST["a_mark"])))
        its = [s for _, _, s in S.items(g)]
        n = len(P.ACHIEVEMENTS)
        check("the stats page: 'Erfolge: 3 von %d' / 'Achievements: 3 of %d'" % (n, n),
              bool(its) and its[0] in ("Erfolge: 3 von %d" % n, P.TEXTS["en"]["st_ach"] % (3, n)), repr(its[:2]))
        F.show(g, "stats page")
        g.shot(os.path.join(OUT, "reset_stats.png"))
        g.page(0)
        time.sleep(0.3)
        g.page(P.PAGE_STATS)
        time.sleep(0.8)
        check("once only: the bits stay at the next visit", S.ach_bits(g) == want, "%x" % S.ach_bits(g))
        # an earned Kopf an Kopf stays at the next start of the page (no second conversion)
        g.page(0)
        time.sleep(0.3)
        wi(g, ST["ach"], (want | 1 << ACH["rival200"]) & 0xFFFFFFFF, (want | 1 << ACH["rival200"]) >> 32)
        g.page(P.PAGE_STATS)
        time.sleep(0.8)
        check("Kopf an Kopf earned after the conversion stays", S.has(g, "rival200"), "%x" % S.ach_bits(g))
        # a save of 1.12 (no a_mark) with Tempo 200 %: dropped, as before
        g.page(0)
        time.sleep(0.3)
        wi(g, ST["a_mark"], 0)
        old12 = sum(1 << P.ACH_V12.index(k) for k in ("m50", "tempo200"))
        wi(g, ST["ach"], old12 & 0xFFFFFFFF, old12 >> 32)
        g.page(P.PAGE_STATS)
        time.sleep(0.8)
        check("a save of 1.12 with Tempo 200 %: only Meister 50 cc stays", S.ach_bits(g) == 1 << ACH["m50"],
              "%x" % S.ach_bits(g))
    finally:
        g.kill()


def look(exe):
    print("-- pictures")
    g = G.Game(exe)
    try:
        g.page(0)
        time.sleep(0.5)
        wi(g, 0xFD08, 5)                                  # the tuning class open: no "?"
        wi(g, ST["mark"], P.STATS_MAGIC)
        wi(g, ST["a_mark"], P.ACH_MAGIC)
        earned = sum(1 << ACH[k] for k in ("hundred49", "david"))
        wi(g, ST["ach"], earned & 0xFFFFFFFF, earned >> 32)
        last = len(P.ACH_ORDER) - 1
        for key in NEW + ("lapshit",):
            pos = P.ACH_POS[key]
            g.page(0)
            time.sleep(0.3)
            g.write(P.ACH_SEL, struct.pack("<I", pos))
            g.write(P.ACH_TOP, struct.pack("<I", min(pos, last - P.ACH_ROWS + 1)))
            g.page(P.PAGE_ACH)
            time.sleep(0.8)
            its = [s for _, _, s in S.items(g)]
            lang = "de" if "Zurück" in its else "en"
            name, desc = P.TEXTS[lang]["ach"][key]
            desc = desc.replace("<br>", "")                  # (S.items takes the marks out)
            check("page of achievements (%s): '%s' in the list, its explanation" % (lang, name),
                  name in its and any(s.startswith(desc) for s in its), repr(its))
            F.show(g, "achievements page")
            g.shot(os.path.join(OUT, "ach_%s_%s.png" % (lang, key)))
        g.page(0)
        time.sleep(0.3)
        wi(g, 0xFD08, 0)                                  # locked: the four are "?" unless earned
        wi(g, P.TOUR_STEP, 0)                             # (since the walkthrough they follow its steps)
        g.write(P.ACH_SEL, struct.pack("<I", P.ACH_POS["pros"]))
        g.write(P.ACH_TOP, struct.pack("<I", last - P.ACH_ROWS + 1))
        g.page(P.PAGE_ACH)
        time.sleep(0.8)
        its = [s for _, _, s in S.items(g)]
        rows = its[:P.ACH_ROWS]
        lang = "de" if "Zurück" in its else "en"
        t = P.TEXTS[lang]["ach"]
        check("walkthrough at its start: Kopf an Kopf and Profis '?', the earned two shown",
              rows[-4:] == [t["hundred49"][0], "?", "?", t["david"][0]], repr(rows))
        F.show(g, "achievements page")
        g.shot(os.path.join(OUT, "ach_%s_locked.png" % lang))
    finally:
        g.kill()


PARTS = {"rival": rival, "pros": pros, "david": david, "hundred": hundred, "reset": reset, "look": look}
OUT = "."


def main():
    global OUT
    build, OUT = sys.argv[1], sys.argv[2]
    parts = sys.argv[3:] or list(PARTS)
    os.makedirs(OUT, exist_ok=True)
    exe = os.path.join(T.GAME, "ga_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    km_addrs(exe)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_ga")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    try:
        for part in parts:
            PARTS[part](exe)
    finally:
        time.sleep(1.0)
        shutil.copyfile(texts + ".bak_ga", texts)
        os.remove(texts + ".bak_ga")
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
