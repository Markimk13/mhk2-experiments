"""The patch's own texts, German and English (the game's own ones: game_texts.py, which writes the language files)."""
from . import lang as languages
from .consts import *
from .text_check import buffer_faults
from .version import PATCH_VERSION

# The patch's texts in German and English. Each language has the same keys. "language": the row's name, the language's own name.
TEXTS = {
    "de": {
        "language": ("Sprache", "Deutsch"),
        "phys": "60-FPS-Fahrphysik", "off": "Aus", "on": "An", "tuning": "Tuning",
        "unlock_all": "Alles freigeschaltet",
        "v11": "V1.1-Daten", "v11_builtin": "An (Spieldaten)", "restart": "(Neustart)", "res": "Auflösung", "res_button": "Wählen",
        "upd": "Nach Updates suchen", "upd_button": "Update auf %s verfügbar", "groups": ("Ton und Bild", "Spiel"),
        "opt_volumes": ("Musik", "Effekte"), "quality": "Qualität", "qualities": ("Niedrig", "Mittel", "Hoch"),
        "rows": ("Übersetzung", "Motorkraft", "Haftung", "Gewicht", "Bremsen", "Lenkung",
                 "Anpressdruck", "Schwerkraft"),
        "limit": ("Am Limit: extrem, aber noch fahrbar", "Hart am Limit: gerade noch fahrbar"),
        "points": "Anspruch %d, Risiko %d", "points_low": "Anspruch %%d (Am Limit ab %d), Risiko %%d",
        "points_over": "Anspruch %%d, Risiko %%d: zu riskant (fahrbar bis %d)",
        "next": "Weiter", "back": "Zurück",
        "kart": "Kart", "world": "Welt", "preset": "Vorlage",
        "presets": tuple(name for name, _ in TUNE_PRESETS),
        "unsaved": "Ungespeichert", "own_default": "Eigene",
        "pick_heads": ("Eigene", "Schnell", "Anders fahren", "Klassen"),
        "pick_changed": "Geändert", "edit": "Bearbeiten",
        "erw_values": ("Tempo %d %%", "verbessert %d", "Karts %s", "ganz hinten", "Spezial %d %%", "Neue Box %s"),
        "all_presets": "Alle Vorlagen", "erw": "Erweitert", "erw_random": "Zufall", "erw_std": "Standardwerte", "erw_hint": "Enter: Bearbeiten", "shot": ("F12: Screenshot", "Screenshot gespeichert", "Screenshot nicht gespeichert"), "hot_r": "R: Zufall", "hot_std": "Entf: Standard", "hot_preset": "Entf: wie Vorlage", "hot_saved": "Entf: wie gespeichert",
        "chg_more": "+ %d weitere", "chg_all": "Alle", "chg_du": "Dein Kart", "chg_changed": "%s (geändert)",
        "chg_only": ("Nur %s", "Ohne %s", "Fallen", "Alle Fahrer", "Alle Items"),
        "reset_vals": ("Standard", "sofort"), "reset_rows": ("Wasser / Abgrund", "Streckenrand", "Reset-Taste"),
        "reset_short": ("Wasser %s", "Rand %s", "Taste %s"),
        "opp_tab": "Wie viele Karts fahren gegen dich, wo startest du, und wie schnell sind die Gegner?",
        "items_tab": "Wie schnell kommt eine Item-Box wieder, und wie stark sind die Items?",
        "reset_tab": "Runden und Schwerkraft der Rennen,<br>und wie lange ein Kart wartet, bis es wieder auf der Strecke steht.",
        "tv": "Strecken-Varianten", "tv_values": ("Original", "Umgekehrt", "Gespiegelt", "Umgekehrt + gespiegelt"), "tv_height": "Höhe %d %%",
        "tv_gone": "Datei fehlt", "tv_info": "Die Strecken in einer Meisterschaft.<br>Eigene Strecken aus dem Editor (.txt) gehören in den<br>Ordner data/tracks und stehen dann auch hier.", "tv_short": "Varianten: %d",
        "grav_info": "Schwerkraft in allen Rennen der Meisterschaft.<br>Standard: wie im Spiel, in der Tuning-Klasse der Wert der Vorlage.", "grav_short": "Schwerkraft %d %%",
        "lap_times": ("Runde", "Gesamt"), "laps": "Runden", "laps_short": "Runden %d", "laps_info": "Wie viele Runden hat ein Rennen einer Meisterschaft?"
                                       "<br>3: wie im Spiel.",
        "reset_infos": ("Wie lange wartet ein Kart nach einem Sturz ins Wasser oder"
                        "<br>in die Tiefe, bis es wieder auf der Strecke steht?<br>Standard: wie im Spiel, je nach Fahrer 1.1 bis 1.4 s.",
                        "Wie lange wartet ein Kart, das die Grenze der Strecke berührt,"
                        "<br>bis es wieder auf der Strecke steht?<br>Sofort: wie im Spiel.",
                        "Wie lange wartet Dein Kart, wenn Du es selbst"
                        "<br>auf die Strecke zurücksetzt?<br>Sofort: wie im Spiel."),
        "chg_chars": ("Tempo %d %%", "verbessert", "Größe %d %%", "Stärke %d %%"),
        "chg_more_texts": ("Tempo Standard", "nicht verbessert", "Stärke wie Größe", "gleich oft", "nach Platz"),
        "erw_conf": ("Zufall wählen?", "Standardwerte wählen?"),
        "erw_conf_info": "Deine geänderten Werte sind in keiner Vorlage gespeichert<br>und gehen verloren.",
        # The walkthrough (tour): per page its title and text (*..* orange), per step reached the next goal
        # (the last one: the tuning class), a sentence per preset of the short tuning page
        "tour": (
            ("Neu: Erweitert", "Auf der Seite *Meisterschaft wählen* gibt es jetzt den Knopf"
             "<br>*Erweitert*. Dort stellst Du unter *Gegner* zwei Dinge ein:"
             "<br><br>*Tempo*: wie schnell die Computer-Karts fahren"
             "<br>*Verbesserte Fahrer*: wie viele eine bessere Linie fahren"
             "<br><br>Gewinne mit schnellerem *Tempo* als Standard oder mit"
             "<br>*Verbesserten Fahrern*. Dann geht es hier weiter."),
            ("Neu: mehr Karts", "Unter *Erweitert*, *Gegner* kommen drei Zeilen dazu:"
             "<br><br>*Computer-Karts*: bis zu 49 Gegner in einem Rennen"
             "<br>*Startplatz*: starte in der Meisterschaft ganz hinten"
             "<br>*Abkürzungen*: auch die Computer-Karts fahren welche"
             "<br><br>Gewinne eine Meisterschaft mit einer Änderung davon.<br>Danach bekommt jeder Fahrer seine eigenen Werte."),
            ("Neu: Pro Fahrer", "Unter *Erweitert*, *Gegner* gibt es jetzt *Pro Fahrer*:"
             "<br>Damit hat jeder Fahrer sein eigenes Tempo und seine Größe."
             "<br><br>Schalte es an und wähle unter *Fahrer* eine Vorlage."
             "<br>*Gleich schnell* ist schon gewählt: alle fahren gleich schnell."
             "<br><br>Neu ist auch der Tab *Strecke*: die Rundenzahl, und wie lange<br>ein Kart wartet, bis es wieder auf der Strecke steht."
             "<br><br>Gewinne eine Meisterschaft mit einer dieser Vorlagen.<br>Danach sind die Items dran."),
            ("Neu: Items", "Unter *Erweitert* gibt es jetzt *Items*:"
             "<br><br>*Neue Box*: wie schnell eine Item-Box wiederkommt"
             "<br>*Spezial-Items*: wie oft ein Item viel stärker ist"
             "<br><br>Unter *Fahrer* öffnet *Bearbeiten* alle Werte, und Du"
             "<br>kannst eigene Vorlagen speichern."
             "<br><br>Gewinne eine Meisterschaft mit geänderten Items."),
            ("Neu: Pro Item", "Unter *Erweitert*, *Items* gibt es jetzt *Pro Item*:"
             "<br>Damit ist jedes Item verschieden häufig und stark."
             "<br>Schalte es an. *Alle gleich* ist schon gewählt."
             "<br><br>Gewinne eine Meisterschaft mit einer Vorlage<br>bei *Pro Item* (nicht *Standard*)."),
            ("Neu: Items bearbeiten", "Unter *Erweitert*, *Items* öffnet *Bearbeiten* jetzt"
             "<br>alle Werte, und Du kannst eigene Vorlagen speichern."
             "<br><br>Ist *Pro Item* aus, gelten *Größe*, *Treffer*<br>und *Dauer* für alle Items zusammen."
             "<br><br>Gewinne eine Meisterschaft mit eigenen Werten<br>bei *Pro Item*. Dann bekommt jedes Item Varianten."),
            ("Neu: Tuning", "Die *Tuning-Klasse* ist die sechste Klasse. Hier fährst Du"
             "<br>mit Karts und Welten, die es im Spiel nicht gibt."
             "<br><br>Zum Anfang gibt es fünf Vorlagen. *300 cc* ist schon"
             "<br>gewählt, Du kannst also gleich losfahren."
             "<br><br>Gewinne in dieser Klasse eine Meisterschaft.<br>Dann öffnen sich alle Vorlagen."),
            ("Tuning: alles offen", "*Bearbeiten* zeigt jetzt alle acht Werte: auch Haftung,"
             "<br>Gewicht, Bremsen, Lenkung, Anpressdruck und Schwerkraft."
             "<br><br>Gefällt Dir ein Kart? Mit *Kopie speichern* wird es"
             "<br>zu Deiner eigenen Vorlage. Du hast Platz für acht."
             "<br><br>Probier die *Schwerkraft* unter 50 %: Das gibt weite Sprünge."
             "<br>Die Zeile *Am Limit* zeigt Dir, ob es noch fahrbar ist."),
            ("Dein erster Erfolg", "Du hast Deinen ersten Erfolg geschafft."
             "<br><br>Alle Erfolge und Deine Statistik findest Du unter"
             "<br>*Bestzeiten*, *Statistik*."),
            ("Deine erste Bestzeit", "Du hast eine Bestzeit im Zeitfahren aufgestellt."
             "<br><br>Diese Fahrt ist jetzt Dein Phantom: Beim nächsten"
             "<br>Zeitfahren auf der Strecke fährt sie als Gegner mit."
             "<br><br>Schlägst Du sie, fährst Du gegen die neue."),
            ("Tuning: alle Vorlagen", "Die Seite *Tuning* zeigt jetzt alle Vorlagen."
             "<br><br>Neu ist auch *Bearbeiten*. Dort änderst Du zwei Werte"
             "<br>der Vorlage, die Du gewählt hast:"
             "<br>*Übersetzung*: wie schnell das Kart höchstens fährt"
             "<br>*Motorkraft*: wie kräftig es beschleunigt"
             "<br><br>Probier: Nimm *300 cc* und stell beide höher."
             "<br><br>Gewinne eine Meisterschaft mit geänderten Werten.<br>Dann öffnen sich die anderen sechs."),
            ("Neu: Varianten", "Jedes Item kann jetzt bis zu fünf *Varianten* haben:"
             "<br>klein und harmlos, riesig und selten, wie Du willst."
             "<br>Welche ein Kart bekommt, entscheidet der Zufall."
             "<br><br>*Normal* und *Spezial* gibt es schon. Öffne bei den Items"
             "<br>*Bearbeiten* und wähle unter *Varianten* ein Item."
             "<br><br>Das *Symbol* zeigt Dir im Rennen,"
             "<br>welche Variante Du hast. Viel Spaß beim Ausprobieren!"),
         ("Neu: Herausforderungen", "Unter *Rennmodus* gibt es jetzt *Herausforderung*:"
             "<br>kurze Strecken gegen die Uhr, mit Medaillen."
             "<br>"
             "<br>*Level*: 48 Aufgaben. Mit Bronze geht das nächste Level auf."
             "<br>"
             "<br>*2 Spieler*: Ihr fahrt nacheinander dieselbe Strecke,"
             "<br>der Schnellere bekommt den Punkt."
             "<br>"
             "<br>Wenn Du in den Leveln weiterkommst,"
             "<br>kommen neue Arten von Herausforderungen dazu.")),
        "tour_goals": ("Gewinne eine Meisterschaft, dann kannst Du die Gegner einstellen.",
                       "Nächstes Ziel: Gewinne mit schnellerem Tempo oder Verbesserten Fahrern.",
                       "Nächstes Ziel: Ändere Karts, Startplatz oder Abkürzungen und gewinne.",
                       "Nächstes Ziel: Gewinne mit Pro Fahrer und einer Vorlage.",
                       "Nächstes Ziel: Ändere etwas bei den Items und gewinne.",
                       "Nächstes Ziel: Gewinne mit Pro Item und einer Vorlage.",
                       "Nächstes Ziel: Gewinne mit einer Tuning-Vorlage, dann öffnen sich alle.",
                       "Nächstes Ziel: Ändere Übersetzung oder Motorkraft und gewinne.",
                       "Nächstes Ziel: Gewinne mit eigenen Werten bei Pro Item."),
        "tour_pick": ("Schneller als jede Klasse des Spiels, aber noch gut zu fahren.",
                      "Extrem schnell mit viel Haftung. Nur für schnelle Reaktionen!",
                      "Kaum Haftung: Das Kart rutscht in jeder Kurve.",
                      "Wenig Schwerkraft: Jede Kuppe wird zum weiten Sprung.",
                      "Ganz langsam und gemütlich, zum Ansehen der Strecken."),
        "edit_title": "%s", "edit_changed": " (geändert)",
        "edit_buttons": ("Speichern", "Umbenennen", "Löschen", "Zurücksetzen", "Zurück"), "edit_copy": "Kopie speichern",
        "ph_transfer": "Phantom Kart übertragen", "hs_views": ("Rangliste", "Pro Fahrer"), "hs_driver": "Fahrer",
        "edit_full": "Alle 8 Plätze sind belegt: lösche zuerst eine Eigene Vorlage.",
        "kart_place": "Du belegst den %d. Platz!",
        "finish_place": "Du bist %d. geworden!",
        "slot": "Platz", "empty": "(leer)",
        "delete": "Löschen", "rename_title": "Vorlage umbenennen",
        "rename_prompt": "Neuer Name für Platz %d:<br>(leer lassen für den Standardnamen)",
        "name_taken": "Diesen Namen gibt es schon:",
        "hint": "Bevor Du eine höhere Leistungsklasse wählen kannst,"
                "<br>musst Du zuerst beide Meisterschaften gewinnen!",
        "unlock": "Du hast die %s Meisterschaft<br>in der %scc-Klasse freigeschaltet!",
        "first": "erste", "second": "zweite",
        "winter": "Winter", "class_unlocked": "Du hast die Klasse %s cc freigeschaltet!",
        "tuning_unlocked": "Du hast die Tuning-Klasse freigeschaltet!",
        "ach_hidden": ("?", "Ein versteckter Erfolg. Er erscheint,<br>sobald Du ihn schaffen kannst."),
        "erw_last": ("Keine eigenen Einstellungen", "Zählt in den Bestenlisten als Standard"),
        "hs_tune": "Tuning: %s", "hs_tune_other": "andere Werte", "ch_custom": "%s: eigene Einstellungen", "res_custom": "%s, eigene Einstellungen", "res_custom2": "%s<br>eigene Einstellungen",
        "opp": "Gegner", "resets": "Strecke", "opp_row": "Tempo", "std": "Standard", "random": "Zufall", "class": "Klasse", "top": "Top speed:", "top_about": "ca. %d km/h", "top_two": "ca. %d / %d km/h",
        "ch_left": "Noch %d m",
        "lv_tab": "Level", "lv_month": "Monat %d/%d", "lv_month_before": "Vormonat %d/%d", "lv_pager": "%d-%d von %d", "lv_pager_levels": "%d.1-%d.8 (%d von %d)",
        "wk_this": "Diese Woche", "wk_last": "Letzte Woche", "wk_date": "%s %%02d.%%02d.", "wk_days": ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"),
        "wk_of": "%d von 7", "wk_over": "Vorbei",
        # the challenges open step by step: per part what opens it, that it is new, the line at the medal
        "chu_off": "Erst Meisterschaft 2 in 150 cc gewinnen", "chu_why": "%s: erst Bronze in Level %d.8",
        "chu_new": ("Neu: Täglich, jeden Tag eine Strecke", "Neu: Speichern hebt Strecken auf", "Neu: Zufall, immer neue Strecken", "Neu: Seed eingeben", "Neu: Monat und Vormonat bei Level"),
        "chu_won": "Neue Medaille: Level %%d.%%d und %s sind offen", "chu_won_what": ("Täglich", "Speichern", "Zufall", "Seed eingeben", "Monat"),
        "lv_locked": "Gesperrt", "lv_why": "Gesperrt: erst Bronze in Level %d.%d",
        "lv_name": "Level %d.%d", "lv_name_month": "Monat %d/%d, Level %d.%d", "ch_next": "Nächstes Level", "ch_next_day": "Nächster Tag",
        "mode_players": ("1 Spieler", "2 Spieler"), "tp_player": "Spieler %d", "tp_starts": "Spieler %d fängt an", "tp_next": "Spieler %d ist dran", "tp_wins": "Spieler %d gewinnt die Runde",
        "tp_tie": "Gleichstand: kein Punkt", "tp_nobody": "Keine Zeit, kein Punkt", "tp_none": "keine Zeit",
        "tp_rules": "Jeder hat %d:%02d Minuten am Stück, die beste Zeit zählt",
        "tp_new": "Neue Strecke", "tp_giveup": "Aufgeben", "tp_reset": "Punkte zurücksetzen",
        "tp_conf": ("Punkte zurücksetzen?", "Der Punktestand geht auf 0 : 0.<br>Spieler 1 fängt die nächste Runde an."), "tp_end": "Fertig",
        "tp_hud": ("%d:%02d", "Zeit um"), "trap_hud": "Fallen", "race_again": "Rennen wiederholen", "tp_r": ("Restzeit %d:%02d", "Die Zeit ist um", "Es fehlen %d.%02d s"), "tp_r_tie": ("Gleichstand, fahr schneller!", "Gleichstand"), "tp_fin": ("Gewonnen", "Verloren"), "tp_ask": "Wähle eine der drei Vorlagen",
        "tp_sum": ("Alle Vorlagen, %s", "Drei Angebote, Mix %%d %%%%, %s"), "tp_sum_traps": ("Fallen aus", "Fallen an"), "traps_set": ("%d Falle gesetzt", "%d Fallen gesetzt"),
        "tr_title": "Regeln", "tr_fixed": "Änderbar vor dem Start der nächsten Runde",
        "trap_row": "Fallen:", "tp_p_head": "Spieler %d, Restzeit %d:%02d",
        "ch_mode": "Herausforderung", "ch_return": "Herausforderungen", "values_none": "Standardwerte", "duel": "Duell", "ch_random": "Zufall", "ch_daily": "Täglich",
        "ch_draw": "Strecke: %s, %d m ab %d %%",
        "ch_best": "Deine Bestzeit heute: %s", "ch_best_none": "Heute noch keine Zeit",
        "ch_p_daily": "Tägliche Herausforderung", "ch_p_random": "Zufällige Herausforderung:",
        "ch_p_date": "%02d.%02d.%d", "ch_l_date": "%02d.%02d.%02d", "ch_p_best": "Bestzeit:", "ch_p_best_none": "noch keine Zeit",
        "ch_r_new": "Neue Bestzeit", "ch_r_won": ("Neue Medaille", "Neue Medaille, Level %d.%d freigeschaltet"), "ch_r_lack": ("Es fehlen %d.%02d s zu Gold", "Es fehlen %d.%02d s zu Silber", "Es fehlen %d.%02d s zu Bronze"),
        "ch_save": "Speichern", "ch_saved": "Gespeichert", "ch_list": "Gespeicherte",
        "conf": ("Herausforderung löschen?", "Vorlage löschen?"),
        "conf_delete": "Ja, löschen", "conf_overwrite": "Ja, überschreiben", "conf_cancel": "Abbrechen",
        "conf_reset": ("Statistik zurücksetzen?", "Erfolge zurücksetzen?"), "conf_reset_yes": "Ja, zurücksetzen",
        "conf_reset_info": ("Alle Zahlen der Statistik gehen auf null.<br>Deine Erfolge bleiben.",
                            "Alle Erfolge und ihr Stand gehen auf null.<br>Deine Statistik bleibt."),
        "st_reset": "Statistik zurücksetzen", "ach_reset": "Erfolge zurücksetzen",
        "chl_title": "Gespeichert", "chl_name": "Gespeichert %d", "chl_no": "Nr. %d", "conf_chl_all": "Alle %d Vorlagen mit ihren Zeiten werden gelöscht.",
        "chl_empty": "Noch keine Herausforderung gespeichert",
        "chl_seed": "Seed eingeben", "chl_seed_title": "Seed eingeben",
        "chl_seed_prompt": "Gib den Seed einer Herausforderung ein:", "chl_count": "%d von %d",
        "chl_seed_bad": "Kein Seed (6 Ziffern, vorne 1 bis 8):",
        "ch_best_any": "Deine Bestzeit: %s", "ch_best_any_none": "Noch keine Zeit",
        "ch_seed": "Seed %u %03u", "ch_preset": "Vorlage:", "ch_driver": "Fahrer:", "ch_choice": "Auswahl:", "ch_choices": ("Alle Vorlagen", "Drei Angebote"), "ch_mix": "Mix %d", "ch_chance": "Mix-Chance:", "ch_known_none": "noch keine Zeit",
        "rs": ("Spitze:", "Schnitt:", "Unfälle:", "Power-ups:", "%d eingesetzt, %d Treffer, %d-mal getroffen"),
        "st_popup": "Erfolg:", "st_button": "Statistik", "st_title": "Statistik", "ach_title": "Erfolge",
        "st_ach": "Erfolge: %d von %d", "st_none": "noch keiner",
        "st_names": (("Rennzeit", "Gefahrene Strecke", "Höchstgeschwindigkeit", "Bester Schnitt", "Rennen", "Siege"),
                     ("Mittlerer Platz", "Meisterschaften", "Neue Bestzeiten", "Herausforderungen"),
                     ("Tägliche Serie", "Power-ups", "Von Power-ups getroffen", "Unfälle")),
        "st_l1": "%d h %02d min<br>%d km<br>%d km/h<br>%d km/h (%s)<br>%d, davon %d gegen Computer-Karts<br>%d",
        "st_l2": "%d.%d<br>%d<br>%d im Zeitfahren<br>%d: {gold}, {silver}, {bronze}, ohne %d",
        "st_l3": "%d Tage, die längste %d Tage<br>%d eingesetzt, %d Treffer<br>%d-mal<br>%d",
        "ach_done": "Erreicht!", "ach_prog": "Stand: %d von %d", "ach_presets": "Gewinne noch mit jeder dieser %d Vorlagen ein Rennen: %s.",
        "ach": {"m50": ("Meister 50 cc", "Gewinne eine Meisterschaft in 50 cc."),
                "m100": ("Meister 100 cc", "Gewinne eine Meisterschaft in 100 cc."),
                "m150": ("Meister 150 cc", "Gewinne eine Meisterschaft in 150 cc."),
                "m200": ("Meister 200 cc", "Gewinne eine Meisterschaft in 200 cc."),
                "m250": ("Meister 250 cc", "Gewinne eine Meisterschaft in 250 cc."),
                "mtune": ("Tuning-Meister", "Gewinne eine Meisterschaft in der Tuning-Klasse."),
                "grand": ("Großmeister", "Gewinne jede Meisterschaft in jeder Klasse."),
                "kmh250": ("250 km/h", "Fahre in 250 cc 250 km/h schnell."),
                "kmh500": ("500 km/h", "Fahre 500 km/h schnell, bevor Du in diesem Rennen eine Turbodose einsetzt."),
                "km100": ("100 km", "Fahre insgesamt 100 km."),
                "km1000": ("1000 km", "Fahre insgesamt 1000 km."),
                "gold": ("Gold!", "Gewinne eine Goldmedaille in einer Herausforderung."),
                "dgold10": ("Goldene Tage", "Gewinne an 10 Tagen Gold in der täglichen Herausforderung."),
                "week": ("Eine Woche", "Fahre eine Woche lang, von Montag bis Sonntag, jede tägliche Herausforderung an ihrem Tag."),
                "records10": ("Phantomjäger", "Schlage im Zeitfahren 10-mal Dein eigenes Phantom."),
                "rival200": ("Kopf an Kopf", "Gewinne ein Rennen gegen nur einen Computer-Kart mit Tempo 200 %, verbessert."),
                "used100": ("Power-up-Profi", "Setze 100 Power-ups ein."),
                "noitems": ("Ohne Hilfe", "Gewinne ein Rennen, ohne ein Power-up einzusammeln."),
                "f1": ("Formel 1", "Gewinne ein Rennen in der Tuning-Klasse mit der Vorlage Formel 1."),
                "presets": ("Alle Vorlagen", "Gewinne mit jeder der %d Vorlagen ab Rakete ein Rennen." % len(PRESETS_OWN)),
                "ch50": ("Herausforderer", "Fahre 50 Herausforderungen zu Ende."),
                "perfect": ("Perfektes Rennen", "Gewinne ein Rennen in 150 cc bis 250 cc ohne Unfall und ohne Treffer."),
                "allhit": ("Jeder kriegt was", "Triff in einem Rennen jedes andere Kart mit einem Power-up."),
                "lapshit": ("Erzfeind", "Triff dasselbe Kart in jeder Runde eines Rennens ab drei Runden."),
                "escape": ("Entkommen", "Lass eine Lenkrakete, die Dich im Visier hat, höchstens %d m neben Dir explodieren:"
                           " ohne Schutzschild, Blaulicht und Zurücksetzen." % PU_ESCAPE_M),
                "sniper": ("Scharfschütze", "Triff ein Kart mit einer Glibberkugel, die mindestens %d m weit geflogen ist."
                           % PU_SNIPER_M),
                "xfield": ("Rückspiegel", "Triff ein Kart direkt hinter Dir mit dem X-Feld."),
                "fake": ("Täuschung", "Leg eine Fakebox neben eine echte Item-Box und triff damit ein Kart."),
                "hole": ("Volltreffer", "Wirf ein Wurfloch genau vor das Kart vor Dir."),
                "shield": ("Abgeprallt", "Lass eine Lenkrakete an Deinem Schutzschild abprallen."),
                "hits500": ("Power-up-Meister", "Triff %d-mal ein Kart mit einem Power-up." % HITS_N),
                "boxes": ("Geschenkesammler", "Sammle in jeder Runde eines Rennens jede Item-Box ein."
                          " Eine aus jeder Reihe genügt."),
                "comeback": ("Aufholjagd", "Gewinne ein Rennen ab zwei Runden, in dem Du zu Beginn der letzten Runde Letzter warst."),
                "ram": ("Platz da!", "Ramme mit dem Blaulicht ein Kart, sodass es einen Unfall baut oder von der Strecke fällt."),
                "crashes15": ("Stehaufmännchen", "Gewinne ein Rennen in 150 cc bis 250 cc trotz mindestens %d Unfällen."
                              % CRASHES_N),
                "photo": ("Turbofinish", "Überhole in den letzten %d Sekunden eines Rennens mit der Turbodose zum Sieg."
                          % PHOTO_S),
                "hundred49": ("Hundert gegen %d" % ACH_OPP, "Hole %d Punkte in einer Meisterschaft in 250 cc gegen %d"
                              " Computer-Karts, sonst ohne eigene Einstellungen." % (HUNDRED_POINTS, ACH_OPP)),
                "pros": ("Profis", "Gewinne ein Rennen in 250 cc gegen %d Computer-Karts<br>mit der Vorlage Profis bei Pro Fahrer." % ACH_OPP),
                "david": ("David gegen Goliath", "Gewinne ein Rennen einer Meisterschaft mit Größe %d %% gegen mindestens"
                          " %d Computer-Karts, alle mit Größe %d %%." % (DAVID_DU, DAVID_MIN, DAVID_OPP)),
                "lvall": ("Alle Level geschafft", "Gewinne in jedem der %d Level eine Medaille." % ACH_LISTS["lvall"]),
                "lv48": ("Goldsammler", "Gewinne Gold in jedem der %d Level." % ACH_LISTS["lv48"]),
                "lvmonth": ("Goldener Monat", "Gewinne Gold in jedem der %d Level eines Monats." % ACH_LISTS["lvmonth"]),
                "drivers7": ("Alle am Steuer", "Fahre im Zeitfahren mit jedem der 7 Fahrer eine Zeit,<br>alle auf derselben Strecke und in derselben Klasse."),
                "mix10": ("Gut gemixt", "Fahre Herausforderungen mit %d verschiedenen Mix-Vorlagen zu Ende." % ACH_LISTS["mix10"])},
        "medals": ("Gold", "Silber", "Bronze"),
        "volumes": ("Lautstärke Musik", "Lautstärke Effekte"),
        "ch_r_medals": ("Goldmedaille", "Silbermedaille", "Bronzemedaille"),
        "ch_r_none": "Keine Medaille",
        "chars": ("Moorhuhn", "Lesshuhn", "Moorfrosch", "Pumpkin", "Schneemann", "Kröt", "Hank"),
        "new_row": "Verbesserte Fahrer", "karts_row": "Computer-Karts",
        "items": "Items", "item_respawn": "Neue Box", "item_special": "Spezial-Items",
        "item_respawn_info": "Wie schnell kommt eine Item-Box wieder,<br>nachdem ein Kart sie genommen hat?"
                             "<br>3 s: wie im Spiel.",
        "item_special_info": "Wie oft ist ein Item ein Spezial-Item, dreimal so stark?"
                             "<br>Es ist größer, wirkt länger oder fliegt weiter."
                             "<br>Gilt für alle Karts. Dein Item leuchtet dann golden.",
        "peritem_row": "Pro Item",
        "items_all_infos": ("Wie groß sind Glibberkugel, Wurfloch, Fakebox und X-Feld?"
                            "<br>Große treffen auch weiter.<br>100 %: wie im Spiel.",
                            "Wie lange hält ein Treffer ein Kart auf? Gilt für Lenkrakete,"
                            "<br>Glibberkugel, Wurfloch, Fakebox und X-Feld.<br>100 %: wie im Spiel.",
                            "Wie lange wirken Blaulicht, Schutzschild und Turbodose?"
                            "<br>100 %: wie im Spiel, 8 s, 15 s und 5 s."),
        "peritem_info": "Aus: Was darunter steht, gilt für jedes Item."
                        "<br>Sonst: jedes Item hat eigene Werte, nach der gewählten Vorlage."
                        "<br>Enter zeigt alle Vorlagen.",
        "itml_title": "Vorlagen pro Item",
        "item_names": ("Lenkrakete", "Glibberkugel", "Blaulicht", "Schutzschild", "Wurfloch", "Fakebox", "X-Feld",
                       "Turbodose"),
        "itemd_cols": ("Anteil", "Spezial", "Größe", "Dauer", "Schub", "Treffer", "Reichweite", "Liegezeit", "Tempo"),
        "range_to": " bis ",
        "itemd_heads": ("Anteil", "Spezial", "Stärken"),
        "item_all": "Alle Items",
        "itemd_str": ("wie im Spiel", "geändert"),
        "itemd_mixed": "verschieden",
        "itemd_line_none": "alle Stärken wie im Spiel",
        "itemd_line_end": "Enter oder Klick: die Stärken ändern",
        "itemx_title": "Stärken: %s",
        "itemd_place": "Platz",
        "itemd_never": "Nie",
        "itemd_info": ("Wie oft bekommt ein Kart dieses Item? Die Anteile zählen zueinander,"
                       "<br>ihre Summe muss nicht 100 sein. Mit eigenen Anteilen hängt das Item"
                       "<br>nicht mehr vom Platz ab. Alle 0 (Platz): wie im Spiel.",
                       "Wie oft ist dieses Item ein Spezial-Item, dreimal so stark?"
                       "<br>Gilt in Prozent, für jedes Kart.",
                       "Wie groß ist das Item: wie weit reicht sein Treffer, wie groß sieht es aus?"
                       "<br>100 %: wie im Spiel.",
                       "Wie lange wirken die Items, in % ihrer eigenen Zeit?"
                       "<br>100 %: wie im Spiel, Blaulicht 8 s, Schutzschild 15 s, Turbodose 5 s.",
                       "Wie stark schiebt das Item Dein Kart an?<br>100 %: wie im Spiel.",
                       "Wie lange hält ein Treffer das Kart auf?"
                       "<br>100 %: wie im Spiel, {} s, je nach Item und Fahrer.",
                       "Wie weit fliegt oder sucht das Item?<br>100 %: wie im Spiel.",
                       "Wie lange bleibt das Item liegen, bis es verschwindet?"
                       "<br>Nie: bis ein Kart hineinfährt, wie im Spiel.",
                       "Wie schnell fliegt die Lenkrakete?"
                       "<br>100 %: wie im Spiel. Nie langsamer als die Karts."),
        # of the Lenkrakete alone (in the place of the one of "Reichweite" above)
        "rocket_reach_info": "Wie weit fliegt und sucht die Lenkrakete?"
                             "<br>Mit mehr ist sie auch größer, mit weniger kleiner."
                             "<br>100 %: wie im Spiel.",
        # of one item, {}: the game's time in s (hit_text): "Dauer", "Treffer" (a burned kart, Wurfloch, X-Feld)
        "itemd_time_info": ("Wie lange wirkt das Item?<br>{} s: wie im Spiel.",
                            "Wie lange hält ein Treffer das Kart auf? Danach fährt es weiter."
                            "<br>100 %: wie im Spiel, {} s, je nach Fahrer."
                            "<br>Mit mehr bleibt es länger verbrannt stehen.",
                            "Wie lange ist ein Kart weg, das ins Wurfloch fällt?"
                            "<br>100 %: wie im Spiel, {} s, je nach Fahrer.",
                            "Wie lange bremst das X-Feld ein Kart?<br>100 %: wie im Spiel, {} s."),
        "itml_names": {"ip_std": "Standard", "ip_equal": "Alle gleich", "ip_attack": "Nur Angriff",
                       "ip_speed": "Nur Tempo", "ip_strong": "Starke Items", "ip_weak": "Schwache Items",
                       "ip_chaos": "Chaos", "ip_bigtraps": "Große Fallen", "ip_longstop": "Lang gestoppt",
                       "ip_shortstop": "Kurz gestoppt", "ip_trapchaos": "Fallen-Chaos",
                       "ip_lucky": "Wundertüte", "ip_jackpot": "Jackpot", "ip_turbolotto": "Turbo-Lotto",
                       "ip_trapmix": "Fallen-Mix",
                       "ip_rockets": "Raketenhagel", "ip_slime": "Glibberschlacht", "ip_holes": "Nur Löcher", "ip_smallbig": "Klein, aber oho", "ip_triple": "Dreierpack"},
        "itml_info": {
            "changed": "Deine Werte, noch nicht gespeichert.<br>Bearbeiten, dann Kopie speichern: ein eigener Platz.",
            "own": "Deine eigene Vorlage.<br>Bearbeiten ändert sie und speichert von selbst.",
            "ip_std": "Die Items wie im Spiel: nach Platz gezogen,<br>jede Stärke 100 %.",
            "ip_equal": "Jedes Item gleich oft,<br>egal auf welchem Platz.",
            "ip_attack": "Nur Lenkrakete, Glibberkugel, Wurfloch,<br>Fakebox und X-Feld.",
            "ip_speed": "Nur Blaulicht und Turbodose.",
            "ip_strong": "Jede Stärke 400 %, nur Treffer 200 %,<br>die Items nach Platz.",
            "ip_weak": "Jede Stärke 25 %,<br>die Items nach Platz.",
            "ip_chaos": "Mehr Angriffs-Items, jedes 3-mal, 30 % Spezial (1-mal):<br>groß, schnell und lang, aber mit kurzen Treffern.",
            "ip_bigtraps": "Nur Wurfloch, Fakebox und X-Feld,<br>viermal so groß.",
            "ip_longstop": "Nur Lenkrakete, Glibberkugel, Wurfloch,<br>Fakebox und X-Feld, Treffer halten doppelt so lange auf.",
            "ip_shortstop": "Nur Lenkrakete, Glibberkugel, Wurfloch,<br>Fakebox und X-Feld, Treffer halten nur halb so lange auf.",
            "ip_trapchaos": "Wurfloch, Fakebox und X-Feld, 3-mal, doppelt so<br>groß, 70 % Spezial-Items (1-mal), kurze Treffer.",
            "ip_lucky": "50 % normal, 25 % halb so stark (blau), 25 %<br>doppelt (gold), und jede Variante 1- bis 5-mal.",
            "ip_jackpot": "Die Items wie im Spiel,<br>aber jedes zehnte ist viermal so stark (gold).",
            "ip_turbolotto": "Nur Blaulicht und Turbodose in vier Varianten:<br>von halb so stark (blau) bis viermal so stark (gold).",
            "ip_trapmix": "Nur Wurfloch, Fakebox und X-Feld: normal,<br>klein mit langen Treffern oder groß mit kurzen.",
            "ip_rockets": "80 % Lenkraketen, von klein und flink (3-mal)<br>bis riesig und rasend schnell, 20 % Schutzschilde.",
            "ip_slime": "Nur Glibberkugeln in fünf Varianten, von klein<br>und schnell (5-mal) bis achtmal so groß (gold).",
            "ip_holes": "Nur Wurflöcher in fünf Größen, alle gleich oft:<br>50 (5-mal), 100, 200 (3-mal), 300 und 400 %.",
            "ip_smallbig": "Nur Items, die ein Kart stoppen: kleine (blau)<br>viermal so lange, große (gold) nur ganz kurz.",
            "ip_triple": "Die Items wie im Spiel,<br>aber jedes kannst Du dreimal benutzen."},
        "itml_heads": ("Eigene", "Anteile", "Stärke", "Fallen"),
        # the variants of an item (1.14): the grid's column and hint, the page
        "vars_head": "Varianten", "vars_line_end": "Enter oder Klick: die Varianten ändern",
        "vars_title": "Varianten: %s", "vars_normal": "Normal", "vars_special": "Spezial", "vars_n": "Variante %d",
        "vars_del": "Löschen", "vars_new": "Neue Variante", "chg_vars": "%d Varianten",
        "vars_look": "Symbol", "vars_num": "Anzahl",
        "vname_info": "Enter oder Klick: ein eigener Name für diese Variante,<br>bis zu %d Zeichen.",
        "vname_title": "Variante umbenennen", "vname_prompt": "Neuer Name, bis zu %d Zeichen:<br>(leer lassen für: %%s)",
        "vars_info_share": "Wie oft ist dieses Item die Variante? Die Anteile zählen zueinander,"
                           "<br>ihre Summe muss nicht 100 sein. Daneben steht ihr Teil in Prozent.<br>Alle 0: immer %s.",
        "vars_info_num": "Wie oft kannst Du das Item benutzen? Jeder Druck auf die Taste verbraucht"
                         "<br>eins, das Symbol im Rennen zählt herunter. Eine neue Box ersetzt den Rest.",
        "vars_info_look": "Symbol: %s<br>So zeigt das Rennen, dass Du diese Variante hast.",
        "vars_info_del": "Löscht diese Variante.",
        "vars_info_new": "Eine weitere Variante mit dem Anteil %d, sonst wie die letzte.<br>Fünf sind möglich.",
        "vars_colors": ("ohne Farbe", "blau", "gold"), "vars_sizes": ("klein", "normal groß", "groß"), "vars_look_std": "wie im Spiel",
        "routes_row": "Abkürzungen", "routes_value": "Abkürzungen",
        "routes": ("Nur Du", "Auch Gegner"),
        "routes_info": "Wer fährt Abkürzungen?<br>Nur Du: wie im Spiel."
                       "<br>Auch Gegner: in den letzten Runden vorne seltener.",
        "startpos_row": "Startplatz", "startpos": ("nach Wertung", "ganz hinten"),
        "startpos_info": "Wo startest Du in einer Meisterschaft?<br>Nach Wertung: wie im Spiel."
                         "<br>Ganz hinten: in jedem Rennen vom letzten Platz.",
        "karts_info": "Wie viele Computer-Karts fahren mit?<br>6 (zu zweit 5): wie im Spiel. Mehr: Kopien fahren mit (Hank 2 ...)."
                      "<br>Zufall: 1 bis 49, neu für jede Meisterschaft.",
        "new_info": "Wie viele der sechs Fahrer nehmen die gelernte Linie?"
                    "<br>Sie bremsen vor Kurven und kommen seltener von der Strecke ab.<br>0: wie im Spiel. Kopien ebenso: Hank 2 fährt wie Hank.",
        "size_all_value": "Größe %d %%",
        "size_all_info": "Gilt für alle Karts, auch Deins, in Rennen gegen Computer-Karts.<br>Große Karts sind schwerer, kleine leichter.",
        "perchar_row": "Pro Fahrer",
        "perchar_info": "Aus: Tempo, Verbesserte Fahrer und Größe darunter gelten für alle."
                        "<br>Sonst: jeder Fahrer hat eigene Werte, nach der gewählten Vorlage."
                        "<br>Enter zeigt alle Vorlagen.",
        "cp_equal": "Gleich schnell", "cp_rival": "Rivale", "cp_reverse": "Umgekehrt", "cp_pros": "Profis",
        "cp_giants": "Riesen", "cp_dwarfs": "Zwerge", "cp_david": "David gegen Goliath",
        "cp_snowmen": "Schneemänner", "cp_chaos": "Chaos", "cp_std": "Standard",
        "cp_goliath": "Goliath", "cp_bullies": "Rempler", "cp_half": "Halb und halb", "cp_hens": "Hühner-Duell", "cp_mouse": "Maus und Elefant",
        "figl_heads": ("Eigene", "Tempo", "Größe", "Fahrer"),
        "figl_info": {
            "changed": "Deine Werte, noch nicht gespeichert.<br>Bearbeiten, dann Kopie speichern: ein eigener Platz.",
            "own": "Deine eigene Vorlage.<br>Bearbeiten ändert sie und speichert von selbst.",
            "cp_std": "Die Gegner wie im Spiel:<br>das Tempo der Klasse, Größe 100 %.",
            "cp_equal": "Jeder Fahrer mit der Höchstgeschwindigkeit<br>des schnellsten, in jeder Klasse und jedem Tuning.",
            "cp_rival": "Schneemann fährt mit 200 %,<br>die anderen im Tempo des Spiels.",
            "cp_reverse": "Die Langsamen schnell, die Schnellen langsam:<br>Tempo 50 bis 200 %.",
            "cp_pros": "Alle Fahrer mit 150 % und verbessert.<br>Für den Erfolg Profis.",
            "cp_giants": "Computer-Karts 400 % groß,<br>dein Kart wie immer.",
            "cp_dwarfs": "Computer-Karts 25 % groß,<br>dein Kart wie immer.",
            "cp_david": "Computer-Karts 200 %% groß,<br>dein Kart 50 %%. Für den Erfolg"
                        "<br>David gegen Goliath ab %d Computer-Karts." % DAVID_MIN,
            "cp_snowmen": "Nur Schneemann ist an:<br>alle Computer-Karts sind Schneemänner.",
            "cp_chaos": "Jeder Fahrer mit eigener Größe<br>und eigenem Tempo.",
            "cp_goliath": "Dein Kart 200 % groß,<br>die Computer-Karts nur 50 %.",
            "cp_bullies": "Computer-Karts 50 % groß, aber 200 % stark.<br>Dein Kart ist normal groß und nur 50 % stark.",
            "cp_half": "Moorhuhn, Moorfrosch, Schneemann und Hank:<br>verbessert, Tempo und Größe 120 %. Sonst wie im Spiel.",
            "cp_hens": "Nur Moorhuhn und Lesshuhn sind an:<br>alle Computer-Karts sind Hühner.",
            "cp_mouse": "Die Schnellen klein, die Langsamen groß:<br>Tempo wie bei Umgekehrt, Größe 50 bis 200 %."},
        "chars_title": "Vorlagen pro Fahrer", "chars_heads": ("Tempo", "Verbessert"),
        "yesno": ("Nein", "Ja"),
        "char_tempo_info": "Wie schnell ist dieser Fahrer? Wie Tempo auf Gegner.<br>Gilt, solange Pro Fahrer an ist.",
        "char_smart_info": "Nimmt dieser Fahrer die gelernte Linie?<br>Gilt, solange Pro Fahrer an ist.",
        "chars_head_on": "An",
        "char_on_info": "Ist dieser Fahrer als Computer-Kart dabei? Auch dein eigener.<br>Ein Fahrer bleibt immer an."
                        "<br>Gilt, solange Pro Fahrer an ist.",
        "chars_head_size": "Größe", "size_du_name": "Du",
        "chars_head_str": "Stärke", "char_str_same": "wie Größe",
        "char_str_info": "Gewicht bei Zusammenstößen. 100 %: wie dieser Fahrer im Original.<br>Ein starkes Kart schiebt andere weg"
                         " und fährt gleich schnell.<br>Wie Größe: ein doppelt so großes Kart ist doppelt so stark.",
        "str_du_info": "Gewicht deines Karts bei Zusammenstößen (zu zweit: beide Karts).<br>"
                       "100 %: wie dein Fahrer im Original. Das Tempo bleibt gleich.<br>Wie Größe: ein doppelt so großes Kart ist doppelt so stark.",
        "char_size_info": "Kartgröße dieses Fahrers in Prozent.<br>"
                          "Gilt mit Pro Fahrer in Rennen gegen Computer-Karts.",
        "size_du_info": "Größe deines Karts in Prozent (zu zweit: beide Karts).<br>"
                        "Gilt mit Pro Fahrer in Rennen gegen Computer-Karts.",
        "opp_info": "Standard: bis 150 cc 0 %, 200 cc 50 %, ab 250 cc 100 %"
                    "<br>0 %: gebremst wie im Spiel, 100 %: Vollgas wie Du"
                    "<br>über 100 %: mehr Motorkraft als Du, unter 0 %: langsamer",
        "info": ("Länge der Übersetzung, wie der Faktor einer Klasse:<br>länger: höhere Höchstgeschwindigkeit."
                 "<br>150 cc: 1.30, 200 cc: 1.47, 250 cc: 1.55",
                 "Schub des Motors, und wie viel davon die Reifen<br>auf die Straße bringen."
                 "<br>150 cc: 100 %, 200 cc: 150 %, 250 cc: 200 %",
                 "Griff der Reifen, seitlich und in Fahrtrichtung.<br>Wenig Haftung: die Räder drehen durch,"
                 "<br>das Kart rutscht. 100 %: der Wert des Fahrers",
                 "Masse des Karts. Leicht: schneller Antritt, aber<br>weniger Höchstgeschwindigkeit."
                 "<br>100 %: der Wert des Fahrers",
                 "Bremskraft.<br>100 %: der Wert des Fahrers",
                 "Größter Lenkeinschlag.<br>100 %: der Wert des Fahrers",
                 "Drückt das Kart mit der Geschwindigkeit auf die Straße:<br>mehr Griff in Kurven,"
                 " weniger Höchstgeschwindigkeit.<br>100 %: der Wert des Fahrers",
                 "Schwerkraft des ganzen Rennens: alle Karts<br>und losen Gegenstände."
                 "<br>100 %: wie im Spiel. Wenig: weite Sprünge"),
    },
    "en": {
        "language": ("Language", "English"),
        "phys": "60 FPS driving physics", "off": "Off", "on": "On", "tuning": "Tuning",
        "unlock_all": "Everything unlocked",
        "v11": "V1.1 data", "v11_builtin": "On (game data)", "restart": "(restart)", "res": "Resolution", "res_button": "Choose",
        "upd": "Check for updates", "upd_button": "Update to %s available", "groups": ("Sound and graphics", "Game"),
        "opt_volumes": ("Music", "Effects"), "quality": "Quality", "qualities": ("Low", "Medium", "High"),
        "rows": ("Gearing", "Engine power", "Grip", "Weight", "Brakes", "Steering",
                 "Downforce", "Gravity"),
        "limit": ("Pushing the limits: still raceable", "Right at the limit: only just raceable"),
        "points": "challenge %d, risk %d", "points_low": "Challenge %%d (pushing the limits from %d), risk %%d",
        "points_over": "Challenge %%d, risk %%d: too risky (raceable up to %d)",
        "next": "Next", "back": "Back",
        "kart": "Kart", "world": "World", "preset": "Preset",
        "presets": ("50 cc", "100 cc", "150 cc", "200 cc", "250 cc", "Rocket", "Formula 1",
                    "Rally", "Black Ice", "Brake Failure", "Heavyweight", "Featherweight",
                    "Feather Light", "300 cc", "Snail", "Madness", "Moon Ride", "Moon Rocket",
                    "Jupiter", "Maximum Energy"),
        "unsaved": "Unsaved", "own_default": "Custom",
        "pick_heads": ("Own", "Fast", "Different", "Classes"),
        "pick_changed": "Changed", "edit": "Edit",
        "erw_values": ("Pace %d %%", "improved %d", "karts %s", "at the back", "Special %d %%", "Box respawn %s"),
        "all_presets": "All presets", "erw": "Advanced", "erw_random": "Random", "erw_std": "Defaults", "erw_hint": "Enter: Edit", "shot": ("F12: Screenshot", "Screenshot saved", "Screenshot not saved"), "hot_r": "R: Random", "hot_std": "Del: Default", "hot_preset": "Del: as in preset", "hot_saved": "Del: as saved",
        "chg_more": "+ %d more", "chg_all": "All", "chg_du": "Your kart", "chg_changed": "%s (changed)",
        "chg_only": ("Only %s", "Without %s", "traps", "All drivers", "All items"),
        "reset_vals": ("default", "at once"), "reset_rows": ("Water / abyss", "Track border", "Reset key"),
        "reset_short": ("water %s", "border %s", "key %s"),
        "opp_tab": "How many karts race against you, where do you start, and how fast are the opponents?",
        "items_tab": "How quickly does an item box come back, and how strong are the items?",
        "reset_tab": "Laps and gravity of the races,<br>and how long a kart waits until it is back on the road.",
        "tv": "Track variants", "tv_values": ("Original", "Reversed", "Mirrored", "Reversed + mirrored"), "tv_height": "Height %d %%",
        "tv_gone": "File is missing", "tv_info": "The tracks in a championship.<br>Your own tracks from the editor (.txt) go into the<br>folder data/tracks and are then here too.", "tv_short": "variants: %d",
        "grav_info": "Gravity in all races of the championship.<br>Default: as in the game, in the tuning class the value of the preset.", "grav_short": "gravity %d %%",
        "lap_times": ("Lap", "Total"), "laps": "Laps", "laps_short": "laps %d", "laps_info": "How many laps does a race of a championship have?"
                                     "<br>3: as in the game.",
        "reset_infos": ("How long does a kart that fell into water or off the track"
                        "<br>wait until it is back on the road?<br>Default: as in the game, 1.1 to 1.4 s, depending on the driver.",
                        "How long does a kart that touches the border of the track"
                        "<br>wait until it is back on the road?<br>At once: as in the game.",
                        "How long does your kart wait when you put it back"
                        "<br>on the road yourself?<br>At once: as in the game."),
        "chg_chars": ("pace %d %%", "improved", "size %d %%", "strength %d %%"),
        "chg_more_texts": ("default pace", "not improved", "strength as size", "equally often", "by place"),
        "erw_conf": ("Choose at random?", "Choose the defaults?"),
        "erw_conf_info": "Your changed values are not saved in any preset<br>and will be lost.",
        "edit_title": "%s", "edit_changed": " (changed)",
        "tour": (
            ("New: Advanced", "The page *Select Championship* now has the button"
             "<br>*Advanced*. Under *Opponents* you set two things there:"
             "<br><br>*Pace*: how fast the computer karts drive"
             "<br>*Improved drivers*: how many drive a better line"
             "<br><br>Win with a faster *Pace* than the default or with"
             "<br>*Improved drivers*. Then the next settings open."),
            ("New: more karts", "Under *Advanced*, *Opponents* there are three new rows:"
             "<br><br>*Computer karts*: up to 49 opponents in a race"
             "<br>*Starting position*: start a championship at the back"
             "<br>*Shortcuts*: the computer karts take them too"
             "<br><br>Win a championship with one of them changed.<br>Then every driver gets its own values."),
            ("New: Per driver", "Under *Advanced*, *Opponents* there is now *Per driver*:"
             "<br>with it every driver has its own pace and size."
             "<br><br>Switch it on and choose a preset under *Drivers*."
             "<br>*Equal pace* is chosen already: all are equally fast."
             "<br><br>The tab *Track* is new too: the number of laps, and how long<br>a kart waits until it is back on the road."
             "<br><br>Win a championship with one of these presets.<br>The items come next."),
            ("New: Items", "*Advanced* now has *Items*:"
             "<br><br>*Box respawn*: how quickly an item box comes back"
             "<br>*Special items*: how often an item is much stronger"
             "<br><br>Under *Drivers*, *Edit* opens all values, and you"
             "<br>can save your own presets."
             "<br><br>Win a championship with changed items."),
            ("New: Per item", "Under *Advanced*, *Items* there is now *Per item*:"
             "<br>with it every item has its own share and strength."
             "<br>Switch it on. *All equal* is chosen already."
             "<br><br>Win a championship with a preset of<br>*Per item* (not *Standard*)."),
            ("New: edit items", "Under *Advanced*, *Items*, *Edit* now opens all values,"
             "<br>and you can save your own presets."
             "<br><br>With *Per item* off, *Size*, *Hit* and *Time*<br>count for all items together."
             "<br><br>Win a championship with your own values<br>for *Per item*. Then every item gets variants."),
            ("New: Tuning", "The *tuning class* is the sixth class. Here you drive"
             "<br>karts and worlds that the game does not have."
             "<br><br>You start with five presets. *300 cc* is chosen"
             "<br>already, so you can drive right away."
             "<br><br>Win a championship in this class.<br>Then all presets open."),
            ("Tuning: everything open", "*Edit* now shows all eight values: also grip, weight,"
             "<br>brakes, steering, downforce and gravity."
             "<br><br>You like a kart? *Save a copy* makes it your own preset."
             "<br>You have room for eight."
             "<br><br>Try a *Gravity* below 50 %: you get long jumps."
             "<br>The line *Pushing the limits* tells you if you can still drive."),
            ("Your first achievement", "You have earned your first achievement."
             "<br><br>All achievements and your stats are under"
             "<br>*Highscore*, *Stats*."),
            ("Your first record", "You have set a record in a time trial."
             "<br><br>This run is now your phantom: in the next time trial"
             "<br>on this track it races against you."
             "<br><br>Beat it, and you race against the new one."),
            ("Tuning: all presets", "The page *Tuning* now shows all presets."
             "<br><br>*Edit* is new too. There you change two values"
             "<br>of the preset that you chose:"
             "<br>*Gearing*: how fast the kart can go"
             "<br>*Engine power*: how strongly it accelerates"
             "<br><br>Try this: take *300 cc* and set both higher."
             "<br><br>Win a championship with changed values.<br>Then the other six open."),
            ("New: Variants", "Every item can now have up to five *variants*:"
             "<br>small and harmless, huge and rare, as you like."
             "<br>Chance decides which one a kart gets."
             "<br><br>*Normal* and *Special* are there already. For the items,"
             "<br>open *Edit* and choose an item under *Variants*."
             "<br><br>The *Icon* shows you in the race"
             "<br>which variant you have. Have fun trying things out!"),
         ("New: Challenges", "*Race Mode* now has *Challenge*:"
             "<br>short stretches against the clock, with medals."
             "<br>"
             "<br>*Level*: 48 tasks. Bronze opens the next level."
             "<br>"
             "<br>*2 players*: you drive the same stretch one after"
             "<br>the other, the faster one gets the point."
             "<br>"
             "<br>As you get further in the levels,"
             "<br>new kinds of challenges open.")),
        "tour_goals": ("Win a championship, then you can change the opponents.",
                       "Next goal: win with a faster Pace or Improved drivers.",
                       "Next goal: change Karts, Starting position or Shortcuts and win.",
                       "Next goal: win with Per driver and a preset.",
                       "Next goal: change something about the items and win.",
                       "Next goal: win with Per item and a preset.",
                       "Next goal: win with a tuning preset to open all of them.",
                       "Next goal: change Gearing or Engine power and win.",
                       "Next goal: win with your own values for Per item."),
        "tour_pick": ("Faster than every class of the game, but still easy to drive.",
                      "Extremely fast with a lot of grip. For quick reactions only!",
                      "Hardly any grip: the kart slides in every corner.",
                      "Little gravity: every crest becomes a long jump.",
                      "Slow and relaxed, for a look at the tracks."),
        "edit_buttons": ("Save", "Rename", "Delete", "Reset", "Back"), "edit_copy": "Save a copy",
        "ph_transfer": "Transfer Phantom Kart", "hs_views": ("Ranking", "Per driver"), "hs_driver": "Driver",
        "edit_full": "All 8 slots are taken: delete an own preset first.",
        "kart_place": "You finished in place %d!",
        "finish_place": "You finished in place %d!",
        "slot": "Slot", "empty": "(empty)",
        "delete": "Delete", "rename_title": "Rename preset",
        "rename_prompt": "New name for slot %d:<br>(leave empty for the default name)",
        "name_taken": "This name is taken already:",
        "hint": "Before you can choose a higher power class,"
                "<br>you have to win both championships first!",
        "unlock": "You have unlocked the %s championship<br>in the %scc class!",
        "first": "first", "second": "second",
        "winter": "Winter", "class_unlocked": "You have unlocked the %s cc class!",
        "tuning_unlocked": "You have unlocked the tuning class!",
        "ach_hidden": ("?", "A hidden achievement. It appears<br>as soon as you can earn it."),
        "erw_last": ("No custom settings", "Counts as default in the highscore lists"),
        "hs_tune": "Tuning: %s", "hs_tune_other": "other values", "ch_custom": "%s: custom settings", "res_custom": "%s, custom settings", "res_custom2": "%s<br>custom settings",
        "opp": "Opponents", "resets": "Track", "opp_row": "Pace", "std": "default", "random": "Random", "class": "Class", "top": "Top speed:", "top_about": "about %d km/h", "top_two": "about %d / %d km/h",
        "ch_left": "%d m to go",
        "lv_tab": "Levels", "lv_month": "Month %d/%d", "lv_month_before": "Last month %d/%d", "lv_pager": "%d-%d of %d", "lv_pager_levels": "%d.1-%d.8 (%d of %d)",
        "wk_this": "This week", "wk_last": "Last week", "wk_date": "%s %%02d/%%02d", "wk_days": ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"),
        "wk_of": "%d of 7", "wk_over": "Over",
        # the challenges open step by step: per part what opens it, that it is new, the line at the medal
        "chu_off": "First win championship 2 in 150 cc", "chu_why": "%s: first win bronze in level %d.8",
        "chu_new": ("New: Daily, a stretch for each day", "New: Save keeps stretches", "New: Random, always new stretches", "New: Enter seed", "New: Month and last month at Level"),
        "chu_won": "New medal, level %%d.%%d and %s unlocked", "chu_won_what": ("Daily", "Save", "Random", "Enter seed", "Month"),
        "lv_locked": "Locked", "lv_why": "Locked: first win bronze in level %d.%d",
        "lv_name": "Level %d.%d", "lv_name_month": "Month %d/%d, level %d.%d", "ch_next": "Next level", "ch_next_day": "Next day",
        "mode_players": ("1 player", "2 players"), "tp_player": "Player %d", "tp_starts": "Player %d starts", "tp_next": "Player %d is next", "tp_wins": "Player %d wins the round",
        "tp_tie": "Tied: no point", "tp_nobody": "No time, no point", "tp_none": "no time",
        "tp_rules": "%d:%02d minutes in one go for each, the best time counts",
        "tp_new": "New stretch", "tp_giveup": "Give up", "tp_reset": "Reset points",
        "tp_conf": ("Reset points?", "The score goes back to 0 : 0.<br>Player 1 starts the next round."), "tp_end": "Done",
        "tp_hud": ("%d:%02d", "Time up"), "trap_hud": "Traps", "race_again": "Repeat Race", "tp_r": ("Time left %d:%02d", "The time is up", "%d.%02d s behind"), "tp_r_tie": ("Tied, drive faster!", "Tied"), "tp_fin": ("You win", "You lose"), "tp_ask": "Choose one of the three presets",
        "tp_sum": ("All presets, %s", "Three offers, Mix %%d %%%%, %s"), "tp_sum_traps": ("traps off", "traps on"), "traps_set": ("%d trap set", "%d traps set"),
        "tr_title": "Rules", "tr_fixed": "You can change them before the next round starts",
        "trap_row": "Traps:", "tp_p_head": "Player %d, time left %d:%02d",
        "ch_mode": "Challenge", "ch_return": "Challenges", "values_none": "Default values", "duel": "Duel", "ch_random": "Random", "ch_daily": "Daily",
        "ch_draw": "Track: %s, %d m from %d %%",
        "ch_best": "Your best time today: %s", "ch_best_none": "No time yet today",
        "ch_p_daily": "Daily challenge", "ch_p_random": "Random challenge:",
        "ch_p_date": "%02d/%02d/%d", "ch_l_date": "%02d/%02d/%02d", "ch_p_best": "Best time:", "ch_p_best_none": "no time yet",
        "ch_r_new": "New best time", "ch_r_won": ("New medal", "New medal, level %d.%d unlocked"), "ch_r_lack": ("%d.%02d s short of gold", "%d.%02d s short of silver", "%d.%02d s short of bronze"),
        "ch_save": "Save", "ch_saved": "Saved", "ch_list": "Saved list",
        "conf": ("Delete challenge?", "Delete preset?"),
        "conf_delete": "Yes, delete", "conf_overwrite": "Yes, overwrite", "conf_cancel": "Cancel",
        "conf_reset": ("Reset stats?", "Reset achievements?"), "conf_reset_yes": "Yes, reset",
        "conf_reset_info": ("All numbers of the stats go back to zero.<br>Your achievements stay.",
                            "All achievements and their progress go back to zero.<br>Your stats stay."),
        "st_reset": "Reset stats", "ach_reset": "Reset achievements",
        "chl_title": "Saved", "chl_name": "Saved %d", "chl_no": "No. %d", "conf_chl_all": "All %d presets go, with their times.",
        "chl_empty": "No challenge saved yet",
        "chl_seed": "Enter seed", "chl_seed_title": "Enter seed",
        "chl_seed_prompt": "Type the seed of a challenge:", "chl_count": "%d of %d",
        "chl_seed_bad": "Not a seed (6 digits, first 1 to 8):",
        "ch_best_any": "Your best time: %s", "ch_best_any_none": "No time yet",
        "ch_seed": "Seed %u %03u", "ch_preset": "Preset:", "ch_driver": "Driver:", "ch_choice": "Choice:", "ch_choices": ("All presets", "Three offers"), "ch_mix": "Mix %d", "ch_chance": "Mix chance:", "ch_known_none": "no time yet",
        "rs": ("Top speed:", "Average:", "Crashes:", "Power-ups:", "%d used, %d hits, hit %d times"),
        "st_popup": "Achievement:", "st_button": "Stats", "st_title": "Stats", "ach_title": "Achievements",
        "st_ach": "Achievements: %d of %d", "st_none": "none yet",
        "st_names": (("Race time", "Distance driven", "Top speed", "Best average", "Races", "Wins"),
                     ("Mean place", "Championships", "New records", "Challenges"),
                     ("Daily streak", "Power-ups", "Hit by power-ups", "Crashes")),
        "st_l1": "%d h %02d min<br>%d km<br>%d km/h<br>%d km/h (%s)<br>%d, %d against computer karts<br>%d",
        "st_l2": "%d.%d<br>%d<br>%d in time trials<br>%d: {gold}, {silver}, {bronze}, no medal %d",
        "st_l3": "%d days, the longest %d days<br>%d used, %d hits<br>%d times<br>%d",
        "ach_done": "Earned!", "ach_prog": "Progress: %d of %d", "ach_presets": "Win one race with each of these %d presets: %s.",
        "ach": {"m50": ("Champion 50 cc", "Win a championship in 50 cc."),
                "m100": ("Champion 100 cc", "Win a championship in 100 cc."),
                "m150": ("Champion 150 cc", "Win a championship in 150 cc."),
                "m200": ("Champion 200 cc", "Win a championship in 200 cc."),
                "m250": ("Champion 250 cc", "Win a championship in 250 cc."),
                "mtune": ("Tuning champion", "Win a championship in the tuning class."),
                "grand": ("Grand champion", "Win every championship in every class."),
                "kmh250": ("250 km/h", "Drive 250 km/h in 250 cc."),
                "kmh500": ("500 km/h", "Drive 500 km/h before you use a turbo can (Turbodose) in that race."),
                "km100": ("100 km", "Drive 100 km in all."),
                "km1000": ("1000 km", "Drive 1000 km in all."),
                "gold": ("Gold!", "Win a gold medal in a challenge."),
                "dgold10": ("Golden days", "Win gold in the daily challenge on 10 days."),
                "week": ("One week", "Drive every daily challenge of one week, Monday to Sunday, each on its own day."),
                "records10": ("Phantom hunter", "Beat your own phantom 10 times in time trials."),
                "rival200": ("Head to head", "Win a race against a single computer kart at Pace 200 %, improved."),
                "used100": ("Power-up pro", "Use 100 power-ups."),
                "noitems": ("No help", "Win a race without picking up a power-up."),
                "f1": ("Formula 1", "Win a race in the tuning class with the preset Formula 1."),
                "presets": ("All presets", "Win a race with each of the %d presets from Rocket on." % len(PRESETS_OWN)),
                "ch50": ("Challenger", "Finish 50 challenges."),
                "perfect": ("Perfect race", "Win a race in 150 cc to 250 cc without a crash and without a hit."),
                "allhit": ("Something for everyone", "Hit every other kart with a power-up in one race."),
                "lapshit": ("Arch enemy", "Hit the same kart in every lap of a race of three or more laps."),
                "escape": ("Escaped", "Let a homing rocket (Lenkrakete) that has locked onto you explode at most %d m from you,"
                           " without a shield, blue light or reset." % PU_ESCAPE_M),
                "sniper": ("Sniper", "Hit a kart with a slime ball (Glibberkugel) that flew at least %d m." % PU_SNIPER_M),
                "xfield": ("Rear mirror", "Hit the kart right behind you with the X field (X-Feld)."),
                "fake": ("Decoy", "Drop a fake box (Fakebox) next to a real item box and hit a kart with it."),
                "hole": ("Bull's eye", "Throw a hole (Wurfloch) right in front of the kart ahead of you."),
                "shield": ("Bounced off", "Let a homing rocket (Lenkrakete) bounce off your shield (Schutzschild)."),
                "hits500": ("Power-up master", "Hit a kart with a power-up %d times." % HITS_N),
                "boxes": ("Gift collector", "Pick up every item box in every lap of a race."
                          " One of each row is enough."),
                "comeback": ("Comeback", "Win a race of two or more laps in which you were last at the start of the last lap."),
                "ram": ("Make way!", "Ram a kart with the blue light (Blaulicht) so that it crashes or falls off the track."),
                "crashes15": ("Never give up", "Win a race in 150 cc to 250 cc in spite of at least %d crashes."
                              % CRASHES_N),
                "photo": ("Turbo finish", "Overtake for the win in the last %d seconds of a race, with a turbo can"
                          " (Turbodose) on." % PHOTO_S),
                "hundred49": ("A hundred against %d" % ACH_OPP, "Score %d points in a 250 cc championship against %d"
                              " computer karts,<br>otherwise without custom settings." % (HUNDRED_POINTS, ACH_OPP)),
                "pros": ("Pros", "Win a 250 cc race against %d computer karts<br>with the preset Pros of Per driver." % ACH_OPP),
                "david": ("David and Goliath", "Win a championship race at size %d %% against at least %d computer karts,"
                          " all at size %d %%." % (DAVID_DU, DAVID_MIN, DAVID_OPP)),
                "lvall": ("All levels done", "Win a medal in each of the %d levels." % ACH_LISTS["lvall"]),
                "lv48": ("Gold collector", "Win gold in each of the %d levels." % ACH_LISTS["lv48"]),
                "lvmonth": ("Golden month", "Win gold in each of the %d levels of one month." % ACH_LISTS["lvmonth"]),
                "drivers7": ("Everyone drives", "Set a time with each of the 7 drivers in time trials,<br>all on the same track and in the same class."),
                "mix10": ("Well mixed", "Finish challenges with %d different Mix presets." % ACH_LISTS["mix10"])},
        "medals": ("Gold", "Silver", "Bronze"),
        "volumes": ("Music volume", "Effects volume"),
        "ch_r_medals": ("Gold medal", "Silver medal", "Bronze medal"),
        "ch_r_none": "No medal",
        "chars": ("Moorhuhn", "Lesshuhn", "Moorfrosch", "Pumpkin", "Snowman", "Kröt", "Hank"),
        "new_row": "Improved drivers", "karts_row": "Computer karts",
        "items": "Items", "item_respawn": "Box respawn", "item_special": "Special items",
        "item_respawn_info": "How soon does an item box come back<br>after a kart took it?"
                             "<br>3 s: as in the game.",
        "item_special_info": "How often is an item a special one, three times as strong?"
                             "<br>It is bigger, lasts longer or flies further."
                             "<br>Counts for all karts. Yours glows gold then.",
        "peritem_row": "Per item",
        "items_all_infos": ("How big are slime ball, black hole, fake box and X-field?"
                            "<br>Big ones also hit from further away.<br>100 %: as in the game.",
                            "How long does a hit stop a kart? Counts for homing missile,"
                            "<br>slime ball, black hole, fake box and X-field.<br>100 %: as in the game.",
                            "How long do siren, shield and turbo can last?"
                            "<br>100 %: as in the game, 8 s, 15 s and 5 s."),
        "peritem_info": "Off: what stands below counts for every item."
                        "<br>Else: each item has its own values, as the chosen preset says."
                        "<br>Enter shows all presets.",
        "itml_title": "Presets per item",
        "item_names": ("Homing missile", "Slime ball", "Siren", "Shield", "Black hole", "Fake box", "X-field",
                       "Power can"),
        "itemd_cols": ("Share", "Special", "Size", "Time", "Push", "Hit", "Reach", "Lying", "Speed"),
        "range_to": " to ",
        "itemd_heads": ("Share", "Special", "Strengths"),
        "item_all": "All items",
        "itemd_str": ("as in the game", "changed"),
        "itemd_mixed": "mixed",
        "itemd_line_none": "every strength as in the game",
        "itemd_line_end": "Enter or click: change the strengths",
        "itemx_title": "Strengths: %s",
        "itemd_place": "rank",
        "itemd_never": "Never",
        "itemd_info": ("How often does a kart get this item? The shares count against each other,"
                       "<br>their sum need not be 100. With own shares the item no longer"
                       "<br>depends on the rank. All 0 (rank): as in the game.",
                       "How often is this item a special one, three times as strong?"
                       "<br>In percent, for every kart.",
                       "How big is the item: how far does its hit reach, how big does it look?"
                       "<br>100 %: as in the game.",
                       "How long do the items last, in % of their own time?"
                       "<br>100 %: as in the game, siren 8 s, shield 15 s, power can 5 s.",
                       "How hard does the item push your kart?<br>100 %: as in the game.",
                       "How long does a hit stop the kart?"
                       "<br>100 %: as in the game, {} s, depending on item and driver.",
                       "How far does the item fly or search?<br>100 %: as in the game.",
                       "How long does the item stay on the track before it goes away?"
                       "<br>Never: until a kart drives into it, as in the game.",
                       "How fast does the homing missile fly?"
                       "<br>100 %: as in the game. Never slower than the karts."),
        "rocket_reach_info": "How far does the homing missile fly and search?"
                             "<br>With more it is larger too, with less smaller."
                             "<br>100 %: as in the game.",
        "itemd_time_info": ("How long does the item last?<br>{} s: as in the game.",
                            "How long does a hit stop the kart? Then it drives on."
                            "<br>100 %: as in the game, {} s, depending on the driver."
                            "<br>With more it stays burned for longer.",
                            "How long is a kart gone that falls into the black hole?"
                            "<br>100 %: as in the game, {} s, depending on the driver.",
                            "How long does the X-field brake a kart?<br>100 %: as in the game, {} s."),
        "itml_names": {"ip_std": "Standard", "ip_equal": "All equal", "ip_attack": "Attack only",
                       "ip_speed": "Speed only", "ip_strong": "Strong items", "ip_weak": "Weak items",
                       "ip_chaos": "Chaos", "ip_bigtraps": "Big traps", "ip_longstop": "Long stop",
                       "ip_shortstop": "Short stop", "ip_trapchaos": "Trap chaos",
                       "ip_lucky": "Lucky bag", "ip_jackpot": "Jackpot", "ip_turbolotto": "Turbo lottery",
                       "ip_trapmix": "Trap mix",
                       "ip_rockets": "Missile storm", "ip_slime": "Slime fight", "ip_holes": "Holes only", "ip_smallbig": "Small but mighty", "ip_triple": "Triple pack"},
        "itml_info": {
            "changed": "Your values, not saved yet.<br>Edit, then Save a copy: a slot of your own.",
            "own": "Your own preset.<br>Edit changes it and saves by itself.",
            "ip_std": "The items as in the game: drawn by rank,<br>every strength 100 %.",
            "ip_equal": "Every item equally often,<br>on any rank.",
            "ip_attack": "Only homing missile, slime ball, black hole,<br>fake box and X-field.",
            "ip_speed": "Only siren and power can.",
            "ip_strong": "Every strength 400 %, only Hit 200 %,<br>the items by rank.",
            "ip_weak": "Every strength 25 %,<br>the items by rank.",
            "ip_chaos": "More attack items, each 3 times, 30 % special (once):<br>big, fast and long, but with short hits.",
            "ip_bigtraps": "Only black hole, fake box and X-field,<br>four times as large.",
            "ip_longstop": "Only homing missile, slime ball, black hole,<br>fake box and X-field, a hit stops you twice as long.",
            "ip_shortstop": "Only homing missile, slime ball, black hole,<br>fake box and X-field, a hit stops you only half as long.",
            "ip_trapchaos": "Only black hole, fake box and X-field, 3 times,<br>twice as large, 70 % special (once), short hits.",
            "ip_lucky": "50 % normal, 25 % half as strong (blue), 25 % twice<br>as strong (gold), and each variant 1 to 5 times.",
            "ip_jackpot": "The items as in the game,<br>but one in ten is four times as strong (gold).",
            "ip_turbolotto": "Only siren and power can in four variants:<br>from half as strong (blue) to four times as strong (gold).",
            "ip_trapmix": "Only black hole, fake box and X-field: normal,<br>small with long hits or large with short ones.",
            "ip_rockets": "80 % homing missiles, from small and nimble<br>(3 times) to huge and lightning fast, 20 % shields.",
            "ip_slime": "Only slime balls in five variants: from small and<br>fast (5 times) to eight times as large (gold).",
            "ip_holes": "Only black holes in five sizes, all equally often:<br>50 (5 times), 100, 200 (3 times), 300 and 400 %.",
            "ip_smallbig": "Only items that stop a kart: small ones (blue)<br>four times as long, large ones (gold) only briefly.",
            "ip_triple": "The items as in the game,<br>but you can use each one three times."},
        "itml_heads": ("Own", "Shares", "Strength", "Traps"),
        "vars_head": "Variants", "vars_line_end": "Enter or click: change the variants",
        "vars_title": "Variants: %s", "vars_normal": "Normal", "vars_special": "Special", "vars_n": "Variant %d",
        "vars_del": "Delete", "vars_new": "New variant", "chg_vars": "%d variants",
        "vars_look": "Icon", "vars_num": "Number",
        "vname_info": "Enter or click: a name of your own for this variant,<br>up to %d characters.",
        "vname_title": "Rename variant", "vname_prompt": "New name, up to %d characters:<br>(leave empty for: %%s)",
        "vars_info_share": "How often is this item the variant? The shares count against each other,"
                           "<br>their sum need not be 100. Beside each stands its part in percent.<br>All 0: always %s.",
        "vars_info_num": "How many times can you use the item? Each press of the key takes one,"
                         "<br>the icon in the race counts down. A new box replaces what is left.",
        "vars_info_look": "Icon: %s<br>This is how the race shows that you have this variant.",
        "vars_info_del": "Deletes this variant.",
        "vars_info_new": "One more variant with a share of %d, otherwise like the last one.<br>There can be five.",
        "vars_colors": ("no color", "blue", "gold"), "vars_sizes": ("small", "normal size", "large"), "vars_look_std": "as in the game",
        "routes_row": "Shortcuts", "routes_value": "shortcuts",
        "routes": ("Only you", "Opponents too"),
        "routes_info": "Who takes shortcuts?<br>Only you: as in the game."
                       "<br>Opponents too: in the last laps, the leaders less often.",
        "startpos_row": "Starting position", "startpos": ("by rank", "at the back"),
        "startpos_info": "Where do you start in a championship?<br>By rank: as in the game."
                         "<br>At the back: from the last place in every race.",
        "karts_info": "How many computer karts race with you?<br>6 (5 with two players): as in the game. More: copies join in (Hank 2 ...)."
                      "<br>Random: 1 to 49, new for every championship.",
        "new_info": "How many of the six drivers take the learned line?"
                    "<br>They brake before corners and leave the track less often.<br>0: as in the game. Copies too: Hank 2 drives like Hank.",
        "size_all_value": "size %d %%",
        "size_all_info": "Counts for all karts, yours too, in races against computer karts.<br>Big karts are heavier, small ones lighter.",
        "perchar_row": "Per driver",
        "perchar_info": "Off: Pace, Improved drivers and Size below count for all."
                        "<br>Else: each driver has its own values, as the chosen preset says."
                        "<br>Enter shows all presets.",
        "cp_equal": "Equal pace", "cp_rival": "Rival", "cp_reverse": "Reversed", "cp_pros": "Pros",
        "cp_giants": "Giants", "cp_dwarfs": "Dwarfs", "cp_david": "David and Goliath",
        "cp_snowmen": "Snowmen", "cp_chaos": "Chaos", "cp_std": "Standard",
        "cp_goliath": "Goliath", "cp_bullies": "Bullies", "cp_half": "Half and half", "cp_hens": "Chicken duel", "cp_mouse": "Mouse + elephant",
        "figl_heads": ("Own", "Pace", "Size", "Drivers"),
        "figl_info": {
            "changed": "Your values, not saved yet.<br>Edit, then Save a copy: a slot of your own.",
            "own": "Your own preset.<br>Edit changes it and saves by itself.",
            "cp_std": "The opponents as in the game:<br>the pace of the class, size 100 %.",
            "cp_equal": "Each driver at the top speed of the fastest one,<br>in every class and tuning.",
            "cp_rival": "Snowman drives at 200 %,<br>the others at the game's pace.",
            "cp_reverse": "The slow ones fast, the fast ones slow:<br>pace 50 to 200 %.",
            "cp_pros": "All drivers at 150 % and improved.<br>For the achievement Pros.",
            "cp_giants": "Computer karts at size 400 %,<br>your kart as always.",
            "cp_dwarfs": "Computer karts at size 25 %,<br>your kart as always.",
            "cp_david": "Computer karts at size 200 %%,<br>your kart at 50 %%. For the achievement"
                        "<br>David and Goliath with %d computer karts or more." % DAVID_MIN,
            "cp_snowmen": "Only Snowman is on:<br>every computer kart is a snowman.",
            "cp_chaos": "Each driver with a size<br>and pace of its own.",
            "cp_goliath": "Your kart at size 200 %,<br>the computer karts only at 50 %.",
            "cp_bullies": "Computer karts at size 50 %, but strength 200 %.<br>Your kart has its normal size and only strength 50 %.",
            "cp_half": "Moorhuhn, Moorfrosch, Snowman and Hank:<br>improved, pace and size 120 %. The others as in the game.",
            "cp_hens": "Only Moorhuhn and Lesshuhn are on:<br>every computer kart is a chicken.",
            "cp_mouse": "The fast ones small, the slow ones large:<br>pace as in Reversed, size 50 to 200 %."},
        "chars_title": "Presets per driver", "chars_heads": ("Pace", "Improved"),
        "yesno": ("No", "Yes"),
        "char_tempo_info": "How fast is this driver? As Pace on Opponents.<br>Counts while Per driver is on.",
        "char_smart_info": "Does this driver take the learned line?<br>Counts while Per driver is on.",
        "chars_head_on": "On",
        "char_on_info": "Does this driver race as a computer kart? Yours too.<br>One driver always stays on."
                        "<br>Counts while Per driver is on.",
        "chars_head_size": "Size", "size_du_name": "You",
        "chars_head_str": "Strength", "char_str_same": "as Size",
        "char_str_info": "Weight in crashes. 100 %: as this driver in the original game.<br>A strong kart pushes others away"
                         " and drives as fast as before.<br>As Size: a kart twice as big is twice as strong.",
        "str_du_info": "Weight of your kart in crashes (two players: both karts).<br>"
                       "100 %: as your driver in the original game. The pace stays the same.<br>As Size: a kart twice as big is twice as strong.",
        "char_size_info": "Kart size of this driver in percent.<br>"
                          "Counts with Per driver in races against computer karts.",
        "size_du_info": "Size of your kart in percent (two players: both karts).<br>"
                        "Counts with Per driver in races against computer karts.",
        "opp_info": "Default: up to 150 cc 0 %, 200 cc 50 %, from 250 cc 100 %"
                    "<br>0 %: held back as in the game, 100 %: full throttle like you"
                    "<br>above 100 %: more engine power than you, below 0 %: slower",
        "info": ("Length of the gearing, like the factor of a class:<br>longer: higher top speed."
                 "<br>150 cc: 1.30, 200 cc: 1.47, 250 cc: 1.55",
                 "Thrust of the engine, and how much of it the tyres<br>put on the road."
                 "<br>150 cc: 100 %, 200 cc: 150 %, 250 cc: 200 %",
                 "Grip of the tyres, sideways and in the driving direction.<br>Little grip: the wheels spin,"
                 "<br>the kart slides. 100 %: the driver's value",
                 "Mass of the kart. Light: quick off the line, but<br>a lower top speed."
                 "<br>100 %: the driver's value",
                 "Brake force.<br>100 %: the driver's value",
                 "Largest steering angle.<br>100 %: the driver's value",
                 "Presses the kart onto the road with its speed:<br>more grip in corners,"
                 " less top speed.<br>100 %: the driver's value",
                 "Gravity of the whole race: every kart<br>and loose object."
                 "<br>100 %: as in the game. Little: long jumps"),
    },
}
# The other languages (lang/); a text that one does not have yet is the English one.
TEXTS |= {code: languages.filled(module.TEXTS, TEXTS["en"]) for code, module in languages.MODULES.items()}
assert all(TEXTS[lang].keys() == TEXTS["de"].keys() for lang in TEXTS)
assert all(len(TEXTS[lang]["info"]) == PRESET_VALUES for lang in TEXTS)
assert all(len(TEXTS[lang]["presets"]) == len(TUNE_PRESETS) and len(TEXTS[lang]["limit"]) == len(TXT_LIMIT)
           and len(TEXTS[lang]["rows"]) == PRESET_VALUES for lang in TEXTS)


