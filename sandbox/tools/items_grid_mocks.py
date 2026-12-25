"""Drawn mocks of three layouts for the grid of "Pro Item" (#43 follow-up, 2026-12-14).

    py items_grid_mocks.py <background screenshot 688x528> <out dir>

The background is a page shot of the sandbox (for example shots/peritem_de/items_off.png); its
old texts are blurred away, then mock_render.ps1 (beside this file) draws the texts in the game's
colours. Coordinates in the game's 800 x 600 units. Pictures: A1/A2 (two pages), B1/B2 (one page
per item), C1/C2 (an overview of shares and a details page per item).
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ["Lenkrakete", "Glibberkugel", "Blaulicht", "Schutzschild", "Wurfloch", "Fakebox", "X-Feld", "Turbodose"]
SHARE = [20, 15, 10, 5, 15, 10, 15, 20]
SPEC = [30, 30, 0, 0, 30, 30, 30, 0]
# strengths per item (None: the item lacks it): Größe, Dauer, Schub, Treffer, Reichweite, Liegezeit
STR = [[None, None, None, 50, 200, None], [200, None, None, 50, 200, None], [None, 150, 200, None, None, None],
       [None, 100, None, None, None, None], [200, None, None, 50, 200, "Nie"], [200, None, None, 50, None, "Nie"],
       [200, None, None, 50, None, "10 s"], [None, 100, 100, None, None, None]]
HEADS = ["Größe", "Dauer", "Schub", "Treffer", "Reichweite", "Liegezeit"]


def T(x, y, txt, s=22, c="white", al="c"):
    return {"t": "text", "x": x, "y": y, "txt": txt, "s": s, "c": c, "al": al}


def sel(x, y, txt, s=20, w=None):
    """A selected arrow value: orange, arrows left and right."""
    w = w or (len(txt) * s * 0.42 + s * 0.9)
    return [T(x, y, txt, s, "orange"), {"t": "arrows", "x": x, "y": y, "w": w, "s": s}]


def base(title):
    return [T(30, 26, title, 30, "yellow", "l"), T(400, 540, "Zurück", 32)]


def pct(v):
    return "%d %%" % v if isinstance(v, int) else v


def mock_a(page):
    it = base("Items: Eigene")
    on, off = ("orange", "grey") if page == 1 else ("grey", "orange")
    it += [T(330, 108, "Anteile", 24, on), T(480, 108, "Stärken", 24, off),
           {"t": "arrows", "x": 405, "y": 108, "w": 175, "s": 24}]
    y0, dy = 190, 32
    names = NAMES + ["Alle Items"]
    nx = 330 if page == 1 else 285
    for i, n in enumerate(names):
        it.append(T(nx, y0 + dy * i, n, 22, "grey" if i == 8 else "white", "r"))
    if page == 1:
        tot = sum(SHARE)
        cols = [("Anteil", 420), ("= in %", 520), ("Spezial", 640)]
        it += [T(x, 152, h, 17, "orange") for h, x in cols]
        for i in range(8):
            y = y0 + dy * i
            if i == 5:
                it += sel(420, y, str(SHARE[i]), 20)
            else:
                it.append(T(420, y, str(SHARE[i]), 20))
            it.append(T(520, y, "%d %%" % round(100 * SHARE[i] / tot), 17, "grey"))
            it.append(T(640, y, "%d %%" % SPEC[i], 20))
        y = y0 + dy * 8
        it += [T(420, y, "–", 20, "grey"), T(520, y, "", 17), T(640, y, "verschieden", 17, "grey")]
        info = ["Wie oft bekommt ein Kart dieses Item?",
                "Die Anteile zählen gegeneinander: 10 und 30 gibt das zweite dreimal so oft."]
    else:
        xs = [340, 420, 500, 582, 668, 752]
        it += [T(x, 152, h, 14, "orange") for h, x in zip(HEADS, xs)]
        for i in range(8):
            for c, x in enumerate(xs):
                v = STR[i][c]
                if v is None:
                    continue
                if (i, c) == (5, 3):
                    it += sel(x, y0 + dy * i, pct(v), 18, 42)
                else:
                    it.append(T(x, y0 + dy * i, pct(v), 18))
        y = y0 + dy * 8
        for c, (x, v) in enumerate(zip(xs, ["200 %", "versch.", "versch.", "50 %", "200 %", "versch."])):
            it.append(T(x, y, v, 16, "grey"))
        info = ["Wie lange stoppt, dreht oder bremst ein getroffenes Kart?",
                "Über 100 % wird ein gedrehtes Kart nach dem Drehen gehalten."]
    it += [T(400, 488 + 20 * k, s, 15) for k, s in enumerate(info)]
    return it


def item_page(item, rows, selrow, info, title="Items: Eigene", y0=112, dy=36, strip=True):
    it = base(title)
    lab = ["Item"] + [r[0] for r in rows]
    val = [item] + [r[1] for r in rows]
    for k, (l, v) in enumerate(zip(lab, val)):
        y = y0 + dy * k
        if k == selrow:
            it.append(T(383, y, l, 26, "orange", "r"))
            it += sel(560, y, v, 26)
        else:
            it.append(T(383, y, l, 26, "white", "r"))
            it.append(T(560, y, v, 26, "grey" if v == "verschieden" else "white"))
    y = y0 + dy * len(lab) + 14
    it += [T(400, y + 20 * k, s, 15) for k, s in enumerate(info)]
    if strip:
        tot = sum(SHARE)
        short = ["Rakete", "Kugel", "Blaulicht", "Schild", "Loch", "Fakebox", "X-Feld", "Dose"]
        line = "  ".join("%s %d %%" % (n, round(100 * s / tot)) for n, s in zip(short, SHARE))
        it += [T(400, 462, "Anteile aller Items", 15, "orange"), T(400, 482, line, 13, "white")]
    return it


def mock_b(which):
    tot = sum(SHARE)
    if which == 1:
        rows = [("Anteil", "10  (9 %)"), ("Spezial", "30 %"), ("Größe", "200 %"), ("Treffer", "50 %"), ("Liegezeit", "Nie")]
        return item_page("Fakebox", rows, 0, ["Wähle das Item mit ← und →. Nur die Werte, die das Item hat.",
                                              "Alle Items: ein Wert gilt für jedes Item, das ihn hat."])
    rows = [("Anteil", "verschieden"), ("Spezial", "verschieden"), ("Größe", "200 %"), ("Dauer", "verschieden"),
            ("Schub", "verschieden"), ("Treffer", "50 %"), ("Reichweite", "200 %"), ("Liegezeit", "verschieden")]
    return item_page("Alle Items", rows, 3, ["Wie weit trifft das Item, wie groß sieht es aus?"], y0=104, dy=33,
                     strip=False)


def mock_c(which):
    if which == 2:
        rows = [("Größe", "200 %"), ("Treffer", "50 %"), ("Liegezeit", "Nie")]
        return item_page("Fakebox", rows, 2, ["Wie lange stoppt, dreht oder bremst ein getroffenes Kart?",
                                              "Über 100 % wird ein gedrehtes Kart nach dem Drehen gehalten."],
                         title="Stärken: Fakebox", y0=150, dy=40, strip=False)
    it = base("Items: Eigene")
    tot = sum(SHARE)
    cols = [("Anteil", 400), ("Spezial", 510), ("Stärken", 660)]
    it += [T(x, 120, h, 18, "orange") for h, x in cols]
    y0, dy = 158, 34
    for i, n in enumerate(NAMES + ["Alle Items"]):
        y = y0 + dy * i
        it.append(T(330, y, n, 24, "grey" if i == 8 else "white", "r"))
        if i == 8:
            it += [T(400, y, "–", 22, "grey"), T(510, y, "–", 22, "grey"), T(660, y, "ändern", 20)]
            continue
        it.append(T(400, y, "%d  (%d %%)" % (SHARE[i], round(100 * SHARE[i] / tot)), 20))
        it.append(T(510, y, "%d %%" % SPEC[i], 20))
        changed = any(v is not None and v not in (100, "Nie") for v in STR[i])
        txt = "geändert" if changed else "wie im Spiel"
        if i == 5:
            it += [T(660, y, "» geändert «", 20, "orange")]
        else:
            it.append(T(660, y, txt, 20, "white" if changed else "grey"))
    it += [T(400, 470, "Fakebox: Größe 200 %, Treffer 50 %, Liegezeit Nie", 15, "orange"),
           T(400, 490, "Enter oder Klick: die Stärken der Fakebox ändern", 15)]
    return it


def main():
    bg, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    mocks = {"A1_two_pages_shares": mock_a(1), "A2_two_pages_strengths": mock_a(2),
             "B1_per_item": mock_b(1), "B2_per_item_all": mock_b(2),
             "C1_overview": mock_c(1), "C2_details": mock_c(2)}
    for name, items in mocks.items():
        spec = {"bg": os.path.abspath(bg), "blur": [[0, 15, 505, 128], [0, 126, 800, 600]], "items": items}
        p = os.path.join(out, name + ".json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False)
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(HERE, "mock_render.ps1"), p, os.path.join(out, name + ".png")], check=True)
        print(name)


if __name__ == "__main__":
    main()
