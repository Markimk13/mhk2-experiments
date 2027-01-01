"""Italian (italiano). The rules of these files: __init__.py."""
from ..consts import *

TEXTS = {
    "language": ("Lingua", "Italiano"),
    "phys": "Fisica a 60 FPS", "off": "No", "on": "Sì", "tuning": "Tuning",
    "unlock_all": "Tutto sbloccato",
    "v11": "Dati V1.1", "v11_builtin": "Sì (del gioco)", "restart": "(riavvio)", "res": "Risoluzione", "res_button": "Scegli",
    "upd": "Cerca aggiornamenti", "upd_button": "Aggiornamento %s disponibile", "groups": ("Audio e video", "Gioco"),
    "opt_volumes": ("Musica", "Effetti"), "quality": "Qualità", "qualities": ("Bassa", "Media", "Alta"),
    "rows": ("Rapporti", "Potenza", "Aderenza", "Peso", "Freni", "Sterzo", "Deportanza", "Gravità"),
    "limit": ("Al limite: estremo, ma guidabile", "Proprio al limite: appena guidabile"),
    "points": "difficoltà %d, rischio %d", "points_low": "Difficoltà %%d (al limite da %d), rischio %%d",
    "points_over": "Difficoltà %%d, rischio %%d: troppo rischioso (guidabile fino a %d)",
    "next": "Avanti", "back": "Indietro",
    "kart": "Kart", "world": "Mondo", "preset": "Modello",
    "presets": ("50 cc", "100 cc", "150 cc", "200 cc", "250 cc", "Razzo", "Formula 1", "Rally", "Ghiaccio nero", "Senza freni", "Peso massimo",
                "Peso piuma", "Ultraleggero", "300 cc", "Lumaca", "Follia", "Sulla Luna", "Razzo lunare", "Giove", "Energia massima"),
    "unsaved": "Non salvato", "own_default": "Mio",
    "pick_heads": ("Miei", "Veloci", "Diversi", "Classi"),
    "pick_changed": "Modificato", "edit": "Modifica",
    "erw_values": ("Ritmo %d %%", "migliorati %d", "kart %s", "in fondo", "Speciali %d %%", "Nuova cassa %s"),
    "all_presets": "Tutti i modelli", "erw": "Avanzate", "erw_random": "A caso", "erw_std": "Predefiniti",
    "erw_hint": "Invio: Modifica", "shot": ("F12: Screenshot", "Screenshot salvato", "Screenshot non salvato"), "hot_r": "R: A caso", "hot_std": "Canc: Predefinito", "hot_preset": "Canc: come nel modello", "hot_saved": "Canc: come salvato",
    "chg_more": "+ altri %d", "chg_all": "Tutti", "chg_du": "Il tuo kart", "chg_changed": "%s (modificato)",
    "chg_only": ("Solo %s", "Senza %s", "trappole", "Tutti i piloti", "Tutti gli oggetti"),
    "reset_vals": ("predefinito", "subito"), "reset_rows": ("Acqua / burrone", "Bordo pista", "Tasto reset"),
    "reset_short": ("acqua %s", "bordo %s", "tasto %s"),
    "opp_tab": "Quanti kart corrono contro di te, da dove parti e quanto sono veloci gli avversari?",
    "items_tab": "Dopo quanto tempo torna una cassa e quanto sono forti gli oggetti?",
    "reset_tab": "Quanti giri ha una gara<br>e quanto aspetta un kart prima di tornare in pista?",
    "tv": "Varianti delle piste", "tv_values": ("Originale", "Al contrario", "Allo specchio", "Contrario + specchio"), "tv_height": "Altezza %d %%",
    "tv_gone": "File mancante", "tv_info": "Le piste in un campionato.<br>Le tue piste dell'editor (.txt) vanno nella cartella<br>data/tracks e poi compaiono anche qui.", "tv_short": "varianti: %d",
    "grav_info": "Gravità in tutte le gare del campionato.<br>Predefinito: come nel gioco, nella classe tuning il valore del modello.", "grav_short": "gravità %d %%",
    "lap_times": ("Giro", "Totale"), "laps": "Giri", "laps_short": "giri %d",
    "laps_info": "Quanti giri ha una gara di campionato?<br>3: come nel gioco.",
    "reset_infos": ("Quanto aspetta un kart caduto in acqua"
                    "<br>o nel vuoto prima di tornare in pista?<br>Predefinito: come nel gioco, da 1.1 a 1.4 s in base al pilota.",
                    "Quanto aspetta un kart che tocca il bordo"
                    "<br>della pista prima di tornare in pista?<br>Subito: come nel gioco.",
                    "Quanto aspetta il tuo kart quando sei tu"
                    "<br>a rimetterlo in pista?<br>Subito: come nel gioco."),
    "chg_chars": ("ritmo %d %%", "migliorato", "taglia %d %%", "forza %d %%"),
    "chg_more_texts": ("ritmo predefinito", "non migliorato", "forza come taglia", "stessa frequenza", "in base al posto"),
    "erw_conf": ("Scegliere a caso?", "Usare i predefiniti?"),
    "erw_conf_info": "I valori che hai modificato non sono salvati in nessun modello<br>e andranno persi.",
    "edit_title": "%s", "edit_changed": " (modificato)",
    "tour": (
        ("Novità: Avanzate", "La pagina *Scegli il campionato* ora ha il pulsante"
         "<br>*Avanzate*. Lì, sotto *Avversari*, imposti due cose:"
         "<br><br>*Ritmo*: quanto vanno veloci i kart del computer"
         "<br>*Piloti migliori*: quanti seguono una traiettoria migliore"
         "<br><br>Vinci con un *Ritmo* più veloce del predefinito o con"
         "<br>*Piloti migliori*. Poi si aprono altre opzioni."),
        ("Novità: più kart", "Sotto *Avanzate*, *Avversari* ci sono tre righe nuove:"
         "<br><br>*Kart del computer*: fino a 49 avversari in una gara"
         "<br>*Partenza*: parti in fondo nel campionato"
         "<br>*Scorciatoie*: le prendono anche i kart del computer"
         "<br><br>Vinci un campionato cambiando una di queste.<br>Poi ogni pilota avrà i suoi valori."),
        ("Novità: Per pilota", "Sotto *Avanzate*, *Avversari* ora c'è *Per pilota*:"
         "<br>così ogni pilota ha il suo ritmo e la sua taglia."
         "<br><br>Attivalo e scegli un modello sotto *Piloti*."
         "<br>*Tutti pari* è già scelto: vanno tutti alla stessa velocità."
         "<br><br>È nuova anche la scheda *Pista*: il numero di giri<br>e quanto aspetta un kart prima di tornare in pista."
         "<br><br>Vinci un campionato con uno di questi modelli.<br>Poi tocca agli oggetti."),
        ("Novità: Oggetti", "Sotto *Avanzate* ora ci sono gli *Oggetti*:"
         "<br><br>*Nuova cassa*: dopo quanto tempo torna una cassa"
         "<br>*Oggetti speciali*: quanto spesso un oggetto è molto più forte"
         "<br><br>Sotto *Piloti*, *Modifica* apre tutti i valori"
         "<br>e puoi salvare i tuoi modelli."
         "<br><br>Vinci un campionato con gli oggetti modificati."),
        ("Novità: Per oggetto", "Sotto *Avanzate*, *Oggetti* ora c'è *Per oggetto*:"
         "<br>così ogni oggetto ha la sua quota e la sua forza."
         "<br>Attivalo. *Tutti pari* è già scelto."
         "<br><br>Vinci un campionato con un modello di<br>*Per oggetto* (non *Standard*)."),
        ("Novità: modifica oggetti", "Sotto *Avanzate*, *Oggetti*, *Modifica* ora apre"
         "<br>tutti i valori e puoi salvare i tuoi modelli."
         "<br><br>Con *Per oggetto* su No, *Taglia*, *Colpo* e *Durata*<br>valgono per tutti gli oggetti."
         "<br><br>Vinci un campionato con i tuoi valori<br>in *Per oggetto*. Poi ogni oggetto avrà delle varianti."),
        ("Novità: Tuning", "La *classe Tuning* è la sesta classe. Qui guidi"
         "<br>kart e mondi che nel gioco non esistono."
         "<br><br>Cominci con cinque modelli. *300 cc* è già"
         "<br>scelto, quindi puoi partire subito."
         "<br><br>Vinci un campionato in questa classe.<br>Poi si aprono tutti i modelli."),
        ("Tuning: tutto aperto", "*Modifica* ora mostra tutti e otto i valori: anche aderenza,"
         "<br>peso, freni, sterzo, deportanza e gravità."
         "<br><br>Ti piace un kart? *Salva una copia* ne fa un modello tuo."
         "<br>C'è spazio per otto."
         "<br><br>Prova una *Gravità* sotto il 50 %: i salti sono lunghissimi."
         "<br>La riga *Al limite* ti dice se è ancora guidabile."),
        ("Il tuo primo obiettivo", "Hai raggiunto il tuo primo obiettivo."
         "<br><br>Tutti gli obiettivi e le tue statistiche sono sotto"
         "<br>*Record*, *Statistiche*."),
        ("Il tuo primo record", "Hai fatto un record in una prova a tempo."
         "<br><br>Questa corsa ora è il tuo fantasma: nella prossima"
         "<br>prova a tempo su questa pista corre contro di te."
         "<br><br>Se lo batti, correrai contro quello nuovo."),
        ("Tuning: tutti i modelli", "La pagina *Tuning* ora mostra tutti i modelli."
         "<br><br>È nuovo anche *Modifica*. Lì cambi due valori"
         "<br>del modello che hai scelto:"
         "<br>*Rapporti*: quanto può andare veloce il kart"
         "<br>*Potenza*: con quanta forza accelera"
         "<br><br>Prova: prendi *300 cc* e alza tutti e due."
         "<br><br>Vinci un campionato con i valori modificati.<br>Poi si aprono gli altri sei."),
        ("Novità: Varianti", "Ogni oggetto ora può avere fino a cinque *varianti*:"
         "<br>piccole e innocue, enormi e rare, come vuoi tu."
         "<br>Il caso decide quale riceve un kart."
         "<br><br>*Normale* e *Speciale* ci sono già. Per gli oggetti,"
         "<br>apri *Modifica* e scegli un oggetto sotto *Varianti*."
         "<br><br>L'*icona* ti mostra in gara"
         "<br>quale variante hai. Divertiti a provare!"),
     ("Novità: Sfide", "La *Modalità gara* ora ha *Sfida*:"
         "<br>brevi tratti contro il tempo, con medaglie."
         "<br>"
         "<br>*Livelli*: 48 prove. Il bronzo apre il livello successivo."
         "<br>"
         "<br>*2 giocatori*: guidate lo stesso tratto uno dopo l'altro,"
         "<br>il più veloce prende il punto."
         "<br>"
         "<br>Andando avanti nei livelli"
         "<br>si aprono nuovi tipi di sfide.")),
    "tour_goals": ("Vinci un campionato, poi potrai regolare gli avversari.",
                   "Prossima meta: vinci con un Ritmo più veloce o Piloti migliori.",
                   "Prossima meta: cambia Kart, Partenza o Scorciatoie e vinci.",
                   "Prossima meta: vinci con Per pilota e un modello.",
                   "Prossima meta: cambia qualcosa negli oggetti e vinci.",
                   "Prossima meta: vinci con Per oggetto e un modello.",
                   "Prossima meta: vinci con un modello di tuning per aprirli tutti.",
                   "Prossima meta: cambia Rapporti o Potenza e vinci.",
                   "Prossima meta: vinci con i tuoi valori in Per oggetto."),
    "tour_pick": ("Più veloce di ogni classe del gioco, ma facile da guidare.",
                  "Velocissimo e con molta aderenza. Solo per riflessi pronti!",
                  "Quasi senza aderenza: il kart scivola a ogni curva.",
                  "Poca gravità: ogni dosso diventa un lungo salto.",
                  "Lento e tranquillo, per guardarsi le piste."),
    "edit_buttons": ("Salva", "Rinomina", "Elimina", "Ripristina", "Indietro"), "edit_copy": "Salva una copia",
    "ph_transfer": "Trasferisci fantasma", "hs_views": ("Classifica", "Per pilota"), "hs_driver": "Pilota",
    "edit_full": "Tutti gli 8 slot sono occupati: elimina prima un tuo modello.",
    "kart_place": "Posizione %d!",
    "finish_place": "Posizione %d!",
    "slot": "Slot", "empty": "(vuoto)",
    "delete": "Elimina", "rename_title": "Rinomina il modello",
    "rename_prompt": "Nuovo nome per lo slot %d:<br>(lascia vuoto per il nome predefinito)",
    "name_taken": "Questo nome esiste già:",
    "hint": "Prima di poter scegliere una classe superiore"
            "<br>devi vincere tutti e due i campionati!",
    "unlock": "Hai sbloccato il %s campionato<br>della classe %scc!",
    "first": "primo", "second": "secondo",
    "winter": "Inverno", "class_unlocked": "Hai sbloccato la classe %s cc!",
    "tuning_unlocked": "Hai sbloccato la classe Tuning!",
    "ach_hidden": ("?", "Un obiettivo nascosto. Appare<br>appena puoi raggiungerlo."),
    "erw_last": ("Nessuna impostazione personale", "Nei record vale come predefinito"),
    "hs_tune": "Tuning: %s", "hs_tune_other": "altri valori", "ch_custom": "%s: personalizzato",
    "res_custom": "%s, personalizzato", "res_custom2": "%s<br>personalizzato",
    "opp": "Avversari", "resets": "Pista", "opp_row": "Ritmo", "std": "predefinito", "random": "A caso", "class": "Classe",
    "top": "Velocità max.:", "top_about": "circa %d km/h", "top_two": "circa %d / %d km/h",
    "ch_left": "Ancora %d m",
    "lv_tab": "Livelli", "lv_month": "Mese %d/%d", "lv_month_before": "Mese scorso %d/%d", "lv_pager": "%d-%d di %d", "lv_pager_levels": "%d.1-%d.8 (%d di %d)",
    "wk_this": "Questa settimana", "wk_last": "Settimana scorsa", "wk_date": "%s %%02d/%%02d", "wk_days": ("Lu", "Ma", "Me", "Gi", "Ve", "Sa", "Do"),
    "wk_of": "%d su 7", "wk_over": "Finita",
    # the challenges open step by step: per part what opens it, that it is new, the line at the medal
    "chu_off": "Prima vinci il campionato 2 in 150 cc", "chu_why": "%s: prima il bronzo nel livello %d.8",
    "chu_new": ("Novità: Del giorno, uno ogni giorno", "Novità: Salva i tuoi tratti", "Novità: A caso, sempre diverso", "Novità: Inserisci codice", "Novità: Mese e mese scorso"),
    "chu_won": "Nuova medaglia: livello %%d.%%d e %s aperti", "chu_won_what": ("Del giorno", "Salva", "A caso", "codice", "Mese"),
    "lv_locked": "Bloccato", "lv_why": "Bloccato: prima vinci il bronzo nel livello %d.%d",
    "lv_name": "Livello %d.%d", "lv_name_month": "Mese %d/%d, livello %d.%d", "ch_next": "Livello successivo", "ch_next_day": "Giorno successivo",
    "mode_players": ("1 giocatore", "2 giocatori"), "tp_player": "Giocatore %d", "tp_starts": "Comincia il giocatore %d", "tp_next": "Tocca al giocatore %d",
    "tp_wins": "Il giocatore %d vince il turno",
    "tp_tie": "Parità: nessun punto", "tp_nobody": "Nessun tempo, nessun punto", "tp_none": "nessun tempo",
    "tp_rules": "%d:%02d minuti di fila a testa, vale il miglior tempo",
    "tp_new": "Nuovo tratto", "tp_giveup": "Rinuncia", "tp_reset": "Azzera i punti",
    "tp_conf": ("Azzerare i punti?", "Il punteggio torna a 0 : 0.<br>Il giocatore 1 comincia il prossimo turno."), "tp_end": "Fine",
    "tp_hud": ("%d:%02d", "<scale 0.55>Tempo scaduto</scale>"), "trap_hud": "Trappole", "race_again": "Ripeti la gara",
    "tp_r": ("Tempo rimasto %d:%02d", "Il tempo è scaduto", "Mancano %d.%02d s"), "tp_r_tie": ("Parità, vai più veloce!", "Parità"), "tp_fin": ("Hai vinto", "Hai perso"), "tp_ask": "Scegli uno dei tre modelli",
    "tp_sum": ("Tutti i modelli, %s", "Tre proposte, mix %%d %%%%, %s"), "tp_sum_traps": ("trappole no", "trappole sì"), "traps_set": ("%d trappola piazzata", "%d trappole piazzate"),
    "tr_title": "Regole", "tr_fixed": "Si può cambiare prima del prossimo turno",
    "trap_row": "Trappole:", "tp_p_head": "Giocatore %d, tempo rimasto %d:%02d",
    "ch_mode": "Sfida", "ch_return": "Sfide", "values_none": "Valori predefiniti", "duel": "Duello", "ch_random": "A caso", "ch_daily": "Del giorno",
    "ch_draw": "Pista: %s, %d m dal %d %%",
    "ch_best": "Il tuo miglior tempo di oggi: %s", "ch_best_none": "Oggi ancora nessun tempo",
    "ch_p_daily": "Sfida del giorno", "ch_p_random": "Sfida casuale:",
    "ch_p_date": "%02d/%02d/%d", "ch_l_date": "%02d/%02d/%02d", "ch_p_best": "Miglior tempo:", "ch_p_best_none": "ancora nessun tempo",
    "ch_r_new": "Nuovo miglior tempo", "ch_r_won": ("Nuova medaglia", "Nuova medaglia, livello %d.%d sbloccato"), "ch_r_lack": ("Mancano %d.%02d s all'oro", "Mancano %d.%02d s all'argento", "Mancano %d.%02d s al bronzo"),
    "ch_save": "Salva", "ch_saved": "Salvata", "ch_list": "Salvate",
    "conf": ("Eliminare la sfida?", "Eliminare il modello?"),
    "conf_delete": "Sì, elimina", "conf_overwrite": "Sì, sovrascrivi", "conf_cancel": "Annulla",
    "conf_reset": ("Azzerare le statistiche?", "Azzerare gli obiettivi?"), "conf_reset_yes": "Sì, azzera",
    "conf_reset_info": ("Tutti i numeri delle statistiche tornano a zero.<br>I tuoi obiettivi restano.",
                        "Tutti gli obiettivi e i loro progressi tornano a zero.<br>Le tue statistiche restano."),
    "st_reset": "Azzera le statistiche", "ach_reset": "Azzera gli obiettivi",
    "chl_title": "Salvate", "chl_name": "Salvata %d", "chl_no": "N. %d", "conf_chl_all": "Tutti i %d modelli saranno eliminati, con i loro tempi.",
    "chl_empty": "Ancora nessuna sfida salvata",
    "chl_seed": "Inserisci codice", "chl_seed_title": "Inserisci codice",
    "chl_seed_prompt": "Scrivi il codice di una sfida:", "chl_count": "%d su %d",
    "chl_seed_bad": "Codice errato (6 cifre, da 1 a 8 la prima):",
    "ch_best_any": "Il tuo miglior tempo: %s", "ch_best_any_none": "Ancora nessun tempo",
    "ch_seed": "Codice %u %03u", "ch_preset": "Modello:", "ch_driver": "Pilota:", "ch_choice": "Scelta:", "ch_choices": ("Tutti i modelli", "Tre proposte"),
    "ch_mix": "Mix %d", "ch_chance": "Probabilità mix:", "ch_known_none": "ancora nessun tempo",
    "rs": ("Velocità max.:", "Media:", "Incidenti:", "Power-up:", "%d usati, %d a segno, colpito %d volte"),
    "st_popup": "Obiettivo:", "st_button": "Statistiche", "st_title": "Statistiche", "ach_title": "Obiettivi",
    "st_ach": "Obiettivi: %d su %d", "st_none": "ancora nessuno",
    "st_names": (("Tempo di gara", "Distanza percorsa", "Velocità massima", "Media migliore", "Gare", "Vittorie"),
                 ("Posto medio", "Campionati", "Nuovi record", "Sfide"),
                 ("Giorni di fila", "Power-up", "Colpito da power-up", "Incidenti")),
    "st_l1": "%d h %02d min<br>%d km<br>%d km/h<br>%d km/h (%s)<br>%d, di cui %d contro il computer<br>%d",
    "st_l2": "%d.%d<br>%d<br>%d in prove a tempo<br>%d: {gold}, {silver}, {bronze}, senza medaglia %d",
    "st_l3": "%d giorni, record %d giorni<br>%d usati, %d a segno<br>%d volte<br>%d",
    "ach_done": "Raggiunto!", "ach_prog": "Progressi: %d su %d", "ach_presets": "Vinci una gara con ognuno di questi %d modelli: %s.",
    "ach": {"m50": ("Campione 50 cc", "Vinci un campionato in 50 cc."),
            "m100": ("Campione 100 cc", "Vinci un campionato in 100 cc."),
            "m150": ("Campione 150 cc", "Vinci un campionato in 150 cc."),
            "m200": ("Campione 200 cc", "Vinci un campionato in 200 cc."),
            "m250": ("Campione 250 cc", "Vinci un campionato in 250 cc."),
            "mtune": ("Campione di tuning", "Vinci un campionato nella classe Tuning."),
            "grand": ("Gran campione", "Vinci ogni campionato in ogni classe."),
            "kmh250": ("250 km/h", "Vai a 250 km/h in 250 cc."),
            "kmh500": ("500 km/h", "Vai a 500 km/h prima di usare una lattina turbo in quella gara."),
            "km100": ("100 km", "Percorri 100 km in tutto."),
            "km1000": ("1000 km", "Percorri 1000 km in tutto."),
            "gold": ("Oro!", "Vinci una medaglia d'oro in una sfida."),
            "dgold10": ("Giorni d'oro", "Vinci l'oro nella sfida del giorno in 10 giorni."),
            "week": ("Una settimana", "Corri ogni sfida del giorno di una settimana, da lunedì a domenica, ognuna nel suo giorno."),
            "records10": ("Cacciafantasmi", "Batti 10 volte il tuo fantasma nella prova a tempo."),
            "rival200": ("Testa a testa", "Vinci una gara contro un solo kart del computer con Ritmo 200 %, migliorato."),
            "used100": ("Esperto di power-up", "Usa 100 power-up."),
            "noitems": ("Senza aiuti", "Vinci una gara senza raccogliere power-up."),
            "f1": ("Formula 1", "Vinci una gara nella classe Tuning con il modello Formula 1."),
            "presets": ("Tutti i modelli", "Vinci una gara con ognuno dei %d modelli da Razzo in poi." % len(PRESETS_OWN)),
            "ch50": ("Sfidante", "Porta a termine 50 sfide."),
            "perfect": ("Gara perfetta", "Vinci una gara da 150 cc a 250 cc senza incidenti e senza essere colpito."),
            "allhit": ("Ce n'è per tutti", "Colpisci tutti gli altri kart con un power-up in una sola gara."),
            "lapshit": ("Nemico giurato", "Colpisci lo stesso kart in ogni giro di una gara di almeno tre giri."),
            "escape": ("Scampato", "Lascia esplodere entro %d m da te un missile guidato che ti ha agganciato,"
                       " senza scudo, sirena o ritorno in pista." % PU_ESCAPE_M),
            "sniper": ("Cecchino", "Colpisci un kart con una palla viscida che ha volato per almeno %d m." % PU_SNIPER_M),
            "xfield": ("Retrovisore", "Colpisci il kart subito dietro di te con il campo X."),
            "fake": ("Esca", "Metti una cassa finta accanto a una vera e colpisci un kart."),
            "hole": ("Centro perfetto", "Lancia un buco nero proprio davanti al kart che ti precede."),
            "shield": ("Rimbalzato", "Fai rimbalzare un missile guidato sul tuo scudo."),
            "hits500": ("Maestro dei power-up", "Colpisci %d volte un kart con un power-up." % HITS_N),
            "boxes": ("Collezionista", "Raccogli tutte le casse in ogni giro di una gara. Ne basta una per fila."),
            "comeback": ("Rimonta", "Vinci una gara di almeno due giri in cui eri ultimo all'inizio dell'ultimo giro."),
            "ram": ("Fate largo!", "Sperona un kart con la sirena, facendolo schiantare o cadere fuori pista."),
            "crashes15": ("Mai arrendersi", "Vinci una gara da 150 cc a 250 cc nonostante almeno %d incidenti." % CRASHES_N),
            "photo": ("Finale turbo", "Fai il sorpasso decisivo negli ultimi %d secondi di una gara con una lattina turbo attiva." % PHOTO_S),
            "hundred49": ("Cento contro %d" % ACH_OPP, "Fai %d punti in un campionato 250 cc contro %d"
                          " kart del computer,<br>senza altre impostazioni personali." % (HUNDRED_POINTS, ACH_OPP)),
            "pros": ("Pro", "Vinci una gara in 250 cc contro %d kart del computer<br>con il modello Pro di Per pilota." % ACH_OPP),
            "david": ("Davide e Golia", "Vinci una gara di campionato con taglia %d %% contro almeno %d kart"
                      " del computer, tutti con taglia %d %%." % (DAVID_DU, DAVID_MIN, DAVID_OPP)),
            "lvall": ("Tutti i livelli", "Vinci una medaglia in ognuno dei %d livelli." % ACH_LISTS["lvall"]),
            "lv48": ("Collezionista d'oro", "Vinci l'oro in ognuno dei %d livelli." % ACH_LISTS["lv48"]),
            "lvmonth": ("Mese d'oro", "Vinci l'oro in ognuno dei %d livelli di un mese." % ACH_LISTS["lvmonth"]),
            "drivers7": ("Tutti al volante", "Fai un tempo nella prova a tempo con ognuno dei 7 piloti,<br>tutti sulla stessa pista e nella stessa classe."),
            "mix10": ("Ben mixato", "Porta a termine sfide con %d modelli Mix diversi." % ACH_LISTS["mix10"])},
    "medals": ("Oro", "Argento", "Bronzo"),
    "volumes": ("Volume della musica", "Volume degli effetti"),
    "ch_r_medals": ("Medaglia d'oro", "Medaglia d'argento", "Medaglia di bronzo"),
    "ch_r_none": "Nessuna medaglia",
    "chars": ("Moorhuhn", "Lesshuhn", "Moorfrosch", "Pumpkin", "Pupazzo", "Kröt", "Hank"),
    "new_row": "Piloti migliori", "karts_row": "Kart del computer",
    "items": "Oggetti", "item_respawn": "Nuova cassa", "item_special": "Oggetti speciali",
    "item_respawn_info": "Dopo quanto tempo torna una cassa<br>quando un kart l'ha presa?<br>3 s: come nel gioco.",
    "item_special_info": "Quanto spesso un oggetto è speciale, tre volte più forte?"
                         "<br>È più grande, dura di più o va più lontano."
                         "<br>Vale per tutti i kart. Il tuo brilla allora d'oro.",
    "peritem_row": "Per oggetto",
    "items_all_infos": ("Quanto sono grandi palla viscida, buco nero, cassa finta e campo X?"
                        "<br>Quelli grandi colpiscono anche da più lontano.<br>100 %: come nel gioco.",
                        "Per quanto tempo un colpo ferma un kart? Vale per missile guidato,"
                        "<br>palla viscida, buco nero, cassa finta e campo X.<br>100 %: come nel gioco.",
                        "Quanto durano sirena, scudo e lattina turbo?"
                        "<br>100 %: come nel gioco, 8 s, 15 s e 5 s."),
    "peritem_info": "No: quello che sta sotto vale per ogni oggetto."
                    "<br>Altrimenti: ogni oggetto ha i suoi valori, secondo il modello scelto."
                    "<br>Invio mostra tutti i modelli.",
    "itml_title": "Modelli per oggetto",
    "item_names": ("Missile guidato", "Palla viscida", "Sirena", "Scudo", "Buco nero", "Cassa finta", "Campo X", "Lattina turbo"),
    "itemd_cols": ("Quota", "Speciale", "Taglia", "Durata", "Spinta", "Colpo", "Portata", "A terra", "Velocità"),
    "range_to": " - ",
    "itemd_heads": ("Quota", "Speciale", "Forze"),
    "item_all": "Tutti gli oggetti",
    "itemd_str": ("come nel gioco", "modificato"),
    "itemd_mixed": "misto",
    "itemd_line_none": "tutte le forze come nel gioco",
    "itemd_line_end": "Invio o clic: modifica le forze",
    "itemx_title": "Forze: %s",
    "itemd_place": "posizione",
    "itemd_never": "Sempre",
    "itemd_info": ("Quanto spesso un kart riceve questo oggetto? Contano le quote tra loro,"
                   "<br>la somma può non essere 100. Con quote tue l'oggetto non dipende"
                   "<br>più dalla posizione. Tutte a 0 (posizione): come nel gioco.",
                   "Quanto spesso questo oggetto è speciale, tre volte più forte?"
                   "<br>In percentuale, per ogni kart.",
                   "Quanto è grande l'oggetto: fin dove colpisce, quanto grande appare?"
                   "<br>100 %: come nel gioco.",
                   "Quanto durano gli oggetti, in % del loro tempo?"
                   "<br>100 %: come nel gioco, sirena 8 s, scudo 15 s, lattina turbo 5 s.",
                   "Con quanta forza l'oggetto spinge il tuo kart?<br>100 %: come nel gioco.",
                   "Per quanto tempo un colpo ferma il kart?"
                   "<br>100 %: come nel gioco, {} s, in base a oggetto e pilota.",
                   "Fin dove vola o cerca l'oggetto?<br>100 %: come nel gioco.",
                   "Quanto resta a terra l'oggetto prima di sparire?"
                   "<br>Sempre: finché un kart non ci passa sopra, come nel gioco.",
                   "A che velocità vola il missile guidato?"
                   "<br>100 %: come nel gioco. Mai più lento dei kart."),
    "rocket_reach_info": "Fin dove vola e cerca il missile guidato?"
                         "<br>Se aumenti è anche più grande, se riduci più piccolo."
                         "<br>100 %: come nel gioco.",
    "itemd_time_info": ("Quanto dura l'oggetto?<br>{} s: come nel gioco.",
                        "Per quanto tempo un colpo ferma il kart? Poi riparte."
                        "<br>100 %: come nel gioco, {} s, in base al pilota."
                        "<br>Se aumenti resta bruciato più a lungo.",
                        "Per quanto tempo sparisce un kart che cade nel buco nero?"
                        "<br>100 %: come nel gioco, {} s, in base al pilota.",
                        "Per quanto tempo il campo X frena un kart?<br>100 %: come nel gioco, {} s."),
    "itml_names": {"ip_std": "Standard", "ip_equal": "Tutti pari", "ip_attack": "Solo attacco",
                   "ip_speed": "Solo velocità", "ip_strong": "Oggetti forti", "ip_weak": "Oggetti deboli",
                   "ip_chaos": "Caos", "ip_bigtraps": "Trappole grandi", "ip_longstop": "Stop lungo",
                   "ip_shortstop": "Stop breve", "ip_trapchaos": "Caos di trappole",
                   "ip_lucky": "Busta sorpresa", "ip_jackpot": "Jackpot", "ip_turbolotto": "Lotteria turbo",
                   "ip_trapmix": "Mix di trappole",
                   "ip_rockets": "Pioggia di missili", "ip_slime": "Lotta viscida", "ip_holes": "Solo buchi", "ip_smallbig": "Piccolo ma tosto", "ip_triple": "Tripla scorta"},
    "itml_info": {
        "changed": "I tuoi valori, non ancora salvati.<br>Modifica, poi Salva una copia: uno slot tuo.",
        "own": "Il tuo modello.<br>Modifica lo cambia e lo salva da solo.",
        "ip_std": "Gli oggetti come nel gioco:<br>estratti in base alla posizione, ogni forza 100 %.",
        "ip_equal": "Ogni oggetto con la stessa frequenza,<br>in qualsiasi posizione.",
        "ip_attack": "Solo missile guidato, palla viscida, buco nero,<br>cassa finta e campo X.",
        "ip_speed": "Solo sirena e lattina turbo.",
        "ip_strong": "Ogni forza 400 %, solo Colpo 200 %,<br>gli oggetti in base alla posizione.",
        "ip_weak": "Ogni forza 25 %,<br>gli oggetti in base alla posizione.",
        "ip_chaos": "Più oggetti d'attacco, 3 volte ciascuno, 30 % speciali<br>(1 volta): grandi, veloci, duraturi, con colpi brevi.",
        "ip_bigtraps": "Solo buco nero, cassa finta e campo X,<br>quattro volte più grandi.",
        "ip_longstop": "Solo missile guidato, palla viscida, buco nero,<br>cassa finta e campo X, un colpo ti ferma il doppio.",
        "ip_shortstop": "Solo missile guidato, palla viscida, buco nero,<br>cassa finta e campo X, un colpo ti ferma metà tempo.",
        "ip_trapchaos": "Buco nero, cassa finta e campo X, 3 volte,<br>grandi il doppio, 70 % speciali (1 volta), colpi brevi.",
        "ip_lucky": "50 % normali, 25 % a metà forza (blu),<br>25 % a forza doppia (oro), ogni variante da 1 a 5 volte.",
        "ip_jackpot": "Gli oggetti come nel gioco,<br>ma uno su dieci è quattro volte più forte (oro).",
        "ip_turbolotto": "Solo sirena e lattina turbo in quattro varianti:<br>da metà forza (blu) a quattro volte più forti (oro).",
        "ip_trapmix": "Solo buco nero, cassa finta e campo X:<br>normali, piccoli con colpi lunghi o grandi con colpi brevi.",
        "ip_rockets": "80 % missili guidati, da piccoli e agili<br>(3 volte) a enormi e fulminei, 20 % scudi.",
        "ip_slime": "Solo palle viscide in cinque varianti: da piccole<br>e veloci (5 volte) a otto volte più grandi (oro).",
        "ip_holes": "Solo buchi neri di cinque taglie, in parti uguali:<br>50 (5 volte), 100, 200 (3 volte), 300 e 400 %.",
        "ip_smallbig": "Solo oggetti che fermano un kart: i piccoli (blu)<br>quattro volte più a lungo, i grandi (oro) pochissimo.",
        "ip_triple": "Gli oggetti come nel gioco,<br>ma puoi usarli tre volte ciascuno."},
    "itml_heads": ("Miei", "Quote", "Forza", "Trappole"),
    "vars_head": "Varianti", "vars_line_end": "Invio o clic: modifica le varianti",
    "vars_title": "Varianti: %s", "vars_normal": "Normale", "vars_special": "Speciale", "vars_n": "Variante %d",
    "vars_del": "Elimina", "vars_new": "Nuova variante", "chg_vars": "%d varianti",
    "vars_look": "Icona", "vars_num": "Usi",
    "vname_info": "Invio o clic: un nome tuo per questa variante,<br>fino a %d caratteri.",
    "vname_title": "Rinomina la variante", "vname_prompt": "Nuovo nome, fino a %d caratteri:<br>(lascia vuoto per: %%s)",
    "vars_info_share": "Quanto spesso l'oggetto è questa variante? Contano le quote tra loro,"
                       "<br>la somma può non essere 100. Accanto c'è la sua parte in percentuale.<br>Tutte a 0: sempre %s.",
    "vars_info_num": "Quante volte puoi usare l'oggetto? Ogni pressione del tasto ne consuma uno,"
                     "<br>l'icona in gara fa il conto. Una nuova cassa sostituisce il resto.",
    "vars_info_look": "Icona: %s<br>Così in gara vedi che hai questa variante.",
    "vars_info_del": "Elimina questa variante.",
    "vars_info_new": "Un'altra variante con una quota di %d, per il resto come l'ultima.<br>Possono essere cinque.",
    "vars_colors": ("senza colore", "blu", "oro"), "vars_sizes": ("piccola", "normale", "grande"), "vars_look_std": "come nel gioco",
    "routes_row": "Scorciatoie", "routes_value": "scorciatoie",
    "routes": ("Solo tu", "Anche avversari"),
    "routes_info": "Chi prende le scorciatoie?<br>Solo tu: come nel gioco."
                   "<br>Anche avversari: negli ultimi giri più di rado in testa.",
    "startpos_row": "Partenza", "startpos": ("da classifica", "in fondo"),
    "startpos_info": "Da dove parti in un campionato?<br>Da classifica: come nel gioco."
                     "<br>In fondo: dall'ultimo posto in ogni gara.",
    "karts_info": "Quanti kart del computer corrono con te?<br>6 (5 in due giocatori): come nel gioco. Di più: con copie (Hank 2 ...)."
                  "<br>A caso: da 1 a 49, diverso per ogni campionato.",
    "new_info": "Quanti dei sei piloti seguono la traiettoria imparata?"
                "<br>Frenano prima delle curve ed escono di pista meno spesso.<br>0: come nel gioco. Anche le copie: Hank 2 guida come Hank.",
    "size_all_value": "taglia %d %%",
    "size_all_info": "Vale per tutti i kart, anche il tuo, nelle gare contro il computer.<br>Quelli grandi pesano di più, quelli piccoli di meno.",
    "perchar_row": "Per pilota",
    "perchar_info": "No: Ritmo, Piloti migliori e Taglia qui sotto valgono per tutti."
                    "<br>Altrimenti: ogni pilota ha i suoi valori, secondo il modello scelto."
                    "<br>Invio mostra tutti i modelli.",
    "cp_equal": "Tutti pari", "cp_rival": "Rivale", "cp_reverse": "Al contrario", "cp_pros": "Pro",
    "cp_giants": "Giganti", "cp_dwarfs": "Nani", "cp_david": "Davide e Golia",
    "cp_snowmen": "Pupazzi", "cp_chaos": "Caos", "cp_std": "Standard",
    "cp_goliath": "Golia", "cp_bullies": "Spintoni", "cp_half": "Metà e metà", "cp_hens": "Duello di galline", "cp_mouse": "Topo ed elefante",
    "figl_heads": ("Miei", "Ritmo", "Taglia", "Piloti"),
    "figl_info": {
        "changed": "I tuoi valori, non ancora salvati.<br>Modifica, poi Salva una copia: uno slot tuo.",
        "own": "Il tuo modello.<br>Modifica lo cambia e lo salva da solo.",
        "cp_std": "Gli avversari come nel gioco:<br>il ritmo della classe, taglia 100 %.",
        "cp_equal": "Ogni pilota alla velocità massima del più veloce,<br>in ogni classe e ogni tuning.",
        "cp_rival": "Pupazzo va al 200 %,<br>gli altri al ritmo del gioco.",
        "cp_reverse": "I lenti veloci, i veloci lenti:<br>ritmo da 50 a 200 %.",
        "cp_pros": "Tutti i piloti al 150 % e migliorati.<br>Per l'obiettivo Pro.",
        "cp_giants": "Kart del computer con taglia 400 %,<br>il tuo kart come sempre.",
        "cp_dwarfs": "Kart del computer con taglia 25 %,<br>il tuo kart come sempre.",
        "cp_david": "Kart del computer con taglia 200 %%,<br>il tuo kart 50 %%. Per l'obiettivo"
                    "<br>Davide e Golia da %d kart del computer in su." % DAVID_MIN,
        "cp_snowmen": "Solo Pupazzo è attivo:<br>tutti i kart del computer sono pupazzi di neve.",
        "cp_chaos": "Ogni pilota con la sua taglia<br>e il suo ritmo.",
        "cp_goliath": "Il tuo kart con taglia 200 %,<br>i kart del computer solo 50 %.",
        "cp_bullies": "Kart del computer con taglia 50 %, ma forza 200 %.<br>Il tuo kart ha taglia normale e solo forza 50 %.",
        "cp_half": "Moorhuhn, Moorfrosch, Pupazzo e Hank:<br>migliorati, ritmo e taglia 120 %. Gli altri come nel gioco.",
        "cp_hens": "Solo Moorhuhn e Lesshuhn sono attivi:<br>tutti i kart del computer sono galline.",
        "cp_mouse": "I veloci piccoli, i lenti grandi:<br>ritmo come in Al contrario, taglia da 50 a 200 %."},
    "chars_title": "Modelli per pilota", "chars_heads": ("Ritmo", "Migliorato"),
    "yesno": ("No", "Sì"),
    "char_tempo_info": "Quanto è veloce questo pilota? Come Ritmo sotto Avversari.<br>Vale finché Per pilota è attivo.",
    "char_smart_info": "Questo pilota segue la traiettoria imparata?<br>Vale finché Per pilota è attivo.",
    "chars_head_on": "Attivo",
    "char_on_info": "Questo pilota corre come kart del computer? Anche il tuo.<br>Un pilota resta sempre attivo."
                    "<br>Vale finché Per pilota è attivo.",
    "chars_head_size": "Taglia", "size_du_name": "Tu",
    "chars_head_str": "Forza", "char_str_same": "Come taglia",
    "char_str_info": "Peso negli scontri. 100 %: come questo pilota nel gioco originale.<br>Un kart forte spinge via gli altri"
                     " e va veloce come prima.<br>Come taglia: un kart grande il doppio è forte il doppio.",
    "str_du_info": "Peso del tuo kart negli scontri (in due giocatori: entrambi i kart).<br>"
                   "100 %: come il tuo pilota nel gioco originale. Il ritmo non cambia.<br>Come taglia: un kart grande il doppio è forte il doppio.",
    "char_size_info": "Taglia del kart di questo pilota in percentuale.<br>"
                      "Vale con Per pilota nelle gare contro il computer.",
    "size_du_info": "Taglia del tuo kart in percentuale (in due giocatori: entrambi i kart).<br>"
                    "Vale con Per pilota nelle gare contro il computer.",
    "opp_info": "Predefinito: fino a 150 cc 0 %, 200 cc 50 %, da 250 cc 100 %"
                "<br>0 %: frenati come nel gioco, 100 %: a tutto gas come te"
                "<br>oltre 100 %: più potenti di te, sotto 0 %: più lenti",
    "info": ("Lunghezza dei rapporti, come il fattore di una classe:<br>più lunghi: velocità massima più alta."
             "<br>150 cc: 1.30, 200 cc: 1.47, 250 cc: 1.55",
             "Spinta del motore, e quanta ne scaricano<br>a terra le gomme."
             "<br>150 cc: 100 %, 200 cc: 150 %, 250 cc: 200 %",
             "Presa delle gomme, di lato e nel senso di marcia.<br>Poca aderenza: le ruote slittano,"
             "<br>il kart scivola. 100 %: il valore del pilota",
             "Massa del kart. Leggero: scatto rapido, ma<br>velocità massima più bassa."
             "<br>100 %: il valore del pilota",
             "Forza dei freni.<br>100 %: il valore del pilota",
             "Angolo massimo di sterzata.<br>100 %: il valore del pilota",
             "Schiaccia il kart sulla strada con la velocità:<br>più presa in curva,"
             " velocità massima più bassa.<br>100 %: il valore del pilota",
             "Gravità di tutta la gara: tutti i kart<br>e gli oggetti liberi."
             "<br>100 %: come nel gioco. Poca: salti lunghi"),
}
GAME = {
    100: "Giro %d/3", 101: "Posizione %d", 102: "Tempo", 103: "Giro", 104: "Record", 110: "Contromano!",
    120: "GO", 121: "1", 122: "2", 123: "3",
    130: "Pausa", 135: "Continua", 136: "Ricomincia", 137: "Termina la gara",
    147: "Hai vinto!!!",
    200: "Menu principale", 201: "Modalità gara", 202: "Record", 203: "Impostazioni", 204: "Crediti", 205: "Esci",
    210: "Impostazioni", 217: "Indietro",
    230: "Vuoi uscire dal gioco?", 231: "Sì, esci", 232: "No, continua a giocare",
    280: "Modalità gara", 281: "Un giocatore", 282: "Prova a tempo", 283: "Campionato", 284: "Due giocatori", 286: "Campionato",
    287: "Indietro", 290: "Risoluzione", 291: "Indietro",
    300: "Scegli il pilota", 301: "Giocatore 1", 302: "Giocatore 2", 303: "OK", 304: "Indietro",
    310: "Moorhuhn", 311: "Lesshuhn", 312: "Moorfrosch", 313: "Pumpkin", 314: "Pupazzo", 315: "Kröt", 316: "Hank",
    320: "Scegli la pista", 321: "Tempi migliori", 322: "Avvia la gara", 323: "Indietro",
    330: "Classe", 331: "Scegli la classe", 332: "50 cc", 333: "100 cc", 334: "150 cc",
    340: "ESEMPIO", 341: "Indietro", 350: "Scegli il campionato", 353: "Avvia il campionato", 354: "Indietro",
    400: "Moorhuhn X", 402: "Isola", 403: "Egitto", 404: "Fabbrica", 405: "Miniera", 406: "Castello", 407: "Palude",
    480: "A tua scelta", 481: "A caso", 482: "Campionato 1", 483: "Campionato 2",
    358: "Giocatore 1", 359: "Giocatore 2", 360: "Risultato", 361: "Giro 1: %s", 362: "Giro 2: %s", 363: "Giro 3: %s",
    364: "Totale: %s", 367: "Avanti", 368: "Vincitore",
    370: "Record", 371: "Giocatore", 372: "Totale", 373: "Pilota", 374: "Fantasma", 375: "NUOVO", 376: "Ripeti la gara",
    378: "Menu principale", 379: "Giro migliore", 380: "Posto", 382: "FANTASMA", 383: "NUOVO",
    390: "Risultato della pista", 391: "Ripeti la gara", 392: "Avanti", 394: "Giro migliore",
    500: "Classifica", 501: "Classifica finale", 502: "Pista successiva", 503: "Menu principale", 504: "Avanti",
    510: "Nuovo record", 511: "Hai fatto un nuovo record!<br>Come ti chiami?",
    512: "Nuovo record per il giocatore 1!<br>Come ti chiami?", 513: "Nuovo record per il giocatore 2!<br>Come ti chiami?", 514: "Avanti",
    520: "Record", 521: "Scegli una lista dei record", 522: "Prova a tempo", 523: "Campionato", 524: "Indietro",
    530: "Record<br>Prova a tempo", 531: "Carica il fantasma", 532: "Indietro", 533: "Punti", 534: "Record<br>Campionato",
    569: "Avanti",
    570: "Qui nessuno guida bene come te!", 571: "Gran bella guida!", 572: "Fantastico!", 573: "Niente male!",
    574: "Puoi fare di meglio!", 575: "Ti sei addormentato per strada?", 576: "Meglio non parlarne...",
}
ROLES = ("Editore", "Idea del gioco", "Concept", "Direzione del progetto", "Audio", "Controllo qualità", "Programmazione online", "Sito web",
         "Confezione", "Manuale", "Impaginazione", "Sviluppo", "Programmazione", "Grafica delle piste", "Personaggi e grafica delle piste",
         "Animazione dei personaggi", "Gioco e piste", "Piste", "Gestione del progetto", "Beta test", "Al volante")
END = "Grazie per aver giocato!"