# A tab: the open one in the font of the game's headings, the others grey
TAB_ON, TAB_OFF = "<font %s>%%s</font>" % CH_TAB_FONT, "<color %s>%%s</color>" % CH_TAB_GREY


# A cell of the page "Fahrer" behind its character's name: at scale 0.7, the menu's arrows inside the scale
CHAR_CELL, CHAR_CELL_END = "%s: <scale 0.7><marker> ", " <marker></scale>"


def list_name(t, e, presets, names):
    """The name of entry e of a list of presets ("Fahrer", "Items"): 0 "Geändert", 1.. the built-in ones
    (their key in `names`). The own slots have names of their own (figl_name, itml_name in the game)."""
    return t["pick_changed"] if e == 0 else names[presets[e - 1][0]]


def orange(text):
    """The parts between two * in orange, as a group's name; an empty line gets a character
    nobody sees (the game drops a line without one)."""
    parts = text.replace("<br><br>", "<br><color 0 0 0 0>.</color><br>").split("*")
    assert len(parts) % 2, text
    return "".join(TXT_GROUP % p if n % 2 else p for n, p in enumerate(parts))


def look_text(t, look):
    """The look of a variant in words: "gold, groß"; "ohne Farbe, normal groß (wie im Spiel)"."""
    text = "%s, %s" % (t["vars_colors"][look & 15], t["vars_sizes"][look >> 4])
    return text + " (%s)" % t["vars_look_std"] if look == VAR_LOOK_STD else text


