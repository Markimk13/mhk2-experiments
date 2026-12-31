---
paths:
  - "tools/mhk2patch/**/*.py"
---

# Menu rules ("So machen wir das")

One valid state per rule, so that similar things are not built in different ways. **Decided** = the user's decision
(date, where the words are; ME = `../notes/mhk2-menu-extras.md`, CH = `../notes/mhk2-challenges.md`). The user went through
the list on 2026-12-27. Only the user changes a decided rule; then change it here, with the new date, and do not keep the old one.
A new kind of menu part that no rule covers: take the nearest one, and name it in the report so that it can be settled.

1. All tabs look alike: the open one yellow like a heading, the others grey, short upright red lines between them. A line
   below them only where the page has the same line further down (*Rennmodus*). Decided 2026-12-27 (CH, tabs in the game's style).
2. Order of the tabs: Tuning, Gegner, Items, Strecke. Decided 2026-12-20 / 22 (ME).
3. Q / E change the tab; a button selected below stays selected. Decided 2026-12-23 (ME, CH).
4. Challenges: Enter on the open tab works like down. Decided 2026-12-23 (CH). Rows with arrows: rule 29.
   A tab that is locked is grey as a button that is off (rule 17) and is passed by keys and clicks; the line above the tabs says what opens the next one. Built 2026-12-31, not yet looked at by the user.
5. *Zufall* and *Standardwerte* change only the open tab. Decided 2026-12-22 (ME).
6. *Standardwerte* = the game's values; *Zurücksetzen* = back to the preset or the saved state. Decided 2026-12-23 (ME).
7. Own presets save themselves when the page is left; only *Löschen* asks. Decided 2026-12-21 (ME).
8. *Eigene* stands at the far right of a list. Decided 2026-12-22 (`LIST_X_COLS` in `consts/tuning.py`).
9. Tables: the arrow keys go from cell to cell, Enter opens and closes a cell. Decided 2026-12-21 (ME).
10. Down leads from every column to the same button: *Zurück* on pages of values, *Bearbeiten* in lists. Decided 2026-12-22 (ME).
11. Left / right stay in the row of buttons; only a button alone in its row leads to the row beside it. Decided 2026-12-22 / 23 (ME).
12. Grey buttons take no focus and keep the normal size; one that has just turned grey stays selected. Exception: open
    achievements. Decided 2026-12-25 (ME).
13. No value stands twice on a page; *Gegner* and *Items* have a line under *Erweitert* only when something is changed.
    Decided 2026-12-22 / 23 (ME).
14. At least 20 units between a text and a line. Decided 2026-11-30, the number 2026-12-27 ("ok").
15. The tabs of *Erweitert* have *Weiter*, the edit pages *Zurück*. Decided 2026-12-27: "weiter heisst es hier vor allem weil es
    danach auch auf meisterschaft starten springt".
16. A picker ◀ ▶ goes round when its entries have no clear order (*Moorhuhn* < *Hank* is only the order of the enum): drivers, tracks, presets, languages,
    championships, the looks of a variant, tabs, for keys and clicks alike; the arrows then always do something. In the row of a preset on *Erweitert*, *Aus* is one of the entries.
    What has a real order stops at both ends, so that holding the key leads to the end: percent values, numbers, levels and their groups, months, weeks, days, classes
    (50 cc and up, on the highscore pages with the presets behind them: `HSB_ENDS`), qualities. Two options turn over. Bild auf / ab, Pos1 and Ende stop at the ends of every row.
    Decided 2026-12-28 ("fahrer durchblättern: sollte im kreis gehen. generell falls die elemente keine klare sortierung haben können"); before (2026-12-27), three or more stopped.
17. Three greys. 128 128 128 (`BUTTON_GREY`, the game's): only a button that is off and cannot be selected (*Speichern*, *Gesperrt*,
    *Gespeichert*, *Nächstes Level*, *Nächster Tag*, *Vorbei*, *Neue Variante* with five, *Löschen* and *Weiter* without an entry, *Rennen wiederholen* / *Neustart* with the time of two players up, a locked class or track). 160 160 160 (`CH_TAB_GREY`): everything else that is grey
    (tabs, locked rows of a list, fixed rows, key hints, old entries of the highscores). 200 200 200 (`DESC_GREY`): explanations, and the tuning values and top speed on the challenge pages
    (user, 2026-12-30: "lieber grau darstellen, weil schon viel anderer text weiss ist"; the label "Top speed:" stays orange).
    Decided 2026-12-28 with a test picture: "würde 160 für fast alles nehmen. nur ausgegraute buttons, die man auch nicht
    selektieren kann, sollten 128 sein". The focus rule (`grey_text`) knows a grey button by 128: do not use it for anything else.
18. Times below each other go from fast to slow; the running *Zeit* stands above them, and on the result pages the time of this try. So top right in a challenge: the next
    medal, the best time, the driver's own time; for the second player the first player's time, then the own best time.
    At most four times, a number such as *Fallen* may come on top. Decided 2026-12-27 ("dass die zeiten von klein nach gross
    sortiert sind").
19. The chosen row of a list is orange as a whole while the cursor is on it, green while the cursor is elsewhere; times keep the colour of their medal. Decided 2026-12-27.
    Colour and stars of a medal are only for times that the player drove. The time to beat for a medal is white, only the medal's name has the colour. Decided 2026-12-30 ("nur dort die sterne hinter
    zeiten gezeichnet werden wo ich sie auch erreicht hab", "der name der medaille darf die farbe haben, aber der rest der zeile nicht").
20. The head of a list: the arrows of the choice of the list and of the groups are always there, orange only while left / right changes that one. Decided 2026-12-28.

21. Not decided yet (package 10): rows of a list that cannot be chosen (the days to come, the last row of *Täglich* with the number of days and their time) are labels. They take no focus and no click; days to come have the grey of the tabs (`CH_TAB_GREY`), the last row is white and has no name (without *Summe* since 2026-12-28).
22. Order of the row *Sprache*: German, English, then the others by the alphabet of their own names, last the languages with another script (Japanese), also files a player adds. Decided 2026-12-28 ("deutsch, englisch
    + danach alphabetisch sortiert", "generell sollen die sprachen mit komplett anderem alphabet als letztes kommen").
23. Lists with groups of eight: up on the first row shown and down on the last row shown leave the list, in every group; only left / right change
    the group. Decided 2026-12-28 (CH, "The best preset on Gespeicherte").
24. A changed preset is named "<preset> (geändert)" wherever its name stands: tab, line under *Erweitert*, pause page, result pages. Only
    values without a known base, or with the game's as the base, say *Geändert*. Decided 2026-12-28.
25. The pause page has two blocks. Above, the same in every mode: name (a challenge: as at the start of the race, or its seed) with class or preset;
    *Top speed*, behind it *60-FPS-Fahrphysik* only when it is off. Then half a line of room and what the mode adds: best time, medals; who drives
    and the time left; *Gegner* / *Items* / *Strecke* when changed; a time trial or a duel nothing. Five lines at most, no tuning values, no track, no
    driver. Decided 2026-12-28 ("oben allg. sachen, unten modus-spezifisch"; CH, "The pause page is short").
26. The settings of two players are on the page *Regeln*, their page only sums them up in one grey line, with the button *Regeln* right above it
    as *Erweitert* stands above its lines. Decided 2026-12-28 ("neue seite regeln für 2 spieler ist ne gute idee", "regeln button sollte analog
    "Erweitert" button sein, also direkt oberhalb der beschreibung davon").
27. A button that cannot be used now stays in its place, grey (rule 17) and without focus. It is missing only where the mode or the preset
    can never have it (*Umbenennen* with a built-in preset, *Nächstes Level* on *Zufall*, what the walkthrough has not opened). Decided
    2026-12-28 ("nur dort button sichtbar und grau, wenn es in dem modus/vorlage sie überhaupt geben kann"). In the code: `tune_button`, then `grey_last`
    (or `grey_item` with the item); no second text is needed. Behind the finish line, which has no items: `TXT_RACE_OFF`.
28. When the player reaches something new (a medal, an unlock, a record), the page says what was won, in green, right below the headline, and what it opens, if anything.
    Only what is true in the code; nothing new, no line. In a duel the page speaks from the view of the player who drives (won, lost), and says "Verloren" only when the round is over.
    Decided 2026-12-28 ("sollte generell eine regel sein, weil das ja motiviert").
    A button alone in its row and not in the middle is a sign that others are missing there. User, 2026-12-28: "generell ist es merkwürdig, wenn der
    einzige button der zeile z.b. ganz rechts steht. das ist im normalfall immer ein indiz, dass die anderen buttons grau statt unsichtbar sein
    sollten." `grey_focus.py` fails for one on every page (`lone`), but not in the columns of the preset lists (1Dh, 20h, 29h). Example: *Seed eingeben*
    and *Neue Strecke* beside *Weiter* after a round of two players.
29. Enter leads on. On a row ◀ ▶ that has no action of its own for Enter, Enter goes to the next row, from the last one to *Weiter* (*Zurück* where there is none),
    past the buttons between them (*Zufall*, *Regeln*, the reset of the points), so that Enter alone ends on *Weiter*. A click beside the arrows does nothing. Own actions
    stay: a list, a table or a page opens, a cell opens, an offer is chosen, a switch turns over, *Sprache* steps, *Zufall* of a championship draws new tracks; back from a race, the cursor is on the challenge driven and Enter goes to *Weiter* as always, the second Enter starts (user, 2026-12-31: "es soll noch nicht selektiert sein, sodass es erst ein Enter selektiert und auf weiter springt und das 2. Enter startet").
    Decided 2026-12-28 ("sodass man nur durch enter irgendwann auf weiter kommt (sollte generell eine regel sein)"). A new row: `enter_next`, `enter_key` or `tab_row_enter`; test `enter_test.py`.
30. Pages of a table (result pages of a championship): the page number between two orange arrows, not selectable. Left / right turn the pages wherever the cursor is, a click on an
    arrow does too, the selection stays on its button; they stop at the first and last page; one page has no number. Decided 2026-12-28 ("orange pfeile und nicht selektierbar"). Test `result_pages_look.py`.
31. No two own presets of one kind (Tuning, Fahrer, Items) with the same name; the name page says so in orange and stays. Decided 2026-12-30 ("2x derselbe name (also vom selben typ) sollte das
    spiel nicht erlauben, würde nur verwirren"). Not for variants, drivers and challenges. Test `preset_names.py`.
32. A key always wins over a resting mouse pointer and hides it; the next mouse move shows it again; a click right after the key hits what is under the pointer (after up / down: the item
    selected, the game's own way). Built 2026-12-31, not yet looked at by the user. Test `mouse_pages.py <out> rest` and `rest_more`.

## Built in more than one way

The health check of 2026-12-30 unified opening a page (`open_page`), selecting an item (`select_item`) and the check of a key (`on_key`), all in `common.py`.
Left as they are, because each behaves differently by a rule or a change would cost page tests without a gain for the player; unify one when its code is changed anyway:

| Thing | Variants | Nearest to a shared one |
| --- | --- | --- |
| Input of the tabs | `common.tab_side`, `tab_nav` (`tabs.py`), `mode_update` (`challenge_pages.py`) | none; `tab_place` for the look |
| Input of a page with a list | `list_input` (`challenge_list_keys.py`), `ch_update`, `tp_update`, `ach_update` | `list_input` |
| Lists of presets | `chars_list.list_build`, `pick_update` (`tuning_input.py`) | `chars_list` |
| Click on ◀ ▶ | `ch_arrow`, `ch_row_input`, `tune_no_back`, `options_select`, `karts.py`, `variants_page.py` | `ch_arrow` |
| Confirm question | one page, but a chain of branches per question for the text, "Ja" and "Abbrechen" | a table per `CONF_KIND` |
| Back | `on_key(a, STR_MENU_BACK, ...)`, then each page's own target page and item | `on_key` for the check; the targets differ |