def list_infos(t, name0, info0, presets, names, infos):
    """The text lines of a list's entries: their names, their descriptions, and the one of an own slot
    behind them (%s: its name)."""
    out = []
    for e in range(len(presets) + 2):
        name = "%s" if e > len(presets) else list_name(t, e, presets, names)
        info = infos["changed" if e == 0 else "own" if e > len(presets) else presets[e - 1][0]]
        if e <= len(presets):
            out.append((name0 + e, name))
        out.append((info0 + e, "<scale 0.7>%s %s</scale>" % (TXT_GROUP % (name + ":"), info)))
    return out


TV_LOOK = "<scale 0.8><marker> %s <marker></scale>"            # a value of the page "Strecken-Varianten"


def secs_text(value):
    """Hundredths of a second as the pages of "Items" show them ("8 s", "1.3 s"; model.item_secs)."""
    secs, tenths = divmod((value + 5) // 10, 10)
    return "%d.%d s" % (secs, tenths) if tenths else "%d s" % secs


def range_text(times, to):
    """The shortest and longest time (hundredths of a second) without the unit: "1.8 bis 3", "2"."""
    return to.join(dict.fromkeys(secs_text(v)[:-2] for v in times))


def itemd_time_info(t, cell):
    """The explanation of "Dauer" or "Treffer" on an item's page, with how long it is in the game."""
    col, item = cell
    if col == ITEM_COL_DUR:
        return t["itemd_time_info"][0].format(secs_text(ITEM_SECS_STD[cell])[:-2])
    return t["itemd_time_info"][2 if item == PU_HOLE else 3 if item == PU_XFIELD else 1].format(
        range_text(hit_range((item,)), t["range_to"]))


def level_name(lang, level):
    """The name of a level by its id (challenge_level_id; mirrors lv_name): "Level 1.7", "Monat 12/2026, Level 1.7"."""
    t, month, number = TEXTS[lang], level >> LV_MONTH_ID, challenge_level_number(level & 255)
    return t["lv_name_month"] % (month % 12 + 1, month // 12, *number) if month else t["lv_name"] % number


def text_overrides(lang="de", version=None):
    """The patch's texts in one language as (id, text) pairs; version = the patch version on the main menu."""
    from .game_texts import game_texts
    t = TEXTS[lang]
    title = "<font 30px_redoutline>%s</font>"
    row = dict(zip(range(TXT_TUNE_ROW0, TXT_TUNE_ROW0 + 7), t["rows"][:7]))
    r = t["rows"]
    restart = " " + t["restart"]
    lines = [
        (TXT_OPT_GROUPS[0], title % t["groups"][0]), (TXT_OPT_GROUPS[1], title % t["groups"][1]),
        (TXT_OPT_EMPTY, ""),
        (TXT_OPT_VOLUMES[0], "%d %%"), (TXT_OPT_VOLUMES[1], "%d %%"), (215, t["res_button"]),
    ] + [(TXT_OPT_QUALITY + k, q) for k, q in enumerate(t["qualities"])] + [
        (TXT_UNLOCK_OFF, t["off"]), (TXT_UNLOCK_OFF + 1, t["on"]),
        (TXT_TRACK0 + 1, t["winter"]),                        # (the game's own text ends with a space)
        (TXT_PHYS_OPT_OFF, t["off"]), (TXT_PHYS_OPT_OFF + 1, t["on"]),
        (TXT_V11_OFF, t["off"]), (TXT_V11_OFF + 1, t["on"]),
        (TXT_V11_OFF + 2, t["off"] + restart), (TXT_V11_OFF + 3, t["on"] + restart),
        (TXT_V11_BUILTIN, "<color %s>%s</color>" % (CH_TAB_GREY, t["v11_builtin"])),
        (TXT_UPD_ON, t["on"]), (TXT_UPD_ON + 1, t["off"]),
        (TXT_LANG_NAME, t["language"][1]),
    ] + [(TXT_OPT_NAMES + k + len(OPTIONS_NAMED) * sel, "<halign right>" + (TXT_GROUP % name if sel else name))
         for sel in (0, 1)
         for k, name in enumerate(t["opt_volumes"] + (t["res"], t["quality"], t["language"][0], t["unlock_all"], t["phys"], t["v11"], t["upd"]))] + [
        (TXT_UPD_BUTTON, "<scale 0.7><marker> <color 120 255 120 255>%s</color> <marker></scale>" % t["upd_button"]),
        (240, title % t["tuning"]),
        (TXT_TUNE_ROW0, r[0] + ": %d.%02d"),
    ] + [(n, row[n] + ": %d %%") for n in range(TXT_TUNE_ROW0 + 1, TXT_TUNE_ROW0 + 7)] + [
        (TXT_TUNE_ROW8, r[7] + ": %d %%"),
        (TXT_RESET_STD, t["reset_vals"][0]), (TXT_RESET_NOW, t["reset_vals"][1]),
    ] + [(TXT_RESET_ROW0 + k, name + ": %s") for k, name in enumerate(t["reset_rows"])] + [
        (TXT_RESET_INFO0 + k, "<scale 0.6>%s</scale>" % (DESC_GREY % text)) for k, text in enumerate(t["reset_infos"])] + [
        (TXT_ERW_V_RESET0 + k, text) for k, text in enumerate(t["reset_short"])] + [
        (TXT_LAPS_ROW, t["laps"] + ": %d"), (TXT_LAPS_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["laps_info"])), (TXT_ERW_V_LAPS, t["laps_short"]),
        (TXT_GRAV_ROW_STD, "%s: %s" % (r[7], t["reset_vals"][0])), (TXT_GRAV_ROW, r[7] + ": %d %%"),
        (TXT_GRAV_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["grav_info"])), (TXT_ERW_V_GRAV, t["grav_short"]),
        (TXT_TV_TITLE, title % t["tv"]), (TXT_TV_BUTTON, t["tv"]), (TXT_TV_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["tv_info"])),
        (TXT_TV_NAME, "<halign right><scale 0.8>%s</scale>"), (TXT_TV_NAME + 1, "<halign right><scale 0.8>%s</scale>" % (TXT_GROUP % "%s")),
        *((TXT_TV_VALUE0 + k, TV_LOOK % name) for k, name in enumerate(t["tv_values"] + tuple(t["tv_height"].replace("%d", str(v[2])) for v in TRACK_VARIANTS[4:]))),
        (TXT_TV_FILE, TV_LOOK % "%s"), (TXT_TV_GONE, TV_LOOK % t["tv_gone"]), (TXT_ERW_V_TRACKS, t["tv_short"]),
        # the game's own texts 100 and 361 for other numbers of laps
        (TXT_LAPS_LINE, t["lap_times"][0] + " %d: %s"), (TXT_LAPS_LINE_SMALL, "<scale 0.8>%s %%d: %%s</scale>" % t["lap_times"][0]),
        (TXT_LAPS_ALL_SMALL, "<scale 0.8>%s: %%s</scale>" % t["lap_times"][1])] + [
        (TXT_HUD_LAPS + n, "<scale 0.75>%s %%d/%d</scale>" % (t["lap_times"][0], n)) for n in range(1, LAPS_MAX + 1) if n != LAPS_STD
    ] + [(TXT_LIMIT[n], "<scale 0.6><color %s>%s</color> <color %s>(%s)</color></scale>"
          % (color, text, LIMIT_GREY, t["points"])) for n, (color, text) in enumerate(zip(LIMIT_COLORS, t["limit"]))] + [
        (TXT_LIMIT_LOW, "<scale 0.6><color %s>%s</color></scale>" % (LIMIT_GREY, t["points_low"] % LIMIT_PUSH_MIN)),
        (TXT_LIMIT_OVER, "<scale 0.6><color %s>%s</color></scale>"
         % (LIMIT_OVER_COLOR, t["points_over"] % (LIMIT_RISK_MAX - 1))),
        (249, t["preset"] + ": %s"),
    ] + [(preset_text_id(n), name) for n, name in enumerate(t["presets"])] + [
        (TXT_TUNE_OWN, t["unsaved"]),
        (TXT_PICK, "<scale 0.6><marker> %s <marker></scale>"),
        (TXT_PICK_ON, "<scale 0.6><color 120 230 120 255><marker> %s <marker></color></scale>"),
        (TXT_PICK_NONE, "<scale 0.6><color %s>%s</color></scale>" % (CH_TAB_GREY, t["empty"])),
        (TXT_PICK_CHANGED, t["pick_changed"]), (TXT_PICK_EDIT, t["edit"]), (TXT_PICK_RANDOM, t["random"]),
    ] + [(TXT_PICK_HEAD0 + k, "<scale 0.7>" + TXT_GROUP % h + "</scale>")
         for k, h in enumerate(t["pick_heads"])] + [
        # smaller names stand in the middle of their row: <valign center>, the spaces outside give the row its height
        *((TXT_PICK_SMALL + k, "<valign center><scale 0.6> </scale><scale 0.38>%s</scale><scale 0.6> </scale>" % name)
          for k, name in enumerate(("<marker> %s <marker>", "<color 120 230 120 255><marker> %s <marker></color>"))),
        (TXT_ROW_NAME_SMALL, "<valign center> <scale 0.55><marker> %s <marker></scale> "),
        (TXT_EDIT_CHANGED_SMALL, "<scale 0.7>%s</scale><scale 0.6>" + t["edit_changed"] + "</scale>"),
        (TXT_EDIT_TITLE, title % t["edit_title"]),
        (TXT_EDIT_TITLE_SMALL, title % ("<scale 0.7>%s</scale>" % t["edit_title"])),
        (TXT_EDIT_CHANGED, "%s<scale 0.6>" + t["edit_changed"] + "</scale>"),
        (TXT_EDIT_FULL, "<scale 0.6><color 255 140 90 255>%s</color></scale>" % t["edit_full"]),
        (TXT_EDIT_COPY, t["edit_copy"]),
    ] + [(TXT_EDIT_BUTTON0 + k, b) for k, b in enumerate(t["edit_buttons"])] + [
        (TXT_EDIT_CAPTION0, "<scale 0.65>" + TXT_GROUP % t["kart"] + "</scale>"),
        (TXT_EDIT_CAPTION0 + 1, "<scale 0.65>" + TXT_GROUP % t["world"] + "</scale>"),
        (TXT_OWN_DEFAULT, t["own_default"] + " %d"),
        (268, t["slot"] + " %d: %s"),
        (TXT_OWN_VALUES, "<scale 0.6>%s</scale>"), (TXT_VALUES_NONE, t["values_none"]),
        # the page "Erweitert": its button on the championship page and the line under it
        (TXT_ERW_BUTTON, t["erw"]), (TXT_ERW_TITLE, title % t["erw"]),
        # (each part of the lines under the button with its caption in orange)
    ] + [(TXT_ERW_PART0 + k, TXT_GROUP % (t[name] + ":") + " %s") for k, name in enumerate(("tuning", "opp", "items"))] + [
        (TXT_RESET_TAB, t["reset_tab"]), (TXT_OPP_TAB, t["opp_tab"]), (TXT_ITEMS_TAB, t["items_tab"]), (TXT_ERW_PART_RESET, TXT_GROUP % (t["resets"] + ":") + " %s"),
    ] + [
        (first + k, t[infos][p[0]].replace("<br>", " ").replace("%", "%%"))         # (through tune_printf)
        for first, infos, presets in ((TXT_ERW_D_FIGL0, "figl_info", CHAR_PRESETS), (TXT_ERW_D_ITML0, "itml_info", ITEM_PRESETS))
        for k, p in enumerate(presets)] + [
        (TXT_ERW_ROW_LABEL, "<scale 0.55>%s</scale>"), (TXT_ERW_ROW_PLAIN, DESC_GREY),
        (TXT_ERW_ROW_HINT, "<scale 0.55>" + TXT_GROUP % t["erw_hint"] + "<br>%s</scale>"),
        (TXT_ERW_ROW_GAP, "<scale 0.55><color 0 0 0 0>.</color><br>%s</scale>"),
        (TXT_TAB_KEYS, "<valign center><scale 0.8> </scale><scale 0.5><color %s>Q / E</color></scale><scale 0.8> </scale>" % CH_TAB_GREY),
        *((TXT_HOT0 + back + r, "<halign left><scale 0.5><color %s>%s</color></scale></halign>" % (
            CH_TAB_GREY, ", ".join([t["hot_r"]] * r + ([t["hot_" + name]] if name else []))) if back + r else "")
          for name, back in HOT_BACK.items() for r in (0, HOT_R)),
        # the key F12: the hint on the start page, the note after a picture (payload/screenshot.py)
        (TXT_SHOT_HINT, "<font 30px_white><halign left><scale 0.5><color %s>%s</color></scale></halign></font>" % (CH_TAB_GREY, t["shot"][0])),
        *((n, "<font 30px_white><halign left><scale 0.5>%s</scale></halign></font>" % text) for n, text in zip((TXT_SHOT_SAVED, TXT_SHOT_FAILED), t["shot"][1:])),
        (TXT_CHG_MORE, t["chg_more"]), (TXT_CHG_ALL, t["chg_all"]), (TXT_CHG_DU, t["chg_du"]),
        (TXT_CHG_CHANGED, t["chg_changed"]),
    ] + [(TXT_CHG_CHAR0 + k, s) for k, s in enumerate(t["chg_chars"])] + [
        (TXT_CHG_TUNE0 + k, s + (" %d %%" if k else " %d.%02d")) for k, s in enumerate(t["rows"])] + [
        (TXT_CHG_ITEM0 + c, s + (" %s" if c == ITEM_COL_DUR else " %d s" if c == ITEM_COL_LIFE else " %d %%"))
        for c, s in enumerate(t["itemd_cols"])] + [(TXT_CHG_NUM, t["vars_num"] + " %d")] + list(zip(
            (TXT_CHG_ONLY, TXT_CHG_WITHOUT, TXT_CHG_TRAPS, TXT_CHG_EVERY0, TXT_CHG_EVERY0 + 1,
             TXT_CHG_TEMPO_STD, TXT_CHG_SMART_NO, TXT_CHG_STR_SIZE, TXT_CHG_SHARE_EQUAL, TXT_CHG_SHARE_PLACE),
            t["chg_only"] + t["chg_more_texts"])) + [
        (TXT_CHG_DUR_PCT, t["itemd_cols"][ITEM_COL_DUR] + " %d %%"), (TXT_CHG_VARIANT, "%d %% %s"),
        (TXT_CHG_LIFE_NEVER, t["itemd_cols"][ITEM_COL_LIFE] + " " + t["itemd_never"]),
        (TXT_ERW_RANDOM, t["erw_random"]), (TXT_ERW_STD, t["erw_std"]),
        (TXT_ERW_CONF0, title % t["erw_conf"][0]), (TXT_ERW_CONF0 + 1, title % t["erw_conf"][1]),
        (TXT_ERW_CONF_INFO, "<scale 0.7>%s</scale>" % t["erw_conf_info"]),
        # the walkthrough: its pages, the next goal, the short tuning page
    ] + [(TXT_TOUR_TITLE0 + k, title % head) for k, (head, _) in enumerate(t["tour"])] + [
        (TXT_TOUR_TEXT0 + k, "<scale 0.7>%s</scale>" % orange(text)) for k, (_, text) in enumerate(t["tour"])] + [
        (TXT_TOUR_GOAL0 + k, "<scale 0.6>%s</scale>" % (TXT_GROUP % goal)) for k, goal in enumerate(t["tour_goals"])] + [
        (TXT_TOUR_PICK0 + k, "<scale 0.65>%s</scale>" % s) for k, s in enumerate(t["tour_pick"])] + [
    ] + [(TXT_ERW_V_TEMPO + k, value) for k, value in enumerate(t["erw_values"])] + [
        (TXT_ERW_NONE + k, DESC_GREY % text) for k, text in enumerate(t["erw_last"])] + [
        (TXT_CHAMP_OPP_VALUES, "<scale 0.6>%s</scale>"),
        (TXT_PAUSE_LINES, PAUSE_GAP + "<scale 0.6><br>%s</scale>"),
        (TXT_CHAMP_OPP_SMALL, "<scale 0.5>%s</scale>"),
        (TXT_PAUSE_LINES_SMALL, PAUSE_GAP + "<scale 0.45><br>%s</scale>"),
        (271, "<scale 0.6>%s</scale>" % t["empty"]),
        (TXT_PAUSE_CLASS, "<scale 0.6>%s %%s</scale>" % (TXT_GROUP % (t["class"] + ":"))), (TXT_PAUSE_PRESET, "<scale 0.6>%s %%s</scale>" % (TXT_GROUP % (t["preset"] + ":"))),
        (TXT_PAUSE_PHYS, "<scale 0.6>, %s %s</scale>" % (TXT_GROUP % (t["phys"] + ":"), t["off"])),
        (TXT_PAUSE_TOP, "<scale 0.6><br>%s %s</scale>" % (TXT_GROUP % t["top"], t["top_about"])),
        (TXT_TOP, "<scale 0.6><br>%s %s</scale>" % (TXT_GROUP % t["top"], t["top_about"])),
        (TXT_CH_VALUES, "<scale 0.5>%s</scale>" % DESC_GREY),
        (TXT_CH_TOP, "<scale 0.5>%s %s</scale>" % (TXT_GROUP % t["top"], DESC_GREY % t["top_about"])),
        (TXT_SPEED, "<scale 0.75>%d km/h</scale>"),
        (TXT_CH_LEFT, "<scale 0.75>%s</scale>" % t["ch_left"]),
        (TXT_CH_MODE, t["ch_mode"]), (TXT_CH_TITLE, title % t["ch_mode"]), (TXT_DUEL, t["duel"]),
        (TXT_CH_RANDOM, t["ch_random"]), (TXT_CH_DAILY, t["ch_daily"]),
        (TXT_CH_DRAW, "<scale 0.7>%s</scale>" % t["ch_draw"]),
        (TXT_CH_BEST, "<scale 0.7>%s</scale>" % (t["ch_best"] % "%s%s%s")),     # the time in its medal's colour
        (TXT_CH_BEST_NONE, "<scale 0.7>%s</scale>" % t["ch_best_none"]),
        (TXT_CH_DRAW_SEED, "<scale 0.5>%s</scale>" % (DESC_GREY % t["ch_seed"])), (TXT_CH_RETURN, t["ch_return"]), 
        # the button for the next one, on the pages and behind the finish line (each one selected, not, grey); on Täglich it is the next day
        *(text for add, name in ((0, t["ch_next"]), (TXT_CH_NEXT_DAY, t["ch_next_day"])) for text in (
            (TXT_CH_NEXT + add, name), (TXT_CH_NEXT_LOCKED + add, "<color %s>%s</color>" % (BUTTON_GREY, name)),
            (TXT_RACE_PAIR[1][0] + add, "<scale 0.8><color 255 170 0 255>%%s%s%%s</color></scale>" % name), (TXT_RACE_PAIR[1][1] + add, "<scale 0.8>%s</scale>" % name),
            (TXT_RACE_OFF[1] + add, "<scale 0.8><color %s>%s</color></scale>" % (BUTTON_GREY, name)))),
        (TXT_GREY, "<color %s>%%s</color>" % BUTTON_GREY),
        (TXT_CH_DRAW_DATE, "<scale 0.5>%s</scale>" % (DESC_GREY % t["ch_p_date"])),
        *((TXT_CH_ROW0 + k, "<scale 0.8><marker> %s %%s <marker></scale>" % (TXT_GROUP % t[name])) for k, name in enumerate(("ch_preset", "ch_driver"))),
        *((TXT_CH_ROW2 + k, "<scale 0.8><color %s>%s %%s</color></scale>" % (CH_TAB_GREY, t[name])) for k, name in enumerate(("ch_preset", "ch_driver"))),
        (TXT_CH_ROW_MODE, "<scale 0.8><marker> %s %%s <marker></scale>" % (TXT_GROUP % t["ch_choice"])), *((TXT_CH_MODE0 + k, name) for k, name in enumerate(t["ch_choices"])),
        (TXT_CH_ROW_CHANCE, "<scale 0.8><marker> %s %%s <marker></scale>" % (TXT_GROUP % t["ch_chance"])),
        *((TXT_CH_CHANCE0 + k, "%d %%%%" % (CH_CHANCE_STEP * k) + (" (max. %d)" % cap if 0 < k and cap < CH_N_OFFERS else "")) for k, cap in enumerate(CH_CHANCE_CAP)),
        (TXT_CH_KNOWN, "<scale 0.7>%s: %s%s%s</scale>"), (TXT_CH_KNOWN_NONE, "<scale 0.7>%%s: %s</scale>" % t["ch_known_none"]), (TXT_CH_KNOWN_PRESET, "%s, %s"), (TXT_CH_KNOWN_PRESET + 1, "%s"),
        (TXT_CH_OFFER, "<scale 0.6><marker> %s <marker></scale>"), (TXT_CH_OFFER_ON, "<scale 0.6><color 120 230 120 255><marker> %s <marker></color></scale>"),
        (TXT_CH_MIX, t["ch_mix"]), (TXT_CH_TOP_TWO, "<scale 0.5>%s %s</scale>" % (TXT_GROUP % t["top"], DESC_GREY % t["top_two"])),
        (TXT_CH_P_NAME, "<scale 0.6>%s, %s %%s</scale>" % (TXT_GROUP % "%s", TXT_GROUP % t["ch_preset"])),
        (TXT_CH_P_DAILY, "<scale 0.6>%s %s, %s %%s</scale>" % (TXT_GROUP % "%s:", t["ch_p_date"], TXT_GROUP % t["ch_preset"])),
        (TXT_CH_P_SEED, "<scale 0.6>%s, %s %%s</scale>" % (TXT_GROUP % t["ch_seed"], TXT_GROUP % t["ch_preset"])),
        (TXT_CH_P_BEST, PAUSE_GAP + "<scale 0.6><br>%s %%s%%s%%s</scale>" % (TXT_GROUP % t["ch_p_best"])),
        (TXT_CH_P_BEST_NONE, PAUSE_GAP + "<scale 0.6><br>%s %s</scale>" % (TXT_GROUP % t["ch_p_best"], t["ch_p_best_none"])),
        (TXT_CH_P_MEDALS, "<scale 0.6><br>%s</scale>" % ", ".join(
            "<color %s>%s:</color> %%s" % (c, m) for c, m in zip(CH_MEDAL_COLORS, t["medals"]))),
        (TXT_CH_BEST_ANY, "<scale 0.7>%s</scale>" % (t["ch_best_any"] % "%s%s%s")),
        (TXT_CH_BEST_ANY_NONE, "<scale 0.7>%s</scale>" % t["ch_best_any_none"]),
        (TXT_CH_SAVE, t["ch_save"]), (TXT_CH_SAVED, "<color %s>%s</color>" % (BUTTON_GREY, t["ch_saved"])),
        (TXT_CH_LIST, t["ch_list"]), (TXT_CHL_TITLE, title % t["chl_title"]),
    ] + [
        # the tab row of the challenge pages: the active tab as a heading, the others grey; the selection's » « at
        # the tabs' scale (<marker>)
        (base + k, "<scale %s><marker> %s <marker></scale>" % (CH_TAB_SCALE, look % t[name]))
        for base, look in ((TXT_CH_TAB, TAB_OFF), (TXT_CH_TAB_ON, TAB_ON))
        for k, name in enumerate(("lv_tab", "ch_daily", "ch_random", "ch_list"))
    ] + [
        # ... one that is locked: a grey button (item_grey: the colour comes first)
        *((TXT_CHU_TAB0 + k, "<color %s><scale %s><marker> %s <marker></scale></color>" % (BUTTON_GREY, CH_TAB_SCALE, t[name])) for k, name in enumerate(("ch_daily", "ch_random", "ch_list"))),
        (TXT_CHU_OFF, "<scale 0.6>%s</scale>" % (DESC_GREY % t["chu_off"])),
        *((TXT_CHU_WHY0 + k, "<scale 0.6>%s</scale>" % (DESC_GREY % (t["chu_why"] % (what, k + 1)))) for k, what in enumerate(t["chu_won_what"])),
        *((TXT_CHU_NEW0 + k, CH_R_NEW_COLOR % ("<scale 0.6>%s</scale>" % text)) for k, text in enumerate(t["chu_new"])),
        *((TXT_CHU_WON0 + k, CH_R_NEW_COLOR % ("<scale 0.7>%s</scale>" % (t["chu_won"] % what))) for k, what in enumerate(t["chu_won_what"])),
    ] + [
        (base + k, "<scale %s><marker> %s <marker></scale>" % (CH_TAB_SCALE, look % t[name]))
        for base, look in ((TXT_TAB0, TAB_OFF), (TXT_TAB_ON0, TAB_ON))
        for k, name in enumerate(("tuning", "opp", "items", "resets"))
    ] + [
        # the rows of a list: the name (a button) and the other columns, each with a colour tag around it; a time in its medal's colour (ch_tags).
        # <marker>: the menu puts its » « there for the selected row (fn 0x411300), so they take the row's scale (without the tag it adds
        # them around the text, at full size)
        (TXT_CHL_ROW, "<halign left><scale 0.6>%%s<marker> %s <marker>%%s%s</scale></halign>" % (t["chl_no"], CHL_ROW_FILL)),
        (TXT_CHL_CELL, "<halign left><scale 0.6>%s%s%s</scale></halign>"), (TXT_CHL_TIME, "%s%s%s"), (TXT_CHL_DAY, "%%s <scale 0.45>(%s)</scale>" % t["ch_l_date"]),
        # the name of a saved one on the pause page
        (TXT_CHL_NAME, t["chl_name"]), (TXT_CHL_NAME_ALSO, ", " + t["chl_name"]), (TXT_CH_DAILY_NAME, t["ch_p_daily"]), (TXT_CHL_NAME_DAILY, t["chl_name"] + ", " + t["ch_daily"]),
        (TXT_NEXT, t["next"]), (TXT_BACK, t["back"]),
    ] + [(TXT_CONF_TITLE0 + k, title % q) for k, q in enumerate(t["conf"])] + [
        (TXT_CONF_DELETE, t["conf_delete"]), (TXT_CONF_OVERWRITE, t["conf_overwrite"]),
        (TXT_CONF_CANCEL, t["conf_cancel"]),
    ] + [(TXT_CONF_RESET_TITLE0 + k, title % q) for k, q in enumerate(t["conf_reset"])] + [
        (TXT_CONF_RESET, t["conf_reset_yes"]),
        (TXT_ST_RESET, t["st_reset"]), (TXT_ACH_RESET, t["ach_reset"]),
    ] + [(TXT_CONF_RESET_INFO0 + k, "<scale 0.7>%s</scale>" % q) for k, q in enumerate(t["conf_reset_info"])] + [
        # the challenge of two players: the points with larger numbers, the lines, the buttons, in the race
        (TXT_TP_POINTS, "<valign center><scale 0.8>%s  </scale><scale 1.2><color 255 210 60 255>%%d : %%d</color></scale><scale 0.8>  %s</scale>" % (t["tp_player"] % 1, t["tp_player"] % 2)),
        *((n, "<scale 0.8><color 255 210 60 255>%s</color></scale>" % t[k]) for n, k in ((TXT_TP_STARTS, "tp_starts"), (TXT_TP_NEXT, "tp_next"), (TXT_TP_WINS, "tp_wins"), (TXT_TP_TIE, "tp_tie"), (TXT_TP_NOBODY, "tp_nobody"))),
        (TXT_TP_TIME, "<scale 0.7>%s: %%s</scale>" % t["tp_player"]), (TXT_TP_TIME_WIN, "<scale 0.7>%s: %s</scale>" % (t["tp_player"], CH_R_NEW_COLOR)), (TXT_TP_TIME_NONE, "<scale 0.7>%s: %s</scale>" % (t["tp_player"], t["tp_none"])),
        (TXT_TR_BUTTON, t["tr_title"]), (TXT_TR_TITLE, title % t["tr_title"]), (TXT_TR_RESET_OFF, "<color %s>%s</color>" % (BUTTON_GREY, t["tp_reset"])),
        *((n, "<scale 0.8><color %s>%s %%s</color></scale>" % (CH_TAB_GREY, t[k])) for n, k in ((TXT_TR_MODE, "ch_choice"), (TXT_TR_CHANCE, "ch_chance"))), (TXT_TR_FIXED, "<scale 0.6>%s</scale>" % (DESC_GREY % t["tr_fixed"])),
        *((TXT_TP_SUM + 2 * k + on, "<scale 0.6>%s</scale>" % (DESC_GREY % (text % t["tp_sum_traps"][on]))) for k, text in enumerate(t["tp_sum"]) for on in (0, 1)),
        *((TXT_TRAPS_SET + k, CH_R_NEW_COLOR % ("<scale 0.7>%s</scale>" % text)) for k, text in enumerate(t["traps_set"])),
        (TXT_TP_RULES, "<scale 0.6>%s</scale>" % DESC_GREY % (t["tp_rules"] % divmod(int(TP_LIMIT), 60))),
        (TXT_TP_END, t["tp_end"]), (TXT_TP_GIVEUP, t["tp_giveup"]),
        (TXT_TP_NEW, t["tp_new"]),
        # (in the size of the others "Punkte zurücksetzen" does not fit beside "Zurück")
        (TXT_TP_RESET, t["tp_reset"]),
        (TXT_TP_CONF_TITLE, title % t["tp_conf"][0]), (TXT_TP_CONF_INFO, "<scale 0.7>%s</scale>" % t["tp_conf"][1]),
        *((TXT_TP_HUD_LEFT + k, name) for k, name in enumerate(t["tp_hud"])), *((TXT_TP_HUD_BEAT + k, "<scale 0.5>%s</scale>" % (t["tp_player"] % (k + 1))) for k in range(2)), (TXT_TRAP_HUD, "<scale 0.5>%s</scale>" % t["trap_hud"]),
        *((n, "<scale 0.8><color 255 170 0 255>%%s%s%%s</color></scale>" % t[k]) for n, k in ((TXT_RACE_AGAIN, "race_again"), (TXT_RACE_DONE, "tp_end"))),       # (as a selected button, with its » «)
        (TXT_RACE_PAIR[0][1], "<scale 0.8>%s</scale>" % t["race_again"]), (TXT_RACE_OFF[0], "<scale 0.8><color %s>%s</color></scale>" % (BUTTON_GREY, t["race_again"])),       # (as one that is not, and grey)
        # the tabs of Rennmodus: the open one, the other one
        *((base + k, "<marker> %s <marker>" % (look % name)) for base, look in ((TXT_MODE_PLAYERS, TAB_ON), (TXT_MODE_PLAYERS_OFF, TAB_OFF)) for k, name in enumerate(t["mode_players"])),
        # the result pages: the names of the times are those of the race's display, which has them smaller
        *((TXT_CH_R_NAME + k, "<halign left><scale 0.7><color 255 170 0 255>%s</color></scale></halign>" % name)
          for k, name in enumerate((game_texts(lang)[102], t["tp_player"] % 1, t["tp_player"] % 2, game_texts(lang)[TXT_HUD_BEST]))),
        *((TXT_CH_R_MEDAL + k, "<halign left><scale 0.7><color %s>%s</color></scale></halign>" % (c, medal)) for k, (c, medal) in enumerate(zip(CH_MEDAL_COLORS, t["medals"]))),
        *((TXT_CH_R_GOLD + k, "<scale 0.8><color %s>%s%s</color></scale>" % (c, medal, medal_stars(k))) for k, (c, medal) in enumerate(zip(CH_MEDAL_COLORS, t["ch_r_medals"]))),
        (TXT_CH_R_NONE, "<scale 0.8>%s</scale>" % t["ch_r_none"]), (TXT_CH_R_NEW_HEAD, CH_R_NEW_COLOR % ("<scale 0.8>%s</scale>" % t["ch_r_new"])),
        *((TXT_CH_R_LACK + k, "<scale 0.7>%s</scale>" % lack) for k, lack in enumerate(t["ch_r_lack"])),
        (TXT_CH_R_TIME, "<halign right><scale 0.7>%s</scale></halign>"),
        (TXT_CH_R_TIME_NEW, "<halign right><scale 0.7>%s</scale></halign>" % CH_R_NEW_COLOR),
        *((n, "<scale 0.7>%s</scale>" % name) for n, name in zip((TXT_TP_R_LEFT, TXT_TP_R_OVER, TXT_TP_R_LACK, TXT_TP_R_TIE, TXT_TP_R_TIE + 1), t["tp_r"] + t["tp_r_tie"])),
        (TXT_CH_R_NEW, CH_R_NEW_COLOR % ("<scale 0.7>%s</scale>" % t["ch_r_new"])),
        (TXT_TP_R_NEW_TRAPS, (CH_R_NEW_COLOR % "<scale 0.7>%s, </scale>") % t["ch_r_new"] + "%s"),        # (TXT_TRAPS_SET has its colour and its scale)
        *((TXT_CH_R_WON + k, CH_R_NEW_COLOR % ("<scale 0.7>%s</scale>" % won)) for k, won in enumerate(t["ch_r_won"])),
        *((TXT_CH_R_TIME_MEDAL + k, "<halign right><scale 0.7><color %s>%%s</color></scale></halign>" % c) for k, c in enumerate(CH_MEDAL_COLORS)),
        *((TXT_CH_R_STARS + k, "<halign left><scale 0.7><color %s>%s</color></scale></halign>" % (c, medal_stars(k).strip())) for k, c in enumerate(CH_MEDAL_COLORS)),
        (TXT_TP_R_LOST, "<scale 0.8>%s</scale>" % t["tp_fin"][1]),
        *((TXT_TP_FIN_WON + k, "<scale 2>%s</scale>" % text) for k, text in enumerate((CH_R_NEW_COLOR % t["tp_fin"][0], t["tp_fin"][1], t["tp_r_tie"][1]))),
        (TXT_TP_ASK, "<scale 0.7><color 255 210 60 255>%s</color></scale>" % t["tp_ask"]),
        (TXT_TP_P_HEAD, PAUSE_GAP + "<scale 0.6><br>%s, %s</scale>" % (TXT_GROUP % t["tp_p_head"].split(", ")[0], t["tp_p_head"].split(", ")[1])),
        (TXT_TP_NAME, t["ch_mode"]), (TXT_TP_LEVEL, "<scale 0.6>%s</scale>" % (TXT_GROUP % "%s")),
        *((base + k, look % (t["trap_row"], t[name])) for base, look in ((TXT_TRAP_ROW, "<scale 0.8><marker> %s %%s <marker></scale>" % (TXT_GROUP % "%s")), (TXT_TRAP_LABEL, "<scale 0.8><color %s>%%s %%s</color></scale>" % CH_TAB_GREY))
          for k, name in enumerate(("off", "on"))),
        # the start of a challenge's race: its name, its preset
        (TXT_CH_RANDOM_NAME, t["ch_p_random"].rstrip(":")), (TXT_CH_START[0], "<color 255 210 60 %d>%s</color>"), (TXT_CH_START[1], "<scale 0.8><color 255 255 255 %d>%s</color></scale>"),
        # the tab Level: the list and the pager (arrow items), how far, the rows
        # ("[", "]": the arrows, always there; the ones of the selection as small as nothing. The pager's get their colour in ch_rows_look)
        *((n, "<scale 0.6>[ %s ]<scale 0.01><marker><marker></scale></scale>" % name) for n, name in ((TXT_LV_LIST, t["lv_tab"]), (TXT_LV_LIST_MONTH, t["lv_month"]), (TXT_LV_LIST_BEFORE, t["lv_month_before"]),
                                                                                                          (TXT_WK_THIS, t["wk_this"]), (TXT_WK_LAST, t["wk_last"]))),
        # the tabs Level and Täglich: a row has its name or its day as a text (no space at its end: the « would touch the track); the sum of the week
        *((n, "<halign left><scale 0.6>%%s<marker> %%s<marker>%%s%s</scale></halign>" % CHL_ROW_FILL) for n in (TXT_LV_ROW, TXT_WK_ROW)),
        *((TXT_WK_DAY0 + k, t["wk_date"] % name) for k, name in enumerate(t["wk_days"])),
        (TXT_WK_DAYS, t["wk_of"]), (TXT_WK_TIME, "%02d:%02d:%02d"), (TXT_WK_HIDDEN, "???"), (TXT_WK_OVER, "<color %s>%s</color>" % (BUTTON_GREY, t["wk_over"])),
        *((n, "<scale 0.6><color 255 255 255 255>[</color> %s <color 255 255 255 255>]</color><scale 0.01><marker><marker></scale></scale>" % t[name]) for n, name in ((TXT_LV_PAGER, "lv_pager"), (TXT_LV_PAGER_LEVELS, "lv_pager_levels"))),
        (TXT_LV_PAGER_ONE, "<scale 0.6>%s</scale>" % t["lv_pager"]),
        (TXT_LV_STATUS, "<scale 0.5>%s</scale>" % "   ".join("<color %s>%s %%d</color>" % (c, medal) for c, medal in zip(CH_MEDAL_COLORS, t["medals"]))),
        (TXT_LV_LOCKED, "<color %s>%s</color>" % (CH_TAB_GREY, t["lv_locked"])),
        (TXT_LV_LOCKED_BUTTON, "<color %s>%s</color>" % (BUTTON_GREY, t["lv_locked"])),
        (TXT_LV_WHY, "<scale 0.6>%s</scale>" % t["lv_why"]), (TXT_LV_NOSAVE, "<color %s>%s</color>" % (BUTTON_GREY, t["ch_save"])),
        # the name of a level (lv_name)
        (TXT_LV_NAME, t["lv_name"]), (TXT_LV_NAME_MONTH, t["lv_name_month"]),
        (TXT_CONF_CHL_ALL, "<scale 0.6>%s</scale>" % t["conf_chl_all"]), (TXT_CHL_EMPTY, "<scale 0.6>%s</scale>" % t["chl_empty"]),
        (TXT_CHL_DELETE, t["delete"]), (TXT_CHL_SEED, t["chl_seed"]),
        (TXT_CHL_SEED_TITLE, title % t["chl_seed_title"]), (TXT_CHL_SEED_PROMPT, t["chl_seed_prompt"]),
        (TXT_CHL_SEED_BAD, "<color %s>%s</color>" % (LIMIT_OVER_COLOR, t["chl_seed_bad"])),
        (TXT_CHL_COUNT, "<scale 0.5>%s</scale>" % (DESC_GREY % t["chl_count"])),
        (TXT_ST_POPUP, "<scale 0.75><color 255 210 60 255>%s</color> %%s</scale>" % t["st_popup"]),
        (TXT_RS_TT, "<scale 0.6>%s %%d km/h, %s %%d km/h, %s %%d</scale>" % tuple(TXT_GROUP % n for n in t["rs"][:3])),
        (TXT_RS_RACE, "<scale 0.6>%s %%d km/h, %s %%d km/h, %s %%d<br>%s %s</scale>" % (
            tuple(TXT_GROUP % n for n in t["rs"][:4]) + (t["rs"][4],))),
        (TXT_ACH_ROW, "<color %s>%s</color>"),
        (TXT_ST_BUTTON, t["st_button"]), (TXT_ST_TITLE, title % t["st_title"]), (TXT_ACH_TITLE, title % t["ach_title"]),
        (TXT_ST_ACH, t["st_ach"]), (TXT_ST_NONE, t["st_none"]),
    ] + [(txt, "<halign left><scale 0.6>%s</scale></halign>" % t[key].format(
        **{m: "<color %s>%%d</color>" % c for m, c in zip(("gold", "silver", "bronze"), CH_MEDAL_COLORS)}))
        for txt, key in ((TXT_ST_L1, "st_l1"), (TXT_ST_L2, "st_l2"), (TXT_ST_L3, "st_l3"))] + [
        (txt, "<halign right><scale 0.6><color 200 200 200 255>%s</color></scale></halign>" % "<br>".join(names))
        for txt, names in zip((TXT_ST_N1, TXT_ST_N2, TXT_ST_N3), t["st_names"])] + [
        (TXT_ACH_DONE, "<scale 0.6>%%s<br><color 255 210 60 255>%s</color></scale>" % t["ach_done"]),
        (TXT_ACH_PRESETS, "<scale %g>%s</scale>" % (ACH_PRESETS_SCALE, t["ach_presets"])),
        (TXT_ACH_DESCF, "<scale 0.6>%s</scale>"),
    ] + [(TXT_ACH_PROG0 + k, "<scale 0.6>%%s<br>%s</scale>" % (t["ach_prog"] + (" " + unit if unit else "")))
         for k, unit in enumerate(ACH_UNITS)] + [
    ] + [(TXT_ACH_NAME0 + k, t["ach"][key][0]) for k, (key, _) in enumerate(ACHIEVEMENTS)] + [
        (TXT_ACH_DESC0 + k, t["ach"][key][1]) for k, (key, _) in enumerate(ACHIEVEMENTS)] + [
        (TXT_CH_MEDALS, "<scale 0.6>%s</scale>" % "   ".join(
            "<color %s>%s</color> %%s" % (c, m) for c, m in zip(CH_MEDAL_COLORS, t["medals"]))),
    ] + [(TXT_DR_HUD + k, "<scale %s>%s</scale>" % ("0.4" if name[0] > "\u3000" and len(name) > 6 else "0.45" if len(name) > 9 else "0.5", name)) for k, name in enumerate(t["chars"])] + [(TXT_CH_HUD_MEDAL + k, "<scale 0.5><color %s>%s</color></scale>" % (c, m))      # beside the game's labels (102..104)
         for k, (c, m) in enumerate(zip(CH_MEDAL_COLORS, t["medals"]))] + [
        (TXT_CH_FIN_GOLD + k, "<scale 2><color %s>%s!!!%s</color></scale>" % (c, m, medal_stars(k)))
        for k, (c, m) in enumerate(zip(CH_MEDAL_COLORS, t["medals"]))] + [
        (TXT_PAUSE_MUSIC, ""), (TXT_PAUSE_MUSIC + 1, t["volumes"][0] + ": %d %%"),
        (TXT_PAUSE_MUSIC + 2, ""), (TXT_PAUSE_MUSIC + 3, t["volumes"][1] + ": %d %%"),
    ] + [(TXT_CH_CHAR0 + k, name) for k, name in enumerate(t["chars"])] + [
        (276, title % t["rename_title"]),
        (277, t["rename_prompt"]),
        (TXT_OWN_TAKEN, "<color %s>%s</color><br>" % (LIMIT_OVER_COLOR, t["name_taken"]) + t["rename_prompt"].split("<br>")[1]),
        (335, "200 cc"), (336, "250 cc"), (337, t["tuning"]),
        (338, "<color 128 128 128 255>200 cc</color>"),
        # the game's online button, dead without its server: a grey label (user 2026-12-05: "they
        # should be grayed out for now"; ch_list)
        (TXT_PH_TRANSFER, "<color 128 128 128 255>%s</color>" % t["ph_transfer"]),
        (TXT_HS_VIEW, t["hs_views"][0]), (TXT_HS_VIEW + 1, t["hs_views"][1]), (TXT_HS_DRIVER, "<font 30px_redoutline><scale 0.5>%s</scale></font>" % t["hs_driver"]),
        (339, "<color 128 128 128 255>250 cc</color>"),
        (342, "<font 30px_redoutline><scale 0.5>%s</scale></font>" % t["hint"]),
        (TXT_OPP_ROW, t["opp_row"] + ": %d %%"),
        (TXT_OPP_ROW_STD, t["opp_row"] + ": " + t["std"]),
        (TXT_OPP_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["opp_info"])),
        (TXT_NEW_ROW, t["new_row"] + ": %d"),
        # the page "Items" (#43)
        (TXT_ITEMS_SECS, "%d s"), (TXT_ITEMS_SECS + 1, "%d.%d s"),
        (TXT_ITEM_RESPAWN_ROW, t["item_respawn"] + ": %s"), (TXT_ITEM_SPECIAL_ROW, t["item_special"] + ": %d %%"),
        (TXT_ITEM_RESPAWN_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["item_respawn_info"])),
        (TXT_ITEM_SPECIAL_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["item_special_info"])),
        # #43 point 3: "Pro Item", the list of entries, the grid
        (TXT_PERITEM_ROW, "%s: %s" % (t["peritem_row"], t["off"])),
        (TXT_PERITEM_ROW + 1, "%s: %%s" % t["peritem_row"]),
        (TXT_PERITEM_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["peritem_info"])),
        (TXT_ITML_TITLE, title % t["itml_title"]),
        (TXT_ITEMD_PLACE, "%s: <scale 0.7><marker> %s <marker></scale>" % (t["itemd_cols"][0], t["itemd_place"])),
        (TXT_ITEMD_NEVER, "%s: %s" % (t["itemd_cols"][ITEM_COL_LIFE], t["itemd_never"])),
        # the grid's follow-up (proposal C): the button "Stärken", the details page, the line
        (TXT_ITEMD_STR_STD, "<scale 0.7><color 160 160 160 255><marker> %s <marker></color></scale>" % t["itemd_str"][0]),
        (TXT_ITEMD_STR_CHANGED, "<scale 0.7><marker> %s <marker></scale>" % t["itemd_str"][1]),
        (TXT_ITEMD_MIXED, t["itemd_mixed"]),
        (TXT_ITEMD_LINE, "<scale 0.6>%s %%s<br>%s</scale>" % (TXT_GROUP % "%s:", DESC_GREY % t["itemd_line_end"])),
        (TXT_ITEMD_LINE2, "<scale 0.6>%s %%s</scale>" % (TXT_GROUP % "%s:")),
        (TXT_ITEMD_LINE_NONE, t["itemd_line_none"]),
        (TXT_ITEM_NAME_ALL, t["item_all"]),
        (TXT_ITEMD_NAME_FMT, "<halign right><scale 0.8>%s</scale>"),
        (TXT_ITEMX_TITLE, title % t["itemx_title"]),
    ] + [(TXT_ITEMD_FMT0 + c, "%s: %s" % (name, "<scale 0.7><marker> %d  (%d %%) <marker></scale>" if c == ITEM_COL_SHARE
                                          else "<scale 0.7><marker> %d %% <marker></scale>" if c == ITEM_COL_SPECIAL
                                          else "%d s" if c == ITEM_COL_LIFE else "%d %%"))
         for c, name in enumerate(t["itemd_cols"])] + [
        (TXT_ITEMD_HEAD0 + c, "<scale 0.6>" + TXT_GROUP % head + "</scale>") for c, head in enumerate(t["itemd_heads"])] + [
        (TXT_ITEMD_INFO0 + c, "<scale 0.6>%s</scale>" % (DESC_GREY % info.replace(
            "{}", range_text(hit_range(ITEM_COL_ITEMS[ITEM_COL_HIT]), t["range_to"]))))
        for c, info in enumerate(t["itemd_info"])] + [
        (n, "%s: %%s" % t["itemd_cols"][c]) for c, n in TXT_ITEMD_SECS.items()] + [
        (text, "<scale 0.6>%s</scale>" % (DESC_GREY % itemd_time_info(t, cell))) for cell, text in TXT_ITEMD_TIME_INFO.items()] + [
        (TXT_ROCKET_REACH_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["rocket_reach_info"])),
    ] + [
        (TXT_ITEM_NAME0 + i, name) for i, name in enumerate(t["item_names"])
    ] + list_infos(t, TXT_ITML_NAME0, TXT_ITML_INFO0, ITEM_PRESETS, t["itml_names"], t["itml_info"]) + [
        (TXT_ITML_HEAD0 + k, "<scale 0.7>" + TXT_GROUP % h + "</scale>") for k, h in enumerate(t["itml_heads"])] + [
        # the variants of an item: the grid's button, heading and line, the page
        (TXT_VARS_BTN_FMT, "<scale 0.7><marker> %s %% <marker></scale>"),
        (TXT_VARS_HEAD, "<scale 0.6>%s</scale>" % (TXT_GROUP % t["vars_head"])),
        (TXT_VARS_LINE, "<scale 0.6>%s %%s<br>%s</scale>" % (TXT_GROUP % "%s:", DESC_GREY % t["vars_line_end"])),
        (TXT_VARS_TITLE, title % t["vars_title"]),
        (TXT_VARS_NORMAL, t["vars_normal"]), (TXT_VARS_SPECIAL, t["vars_special"]), (TXT_VARS_N, t["vars_n"]),
        # (the smaller name in the middle of its row, as TXT_PICK_SMALL)
        (TXT_VNAME, "<scale 0.5><marker> %s <marker></scale>"),
        (TXT_VNAME_SMALL, "<valign center><scale 0.5> </scale><scale 0.38><marker> %s <marker></scale><scale 0.5> </scale>"),
        (TXT_VNAME_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % (t["vname_info"] % VNAME_LEN))),
        (TXT_VNAME_TITLE, title % t["vname_title"]), (TXT_VNAME_PROMPT, t["vname_prompt"] % VNAME_LEN),
        (TXT_VARS_DEL, "<scale 0.5><marker> %s <marker></scale>" % t["vars_del"]), (TXT_VARS_NEW, t["vars_new"]),
        (TXT_VARS_SHARE, "<scale 0.55><marker> %d  (%d %%) <marker></scale>"),
        (TXT_VARS_LOOK, "<scale 0.55><marker>%s<marker></scale>" % (VARS_LOOK_ROOM * " ")),      # (room for the picture)
        (TXT_VARS_PCT, "<scale 0.55><marker> %d %% <marker></scale>"), (TXT_VARS_STR, "<scale 0.55><marker> %s <marker></scale>"),
        (TXT_VARS_SECS, "<scale 0.55><marker> %d s <marker></scale>"),
        (TXT_VARS_NUM, "<scale 0.55><marker> %d <marker></scale>"),
        (TXT_VARS_NEVER, "<scale 0.55><marker> %s <marker></scale>" % t["itemd_never"]),
        (TXT_CHG_VARS, t["chg_vars"]),
        (TXT_VARS_INFO_DEL, "<scale 0.6>%s</scale>" % (DESC_GREY % t["vars_info_del"])),
        (TXT_VARS_INFO_NEW, "<scale 0.6>%s</scale>" % (DESC_GREY % (t["vars_info_new"] % VAR_SHARE_NEW))),
        (TXT_VARS_INFO_SHARE, "<scale 0.6>%s</scale>" % (DESC_GREY % t["vars_info_share"])),
        (TXT_VARS_INFO_NUM, "<scale 0.6>%s</scale>" % (DESC_GREY % t["vars_info_num"])),
    ] + [(TXT_VARS_COL0 + k, "<scale 0.5>%s</scale>" % (TXT_GROUP % n))
         for k, n in enumerate((t["vars_look"], t["itemd_cols"][ITEM_COL_SHARE], t["vars_num"]) + tuple(t["itemd_cols"][c] for c in ITEM_STR_COLS))] + [
        (TXT_VARS_LOOK0 + k, "<scale 0.6>%s</scale>" % (DESC_GREY % (t["vars_info_look"] % look_text(t, look))))
        for k, look in enumerate(VAR_LOOKS)] + [
        (TXT_KARTS_ROW, t["karts_row"] + ": %s"),          # the karts as a string (kart_text)
        (TXT_KARTS_NUM, "%d"), (TXT_KARTS_RANDOM, t["random"]),
        (TXT_KARTS_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["karts_info"])),
        (TXT_STARTPOS_ROW, "%s: %s" % (t["startpos_row"], t["startpos"][0])),
        (TXT_STARTPOS_ROW + 1, "%s: %s" % (t["startpos_row"], t["startpos"][1])),
        (TXT_STARTPOS_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["startpos_info"])),
        *((TXT_ROUTES_ROW + k, "%s: %s" % (t["routes_row"], value)) for k, value in enumerate(t["routes"])),
        (TXT_ROUTES_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["routes_info"])), (TXT_ERW_V_ROUTES, t["routes_value"]),
        (TXT_SIZE_ALL_ROW, t["chars_head_size"] + ": %d %%"), (TXT_ERW_V_SIZE, t["size_all_value"]),
        *((TXT_ITEMS_ALL_INFO0 + k, "<scale 0.6>%s</scale>" % (DESC_GREY % s)) for k, s in enumerate(t["items_all_infos"])),
        (TXT_SIZE_ALL_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["size_all_info"])),
        (TXT_PERCHAR_ROW, "%s: %s" % (t["perchar_row"], t["off"])),
        (TXT_PERCHAR_ROW + 1, "%s: %%s" % t["perchar_row"]),       # (the preset's name)
    ] + list_infos(t, TXT_FIGL_NAME0, TXT_FIGL_INFO0, CHAR_PRESETS, t, t["figl_info"]) + [
        (TXT_FIGL_HEAD0 + k, "<scale 0.7>" + TXT_GROUP % h + "</scale>") for k, h in enumerate(t["figl_heads"])] + [
        (TXT_CHARS_BUTTON_PRESET, t["all_presets"]),
        # the line of "Gegner" with an entry of "Fahrer" chosen: its name and the karts
        (TXT_PERCHAR_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["perchar_info"])),
        (TXT_CHAR_TEMPO, CHAR_CELL + "%d %%" + CHAR_CELL_END), (TXT_CHAR_TEMPO_STD, CHAR_CELL + t["std"] + CHAR_CELL_END),
        (TXT_CHAR_TEMPO_AUTO, CHAR_CELL + "Auto" + CHAR_CELL_END),
        (TXT_CHAR_SMART, CHAR_CELL + t["yesno"][0] + CHAR_CELL_END), (TXT_CHAR_SMART + 1, CHAR_CELL + t["yesno"][1] + CHAR_CELL_END),
        (TXT_CHAR_TEMPO_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["char_tempo_info"])),
        (TXT_CHAR_SMART_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["char_smart_info"])),
        (TXT_CHARS_TITLE, title % t["chars_title"]),
        (TXT_CHARS_HEAD, "<scale 0.6>" + TXT_GROUP % t["chars_heads"][0] + "</scale>"),
        (TXT_CHARS_HEAD + 1, "<scale 0.6>" + TXT_GROUP % t["chars_heads"][1] + "</scale>"),
        (TXT_CHARS_HEAD_ON, "<scale 0.6>" + TXT_GROUP % t["chars_head_on"] + "</scale>"),
        (TXT_CHAR_ON_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["char_on_info"])),
        (TXT_CHARS_HEAD_SIZE, "<scale 0.6>" + TXT_GROUP % t["chars_head_size"] + "</scale>"),
        (TXT_CHAR_SIZE, CHAR_CELL + "%d" + CHAR_CELL_END), (TXT_SIZE_DU_NAME, t["size_du_name"]),
        (TXT_CHARS_HEAD_STR, "<scale 0.6>" + TXT_GROUP % t["chars_head_str"] + "</scale>"),
        (TXT_CHAR_STR_SAME, CHAR_CELL + t["char_str_same"] + CHAR_CELL_END),
        (TXT_CHAR_STR_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["char_str_info"])),
        (TXT_STR_DU_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["str_du_info"])),
        (TXT_CHARS_NAME, "<halign right><scale 0.8>%s</scale>"),
        (TXT_CHARS_NAME + 1, "<halign right><scale 0.8>" + TXT_GROUP + "</scale>"),
        (TXT_CHAR_SIZE_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["char_size_info"])),
        (TXT_SIZE_DU_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["size_du_info"])),
        (TXT_TUNE_NAME, "<halign right>%s"),
        (TXT_TUNE_NAME + 1, "<halign right>" + TXT_GROUP),
        (TXT_NEW_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["new_info"])),
    ] + [(TXT_INFO[n], "<scale 0.6>%s</scale>" % (DESC_GREY % text)) for n, text in enumerate(t["info"])] + [
        (TXT_TUNING_HIDDEN, ""),
        (583, t["unlock"] % (t["second"], "200")),
        (586, t["unlock"] % (t["first"], "200")),
        (587, t["unlock"] % (t["first"], "250")),
        (588, t["unlock"] % (t["second"], "250")),
        (TXT_TUNING_UNLOCKED, t["tuning_unlocked"]),
        (TXT_ACH_HIDDEN, t["ach_hidden"][0]), (TXT_ACH_HIDDEN_DESC, t["ach_hidden"][1]),
        (TXT_HS_TUNE_OTHER, t["hs_tune"] % t["hs_tune_other"]),
        (TXT_RES_CLASS, "<halign right>%s"), (TXT_RES_TUNE, "%s: %s"),
        (TXT_RES_CUSTOM, t["res_custom"]), (TXT_RES_CUSTOM2, t["res_custom2"]),
    ] + [(TXT_CH_CUSTOM0 + c, t["ch_custom"] % name) for c, name in enumerate(t["presets"][:5] + (t["tuning"],))] + [
    ] + [(TXT_HS_PRESET0 + k, t["hs_tune"] % t["presets"][p]) for k, p in enumerate(HS_PRESETS)] + [
        (TXT_VERSION, "<scale 0.5><color 200 200 200 255>Patch %s</color></scale>" % (version or PATCH_VERSION)),
    ]
    # more karts (issue #16): the result pages' buttons and page number, the trophy page from place 8
    # an arrow item with its own arrows ("[" and "]" of the font), as the pager of the lists of levels, always orange: left and right work wherever
    # the selection is
    lines += [(TXT_RES_PAGE, "<scale 0.6><color {0}255>[</color> %d / %d <color {0}255>]</color><scale 0.01><marker><marker></scale></scale>".format(CH_ROW_ORANGE)),
              (TXT_KART_PLACE, "<font 30px_redoutline><scale 2.0>%s</scale></font>" % t["kart_place"])]
    # the finish message from place 8, like the game's 140..146 ("Du bist Siebter geworden!")
    lines += [(TXT_FINISH_PLACE + place - 7, "<scale 2>%s</scale>" % (t["finish_place"] % (place + 1)))
              for place in range(7, KARTS_MAX)]
    lines = [(n, languages.spaced(lang, text)) for n, text in lines]
    # the game lists every text with an id from 400 to 499 as a track ("Available tracks" in log.txt): only the name of one it has
    assert [n for n, _ in lines if 400 <= n < 500] == [TXT_TRACK0 + 1]
    assert not [n for n, _ in lines if n in STOCK_TEXT_IDS - STOCK_TEXT_OVERRIDES], "a stock text id"
    assert len({n for n, _ in lines}) == len(lines)
    assert sorted(t["ach"]) == sorted(ACH)
    assert not buffer_faults(dict(lines)), buffer_faults(dict(lines))
    return lines
