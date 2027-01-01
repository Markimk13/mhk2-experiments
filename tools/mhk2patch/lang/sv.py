"""Swedish (svenska). The rules of these files: __init__.py."""
from ..consts import *

TEXTS = {
    "language": ("Språk", "Svenska"),
    "phys": "60 FPS-körfysik", "off": "Av", "on": "På", "tuning": "Trimning",
    "unlock_all": "Allt upplåst",
    "v11": "V1.1-data", "v11_builtin": "På (speldata)", "restart": "(omstart)", "res": "Upplösning", "res_button": "Välj",
    "upd": "Sök uppdateringar", "upd_button": "Uppdatering till %s finns", "groups": ("Ljud och bild", "Spel"),
    "opt_volumes": ("Musik", "Effekter"), "quality": "Kvalitet", "qualities": ("Låg", "Medel", "Hög"),
    "rows": ("Utväxling", "Motorkraft", "Väggrepp", "Vikt", "Bromsar", "Styrning", "Marktryck", "Tyngdkraft"),
    "limit": ("På gränsen: extremt, men körbart", "Precis på gränsen: nätt och jämnt körbart"),
    "points": "krav %d, risk %d", "points_low": "Krav %%d (på gränsen från %d), risk %%d",
    "points_over": "Krav %%d, risk %%d: för riskabelt (körbart till %d)",
    "next": "Nästa", "back": "Tillbaka",
    "kart": "Kart", "world": "Värld", "preset": "Mall",
    "presets": ("50 cc", "100 cc", "150 cc", "200 cc", "250 cc", "Raket", "Formel 1", "Rally", "Blankis", "Bromsfel", "Tungvikt",
                "Fjädervikt", "Fjäderlätt", "300 cc", "Snigel", "Vansinne", "Månfärd", "Månraket", "Jupiter", "Maximal energi"),
    "unsaved": "Ej sparad", "own_default": "Egen",
    "pick_heads": ("Egna", "Snabba", "Annorlunda", "Klasser"),
    "pick_changed": "Ändrad", "edit": "Redigera",
    "erw_values": ("Tempo %d %%", "förbättrade %d", "kartar %s", "längst bak", "Special %d %%", "Ny låda %s"),
    "all_presets": "Alla mallar", "erw": "Avancerat", "erw_random": "Slump", "erw_std": "Standard",
    "erw_hint": "Enter: Redigera", "shot": ("F12: Skärmbild", "Skärmbilden är sparad", "Skärmbilden sparades inte"), "hot_r": "R: Slump", "hot_std": "Del: Standard", "hot_preset": "Del: som i mallen", "hot_saved": "Del: som sparat",
    "chg_more": "+ %d till", "chg_all": "Alla", "chg_du": "Din kart", "chg_changed": "%s (ändrad)",
    "chg_only": ("Bara %s", "Utan %s", "fällor", "Alla förare", "Alla föremål"),
    "reset_vals": ("standard", "genast"), "reset_rows": ("Vatten / stup", "Bankant", "Reset-tangent"),
    "reset_short": ("vatten %s", "kant %s", "tangent %s"),
    "opp_tab": "Hur många kartar kör mot dig, var startar du, och hur snabba är motståndarna?",
    "items_tab": "Hur snabbt kommer en föremålslåda tillbaka, och hur starka är föremålen?",
    "reset_tab": "Hur många varv har ett lopp,<br>och hur länge väntar en kart innan den är tillbaka på banan?",
    "tv": "Banvarianter", "tv_values": ("Original", "Baklänges", "Spegelvänd", "Baklänges + spegel"), "tv_height": "Höjd %d %%",
    "tv_gone": "Filen saknas", "tv_info": "Banorna i ett mästerskap.<br>Egna banor från editorn (.txt) läggs i<br>mappen data/tracks och syns sedan här.", "tv_short": "varianter: %d",
    "grav_info": "Tyngdkraft i mästerskapets alla lopp.<br>Standard: som i spelet, i tuningklassen mallens värde.", "grav_short": "tyngdkraft %d %%",
    "lap_times": ("Varv", "Totalt"), "laps": "Varv", "laps_short": "varv %d",
    "laps_info": "Hur många varv har ett lopp i ett mästerskap?<br>3: som i spelet.",
    "reset_infos": ("Hur länge väntar en kart som har fallit i vattnet eller"
                    "<br>ner i djupet innan den är tillbaka på banan?<br>Standard: som i spelet, 1.1 till 1.4 s beroende på förare.",
                    "Hur länge väntar en kart som har rört vid banans kant"
                    "<br>innan den är tillbaka på banan?<br>Genast: som i spelet.",
                    "Hur länge väntar din kart när du själv"
                    "<br>ställer tillbaka den på banan?<br>Genast: som i spelet."),
    "chg_chars": ("tempo %d %%", "förbättrad", "storlek %d %%", "styrka %d %%"),
    "chg_more_texts": ("standardtempo", "ej förbättrad", "styrka som storlek", "lika ofta", "efter placering"),
    "erw_conf": ("Välja slumpvis?", "Välja standard?"),
    "erw_conf_info": "Dina ändrade värden finns inte sparade i någon mall<br>och går förlorade.",
    "edit_title": "%s", "edit_changed": " (ändrad)",
    "tour": (
        ("Nytt: Avancerat", "På sidan *Välj mästerskap* finns nu knappen"
         "<br>*Avancerat*. Där ställer du in två saker under *Motståndare*:"
         "<br><br>*Tempo*: hur snabbt datorkartarna kör"
         "<br>*Bättre förare*: hur många som kör en bättre linje"
         "<br><br>Vinn med ett snabbare *Tempo* än standard eller med"
         "<br>*Bättre förare*. Då öppnas fler inställningar."),
        ("Nytt: fler kartar", "Under *Avancerat*, *Motståndare* finns tre nya rader:"
         "<br><br>*Datorkartar*: upp till 49 motståndare i ett lopp"
         "<br>*Startplats*: starta längst bak i mästerskapet"
         "<br>*Genvägar*: datorkartarna tar dem också"
         "<br><br>Vinn ett mästerskap med en av dem ändrad.<br>Sedan får varje förare sina egna värden."),
        ("Nytt: Per förare", "Under *Avancerat*, *Motståndare* finns nu *Per förare*:"
         "<br>med den får varje förare sitt eget tempo och sin egen storlek."
         "<br><br>Slå på den och välj en mall under *Förare*."
         "<br>*Lika snabba* är redan vald: alla kör lika fort."
         "<br><br>Fliken *Bana* är också ny: antalet varv, och hur länge<br>en kart väntar innan den är tillbaka på banan."
         "<br><br>Vinn ett mästerskap med en av de här mallarna.<br>Sedan är det föremålens tur."),
        ("Nytt: Föremål", "Under *Avancerat* finns nu *Föremål*:"
         "<br><br>*Ny låda*: hur snabbt en föremålslåda kommer tillbaka"
         "<br>*Specialföremål*: hur ofta ett föremål är mycket starkare"
         "<br><br>Under *Förare* öppnar *Redigera* alla värden, och du"
         "<br>kan spara egna mallar."
         "<br><br>Vinn ett mästerskap med ändrade föremål."),
        ("Nytt: Per föremål", "Under *Avancerat*, *Föremål* finns nu *Per föremål*:"
         "<br>med den får varje föremål sin egen andel och styrka."
         "<br>Slå på den. *Alla lika* är redan vald."
         "<br><br>Vinn ett mästerskap med en mall för<br>*Per föremål* (inte *Standard*)."),
        ("Nytt: redigera föremål", "Under *Avancerat*, *Föremål* öppnar *Redigera* nu"
         "<br>alla värden, och du kan spara egna mallar."
         "<br><br>Med *Per föremål* av gäller *Storlek*, *Träff*<br>och *Tid* för alla föremål."
         "<br><br>Vinn ett mästerskap med egna värden<br>för *Per föremål*. Sedan får varje föremål varianter."),
        ("Nytt: Trimning", "*Trimningsklassen* är den sjätte klassen. Här finns"
         "<br>kartar och världar som spelet inte har."
         "<br><br>Du börjar med fem mallar. *300 cc* är redan vald,"
         "<br>så du kan köra direkt."
         "<br><br>Vinn ett mästerskap i den här klassen.<br>Då öppnas alla mallar."),
        ("Trimning: allt öppet", "*Redigera* visar nu alla åtta värden: även väggrepp,"
         "<br>vikt, bromsar, styrning, marktryck och tyngdkraft."
         "<br><br>Gillar du en kart? Med *Spara en kopia* blir den"
         "<br>din egen mall. Du har plats för åtta."
         "<br><br>Prova en *Tyngdkraft* under 50 %: då blir hoppen långa."
         "<br>Raden *På gränsen* visar om det fortfarande går att köra."),
        ("Din första prestation", "Du har klarat din första prestation."
         "<br><br>Alla prestationer och din statistik finns under"
         "<br>*Rekord*, *Statistik*."),
        ("Ditt första rekord", "Du har satt ett rekord i tidslopp."
         "<br><br>Loppet är nu din fantom: i nästa tidslopp"
         "<br>på banan kör det mot dig."
         "<br><br>Slår du det, kör du mot det nya."),
        ("Trimning: alla mallar", "Sidan *Trimning* visar nu alla mallar."
         "<br><br>*Redigera* är också nytt. Där ändrar du två värden"
         "<br>i mallen som du har valt:"
         "<br>*Utväxling*: hur snabbt karten kan gå"
         "<br>*Motorkraft*: hur kraftigt den accelererar"
         "<br><br>Prova: ta *300 cc* och höj båda."
         "<br><br>Vinn ett mästerskap med ändrade värden.<br>Då öppnas de andra sex."),
        ("Nytt: Varianter", "Varje föremål kan nu ha upp till fem *varianter*:"
         "<br>små och ofarliga, enorma och sällsynta, som du vill."
         "<br>Slumpen avgör vilken en kart får."
         "<br><br>*Normal* och *Special* finns redan. Öppna *Redigera*"
         "<br>för föremålen och välj ett föremål under *Varianter*."
         "<br><br>*Symbol* visar i loppet"
         "<br>vilken variant du har. Ha så kul!"),
     ("Nytt: Utmaningar", "*Tävlingsläge* har nu *Utmaning*:"
         "<br>korta sträckor mot klockan, med medaljer."
         "<br>"
         "<br>*Nivåer*: 48 uppgifter. Brons öppnar nästa nivå."
         "<br>"
         "<br>*2 spelare*: ni kör samma sträcka efter varandra,"
         "<br>den snabbaste får poängen."
         "<br>"
         "<br>När du kommer längre i nivåerna"
         "<br>öppnas nya sorters utmaningar.")),
    "tour_goals": ("Vinn ett mästerskap, sedan kan du ställa in motståndarna.",
                   "Nästa mål: vinn med snabbare Tempo eller Bättre förare.",
                   "Nästa mål: ändra Datorkartar, Startplats eller Genvägar och vinn.",
                   "Nästa mål: vinn med Per förare och en mall.",
                   "Nästa mål: ändra något hos föremålen och vinn.",
                   "Nästa mål: vinn med Per föremål och en mall.",
                   "Nästa mål: vinn med en trimningsmall, så öppnas alla.",
                   "Nästa mål: ändra Utväxling eller Motorkraft och vinn.",
                   "Nästa mål: vinn med egna värden för Per föremål."),
    "tour_pick": ("Snabbare än alla klasser i spelet, men fortfarande lättkörd.",
                  "Extremt snabb med mycket väggrepp. Bara för snabba reaktioner!",
                  "Nästan inget väggrepp: karten sladdar i varje kurva.",
                  "Låg tyngdkraft: varje krön blir ett långt hopp.",
                  "Lugnt och långsamt, för att titta på banorna."),
    "edit_buttons": ("Spara", "Byt namn", "Ta bort", "Återställ", "Tillbaka"), "edit_copy": "Spara en kopia",
    "ph_transfer": "Överför fantomkart", "hs_views": ("Rankning", "Per förare"), "hs_driver": "Förare",
    "edit_full": "Alla 8 platser är upptagna: ta först bort en egen mall.",
    "kart_place": "Du kom på plats %d!",
    "finish_place": "Du kom på plats %d!",
    "slot": "Plats", "empty": "(tom)",
    "delete": "Ta bort", "rename_title": "Byt namn på mall",
    "rename_prompt": "Nytt namn för plats %d:<br>(lämna tomt för standardnamnet)",
    "name_taken": "Det namnet finns redan:",
    "hint": "Innan du kan välja en högre motorklass"
            "<br>måste du först vinna båda mästerskapen!",
    "unlock": "Du har låst upp det %s mästerskapet<br>i klassen %scc!",
    "first": "första", "second": "andra",
    "winter": "Vinter", "class_unlocked": "Du har låst upp klassen %s cc!",
    "tuning_unlocked": "Du har låst upp trimningsklassen!",
    "ach_hidden": ("?", "En dold prestation. Den visas<br>så snart du kan klara den."),
    "erw_last": ("Inga egna inställningar", "Räknas som standard i rekordlistorna"),
    "hs_tune": "Trimning: %s", "hs_tune_other": "andra värden", "ch_custom": "%s: egna inställningar",
    "res_custom": "%s, egna inställningar", "res_custom2": "%s<br>egna inställningar",
    "opp": "Motståndare", "resets": "Bana", "opp_row": "Tempo", "std": "standard", "random": "Slump", "class": "Klass",
    "top": "Toppfart:", "top_about": "ca %d km/h", "top_two": "ca %d / %d km/h",
    "ch_left": "%d m kvar",
    "lv_tab": "Nivåer", "lv_month": "Månad %d/%d", "lv_month_before": "Förra månaden %d/%d", "lv_pager": "%d-%d av %d", "lv_pager_levels": "%d.1-%d.8 (%d av %d)",
    "wk_this": "Den här veckan", "wk_last": "Förra veckan", "wk_date": "%s %%02d/%%02d", "wk_days": ("Må", "Ti", "On", "To", "Fr", "Lö", "Sö"),
    "wk_of": "%d av 7", "wk_over": "Förbi",
    # the challenges open step by step: per part what opens it, that it is new, the line at the medal
    "chu_off": "Vinn först mästerskap 2 i 150 cc", "chu_why": "%s: vinn först brons på nivå %d.8",
    "chu_new": ("Nytt: Dagens, en sträcka varje dag", "Nytt: Spara sträckor", "Nytt: Slump, alltid nya sträckor", "Nytt: Ange kod", "Nytt: Månad och förra månaden"),
    "chu_won": "Ny medalj, nivå %%d.%%d och %s upplåsta", "chu_won_what": ("Dagens", "Spara", "Slump", "kod", "Månad"),
    "lv_locked": "Låst", "lv_why": "Låst: vinn först brons på nivå %d.%d",
    "lv_name": "Nivå %d.%d", "lv_name_month": "Månad %d/%d, nivå %d.%d", "ch_next": "Nästa nivå", "ch_next_day": "Nästa dag",
    "mode_players": ("1 spelare", "2 spelare"), "tp_player": "Spelare %d", "tp_starts": "Spelare %d börjar", "tp_next": "Det är spelare %d:s tur",
    "tp_wins": "Spelare %d vinner omgången",
    "tp_tie": "Oavgjort: ingen poäng", "tp_nobody": "Ingen tid, ingen poäng", "tp_none": "ingen tid",
    "tp_rules": "Båda har %d:%02d minuter i sträck, bästa tiden räknas",
    "tp_new": "Ny sträcka", "tp_giveup": "Ge upp", "tp_reset": "Nollställ poängen",
    "tp_conf": ("Nollställa poängen?", "Ställningen blir 0 : 0 igen.<br>Spelare 1 börjar nästa omgång."), "tp_end": "Klart",
    "tp_hud": ("%d:%02d", "<scale 0.9>Tiden är ute</scale>"), "trap_hud": "Fällor", "race_again": "Kör loppet igen",
    "tp_r": ("Tid kvar %d:%02d", "Tiden är ute", "Det fattas %d.%02d s"), "tp_r_tie": ("Oavgjort, kör fortare!", "Oavgjort"), "tp_fin": ("Du vann", "Du förlorade"), "tp_ask": "Välj en av de tre mallarna",
    "tp_sum": ("Alla mallar, %s", "Tre förslag, mix %%d %%%%, %s"), "tp_sum_traps": ("fällor av", "fällor på"), "traps_set": ("%d fälla utlagd", "%d fällor utlagda"),
    "tr_title": "Regler", "tr_fixed": "Går att ändra före nästa omgång",
    "trap_row": "Fällor:", "tp_p_head": "Spelare %d, tid kvar %d:%02d",
    "ch_mode": "Utmaning", "ch_return": "Utmaningar", "values_none": "Standardvärden", "duel": "Duell", "ch_random": "Slump", "ch_daily": "Dagens",
    "ch_draw": "Bana: %s, %d m från %d %%",
    "ch_best": "Din bästa tid i dag: %s", "ch_best_none": "Ingen tid i dag än",
    "ch_p_daily": "Dagens utmaning", "ch_p_random": "Slumpad utmaning:",
    "ch_p_date": "%02d/%02d/%d", "ch_l_date": "%02d/%02d/%02d", "ch_p_best": "Bästa tid:", "ch_p_best_none": "ingen tid än",
    "ch_r_new": "Ny bästa tid", "ch_r_won": ("Ny medalj", "Ny medalj, nivå %d.%d upplåst"), "ch_r_lack": ("Det fattas %d.%02d s till guld", "Det fattas %d.%02d s till silver", "Det fattas %d.%02d s till brons"),
    "ch_save": "Spara", "ch_saved": "Sparad", "ch_list": "Sparade",
    "conf": ("Ta bort utmaningen?", "Ta bort mallen?"),
    "conf_delete": "Ja, ta bort", "conf_overwrite": "Ja, skriv över", "conf_cancel": "Avbryt",
    "conf_reset": ("Nollställa statistiken?", "Nollställa prestationerna?"), "conf_reset_yes": "Ja, nollställ",
    "conf_reset_info": ("Alla siffror i statistiken nollställs.<br>Dina prestationer finns kvar.",
                        "Alla prestationer och framsteg nollställs.<br>Din statistik finns kvar."),
    "st_reset": "Nollställ statistik", "ach_reset": "Nollställ prestationer",
    "chl_title": "Sparade", "chl_name": "Sparad %d", "chl_no": "Nr %d", "conf_chl_all": "Alla %d mallar tas bort, med sina tider.",
    "chl_empty": "Ingen utmaning sparad än",
    "chl_seed": "Ange kod", "chl_seed_title": "Ange kod",
    "chl_seed_prompt": "Skriv koden för en utmaning:", "chl_count": "%d av %d",
    "chl_seed_bad": "Fel kod (6 siffror, den första 1 till 8):",
    "ch_best_any": "Din bästa tid: %s", "ch_best_any_none": "Ingen tid än",
    "ch_seed": "Kod %u %03u", "ch_preset": "Mall:", "ch_driver": "Förare:", "ch_choice": "Urval:", "ch_choices": ("Alla mallar", "Tre förslag"),
    "ch_mix": "Mix %d", "ch_chance": "Mix-chans:", "ch_known_none": "ingen tid än",
    "rs": ("Toppfart:", "Snitt:", "Krascher:", "Power-ups:", "%d använda, %d träffar, träffad %d gånger"),
    "st_popup": "Prestation:", "st_button": "Statistik", "st_title": "Statistik", "ach_title": "Prestationer",
    "st_ach": "Prestationer: %d av %d", "st_none": "ingen än",
    "st_names": (("Körtid", "Körd sträcka", "Toppfart", "Bästa snitt", "Lopp", "Segrar"),
                 ("Snittplacering", "Mästerskap", "Nya rekord", "Utmaningar"),
                 ("Dagar i rad", "Power-ups", "Träffad av power-ups", "Krascher")),
    "st_l1": "%d h %02d min<br>%d km<br>%d km/h<br>%d km/h (%s)<br>%d, varav %d mot datorkartar<br>%d",
    "st_l2": "%d.%d<br>%d<br>%d i tidslopp<br>%d: {gold}, {silver}, {bronze}, utan medalj %d",
    "st_l3": "%d dagar, som längst %d dagar<br>%d använda, %d träffar<br>%d gånger<br>%d",
    "ach_done": "Klarad!", "ach_prog": "Hittills: %d av %d", "ach_presets": "Vinn ett lopp med var och en av dessa %d mallar: %s.",
    "ach": {"m50": ("Mästare 50 cc", "Vinn ett mästerskap i 50 cc."),
            "m100": ("Mästare 100 cc", "Vinn ett mästerskap i 100 cc."),
            "m150": ("Mästare 150 cc", "Vinn ett mästerskap i 150 cc."),
            "m200": ("Mästare 200 cc", "Vinn ett mästerskap i 200 cc."),
            "m250": ("Mästare 250 cc", "Vinn ett mästerskap i 250 cc."),
            "mtune": ("Trimningsmästare", "Vinn ett mästerskap i trimningsklassen."),
            "grand": ("Stormästare", "Vinn alla mästerskap i alla klasser."),
            "kmh250": ("250 km/h", "Kör 250 km/h i 250 cc."),
            "kmh500": ("500 km/h", "Kör 500 km/h innan du använder en turboburk i loppet."),
            "km100": ("100 km", "Kör 100 km totalt."),
            "km1000": ("1000 km", "Kör 1000 km totalt."),
            "gold": ("Guld!", "Vinn en guldmedalj i en utmaning."),
            "dgold10": ("Gyllene dagar", "Vinn guld i dagens utmaning 10 olika dagar."),
            "week": ("En vecka", "Kör dagens utmaning varje dag i en vecka, från måndag till söndag."),
            "records10": ("Fantomjägare", "Slå din egen fantom 10 gånger i tidslopp."),
            "rival200": ("Man mot man", "Vinn ett lopp mot en enda datorkart med Tempo 200 %, förbättrad."),
            "used100": ("Power-up-proffs", "Använd 100 power-ups."),
            "noitems": ("Utan hjälp", "Vinn ett lopp utan att plocka upp en power-up."),
            "f1": ("Formel 1", "Vinn ett lopp i trimningsklassen med mallen Formel 1."),
            "presets": ("Alla mallar", "Vinn ett lopp med var och en av de %d mallarna från Raket och framåt." % len(PRESETS_OWN)),
            "ch50": ("Utmanare", "Kör klart 50 utmaningar."),
            "perfect": ("Perfekt lopp", "Vinn ett lopp i 150 cc till 250 cc utan krasch och utan att bli träffad."),
            "allhit": ("Alla får något", "Träffa alla andra kartar med en power-up i ett och samma lopp."),
            "lapshit": ("Ärkefiende", "Träffa samma kart på varje varv i ett lopp på minst tre varv."),
            "escape": ("Kom undan", "Låt en målsökare som har siktat in sig på dig explodera högst %d m från dig,"
                       " utan sköld, blåljus eller återställning." % PU_ESCAPE_M),
            "sniper": ("Prickskytt", "Träffa en kart med en slemkula som har flugit minst %d m." % PU_SNIPER_M),
            "xfield": ("Backspegel", "Träffa karten precis bakom dig med X-fältet."),
            "fake": ("Lockbete", "Lägg en falsk låda bredvid en äkta föremålslåda och träffa en kart med den."),
            "hole": ("Mitt i prick", "Kasta ett svart hål precis framför karten framför dig."),
            "shield": ("Studsade av", "Låt en målsökare studsa mot din sköld."),
            "hits500": ("Power-up-mästare", "Träffa en kart med en power-up %d gånger." % HITS_N),
            "boxes": ("Paketsamlare", "Ta alla föremålslådor på varje varv i ett lopp. En ur varje rad räcker."),
            "comeback": ("Upphämtning", "Vinn ett lopp på minst två varv där du låg sist när sista varvet började."),
            "ram": ("Ur vägen!", "Ramma en kart med blåljuset så att den kraschar eller faller av banan."),
            "crashes15": ("Ge aldrig upp", "Vinn ett lopp i 150 cc till 250 cc trots minst %d krascher." % CRASHES_N),
            "photo": ("Turbospurt", "Kör om och vinn under loppets sista %d sekunder med en turboburk igång." % PHOTO_S),
            "hundred49": ("Hundra mot %d" % ACH_OPP, "Ta %d poäng i ett mästerskap i 250 cc mot %d"
                          " datorkartar,<br>i övrigt utan egna inställningar." % (HUNDRED_POINTS, ACH_OPP)),
            "pros": ("Proffs", "Vinn ett lopp i 250 cc mot %d datorkartar<br>med mallen Proffs för Per förare." % ACH_OPP),
            "david": ("David och Goljat", "Vinn ett mästerskapslopp i storlek %d %% mot minst %d datorkartar,"
                      " alla i storlek %d %%." % (DAVID_DU, DAVID_MIN, DAVID_OPP)),
            "lvall": ("Alla nivåer klara", "Vinn en medalj på var och en av de %d nivåerna." % ACH_LISTS["lvall"]),
            "lv48": ("Guldsamlare", "Vinn guld på var och en av de %d nivåerna." % ACH_LISTS["lv48"]),
            "lvmonth": ("Gyllene månad", "Vinn guld på var och en av de %d nivåerna i en månad." % ACH_LISTS["lvmonth"]),
            "drivers7": ("Alla får köra", "Sätt en tid i tidslopp med var och en av de 7 förarna,<br>alla på samma bana och i samma klass."),
            "mix10": ("Väl mixat", "Kör klart utmaningar med %d olika Mix-mallar." % ACH_LISTS["mix10"])},
    "medals": ("Guld", "Silver", "Brons"),
    "volumes": ("Musikvolym", "Effektvolym"),
    "ch_r_medals": ("Guldmedalj", "Silvermedalj", "Bronsmedalj"),
    "ch_r_none": "Ingen medalj",
    "chars": ("Moorhuhn", "Lesshuhn", "Moorfrosch", "Pumpkin", "Snögubbe", "Kröt", "Hank"),
    "new_row": "Bättre förare", "karts_row": "Datorkartar",
    "items": "Föremål", "item_respawn": "Ny låda", "item_special": "Specialföremål",
    "item_respawn_info": "Hur snabbt kommer en föremålslåda tillbaka<br>när en kart har tagit den?<br>3 s: som i spelet.",
    "item_special_info": "Hur ofta är ett föremål ett specialföremål, tre gånger så starkt?"
                         "<br>Det är större, verkar längre eller når längre."
                         "<br>Gäller för alla kartar. Ditt lyser då i guld.",
    "peritem_row": "Per föremål",
    "items_all_infos": ("Hur stora är slemkula, svart hål, falsk låda och X-fält?"
                        "<br>Stora träffar också på längre håll.<br>100 %: som i spelet.",
                        "Hur länge stoppar en träff en kart? Gäller för målsökare,"
                        "<br>slemkula, svart hål, falsk låda och X-fält.<br>100 %: som i spelet.",
                        "Hur länge verkar blåljus, sköld och turboburk?"
                        "<br>100 %: som i spelet, 8 s, 15 s och 5 s."),
    "peritem_info": "Av: det som står nedanför gäller för alla föremål."
                    "<br>Annars: varje föremål har egna värden enligt den valda mallen."
                    "<br>Enter visar alla mallar.",
    "itml_title": "Mallar per föremål",
    "item_names": ("Målsökare", "Slemkula", "Blåljus", "Sköld", "Svart hål", "Falsk låda", "X-fält", "Turboburk"),
    "itemd_cols": ("Andel", "Special", "Storlek", "Tid", "Kraft", "Träff", "Räckvidd", "Liggtid", "Fart"),
    "range_to": " till ",
    "itemd_heads": ("Andel", "Special", "Styrkor"),
    "item_all": "Alla föremål",
    "itemd_str": ("som i spelet", "ändrade"),
    "itemd_mixed": "blandat",
    "itemd_line_none": "alla styrkor som i spelet",
    "itemd_line_end": "Enter eller klick: ändra styrkorna",
    "itemx_title": "Styrkor: %s",
    "itemd_place": "plats",
    "itemd_never": "Alltid",
    "itemd_info": ("Hur ofta får en kart det här föremålet? Andelarna vägs mot varandra,"
                   "<br>summan behöver inte bli 100. Med egna andelar beror föremålet"
                   "<br>inte längre på placeringen. Alla 0 (plats): som i spelet.",
                   "Hur ofta är det här ett specialföremål, tre gånger så starkt?"
                   "<br>I procent, för alla kartar.",
                   "Hur stort är föremålet: hur långt når träffen, hur stort ser det ut?"
                   "<br>100 %: som i spelet.",
                   "Hur länge verkar föremålen, i % av sin egen tid?"
                   "<br>100 %: som i spelet, blåljus 8 s, sköld 15 s, turboburk 5 s.",
                   "Hur hårt driver föremålet din kart framåt?<br>100 %: som i spelet.",
                   "Hur länge stoppar en träff karten?"
                   "<br>100 %: som i spelet, {} s, beroende på föremål och förare.",
                   "Hur långt flyger eller söker föremålet?<br>100 %: som i spelet.",
                   "Hur länge ligger föremålet kvar innan det försvinner?"
                   "<br>Alltid: tills en kart kör in i det, som i spelet.",
                   "Hur snabbt flyger målsökaren?"
                   "<br>100 %: som i spelet. Aldrig långsammare än kartarna."),
    "rocket_reach_info": "Hur långt flyger och söker målsökaren?"
                         "<br>Högre värde gör den också större, lägre mindre."
                         "<br>100 %: som i spelet.",
    "itemd_time_info": ("Hur länge verkar föremålet?<br>{} s: som i spelet.",
                        "Hur länge stoppar en träff karten? Sedan kör den vidare."
                        "<br>100 %: som i spelet, {} s, beroende på förare."
                        "<br>Högre värde: den står bränd längre.",
                        "Hur länge är en kart borta när den faller i det svarta hålet?"
                        "<br>100 %: som i spelet, {} s, beroende på förare.",
                        "Hur länge bromsar X-fältet en kart?<br>100 %: som i spelet, {} s."),
    "itml_names": {"ip_std": "Standard", "ip_equal": "Alla lika", "ip_attack": "Bara attack",
                   "ip_speed": "Bara fart", "ip_strong": "Starka föremål", "ip_weak": "Svaga föremål",
                   "ip_chaos": "Kaos", "ip_bigtraps": "Stora fällor", "ip_longstop": "Långt stopp",
                   "ip_shortstop": "Kort stopp", "ip_trapchaos": "Fällkaos",
                   "ip_lucky": "Lyckopåse", "ip_jackpot": "Jackpott", "ip_turbolotto": "Turbolotteri",
                   "ip_trapmix": "Fällmix",
                   "ip_rockets": "Raketregn", "ip_slime": "Slemkrig", "ip_holes": "Bara hål", "ip_smallbig": "Liten men tuff", "ip_triple": "Trepack"},
    "itml_info": {
        "changed": "Dina värden, inte sparade än.<br>Redigera, sedan Spara en kopia: en egen plats.",
        "own": "Din egen mall.<br>Redigera ändrar den och sparar automatiskt.",
        "ip_std": "Föremålen som i spelet: efter placering,<br>alla styrkor 100 %.",
        "ip_equal": "Alla föremål lika ofta,<br>oavsett placering.",
        "ip_attack": "Bara målsökare, slemkula, svart hål,<br>falsk låda och X-fält.",
        "ip_speed": "Bara blåljus och turboburk.",
        "ip_strong": "Alla styrkor 400 %, bara Träff 200 %,<br>föremålen efter placering.",
        "ip_weak": "Alla styrkor 25 %,<br>föremålen efter placering.",
        "ip_chaos": "Fler attackföremål, 3 gånger var, 30 % special (1 gång):<br>stora, snabba, långvariga, med korta träffar.",
        "ip_bigtraps": "Bara svart hål, falsk låda och X-fält,<br>fyra gånger så stora.",
        "ip_longstop": "Bara målsökare, slemkula, svart hål,<br>falsk låda och X-fält, träffar stoppar dubbelt så länge.",
        "ip_shortstop": "Bara målsökare, slemkula, svart hål,<br>falsk låda och X-fält, träffar stoppar hälften så länge.",
        "ip_trapchaos": "Svart hål, falsk låda och X-fält, 3 gånger, dubbelt<br>så stora, 70 % special (1 gång), korta träffar.",
        "ip_lucky": "50 % normala, 25 % hälften så starka (blå),<br>25 % dubbelt (guld), varje variant 1 till 5 gånger.",
        "ip_jackpot": "Föremålen som i spelet,<br>men vart tionde är fyra gånger så starkt (guld).",
        "ip_turbolotto": "Bara blåljus och turboburk i fyra varianter:<br>från hälften så starka (blå) till fyra gånger så starka (guld).",
        "ip_trapmix": "Bara svart hål, falsk låda och X-fält: normala,<br>små med långa träffar eller stora med korta.",
        "ip_rockets": "80 % målsökare, från små och kvicka (3 gånger)<br>till enorma och blixtsnabba, 20 % sköldar.",
        "ip_slime": "Bara slemkulor i fem varianter: från små och<br>snabba (5 gånger) till åtta gånger så stora (guld).",
        "ip_holes": "Bara svarta hål i fem storlekar, alla lika ofta:<br>50 (5 gånger), 100, 200 (3 gånger), 300 och 400 %.",
        "ip_smallbig": "Bara föremål som stoppar en kart: små (blå)<br>fyra gånger så länge, stora (guld) bara helt kort.",
        "ip_triple": "Föremålen som i spelet,<br>men du kan använda varje tre gånger."},
    "itml_heads": ("Egna", "Andelar", "Styrka", "Fällor"),
    "vars_head": "Varianter", "vars_line_end": "Enter eller klick: ändra varianterna",
    "vars_title": "Varianter: %s", "vars_normal": "Normal", "vars_special": "Special", "vars_n": "Variant %d",
    "vars_del": "Ta bort", "vars_new": "Ny variant", "chg_vars": "%d varianter",
    "vars_look": "Symbol", "vars_num": "Antal",
    "vname_info": "Enter eller klick: ett eget namn för den här varianten,<br>upp till %d tecken.",
    "vname_title": "Byt namn på variant", "vname_prompt": "Nytt namn, upp till %d tecken:<br>(lämna tomt för: %%s)",
    "vars_info_share": "Hur ofta blir föremålet den här varianten? Andelarna vägs mot varandra,"
                       "<br>summan behöver inte bli 100. Bredvid står procenten.<br>Alla 0: alltid %s.",
    "vars_info_num": "Hur många gånger kan du använda föremålet? Varje tryck tar ett,"
                     "<br>symbolen i loppet räknar ned. En ny låda ersätter resten.",
    "vars_info_look": "Symbol: %s<br>Så ser du i loppet att du har den här varianten.",
    "vars_info_del": "Tar bort den här varianten.",
    "vars_info_new": "En variant till med andelen %d, annars som den sista.<br>Det går att ha fem.",
    "vars_colors": ("ingen färg", "blå", "guld"), "vars_sizes": ("liten", "normal storlek", "stor"), "vars_look_std": "som i spelet",
    "routes_row": "Genvägar", "routes_value": "genvägar",
    "routes": ("Bara du", "Även motståndare"),
    "routes_info": "Vem tar genvägar?<br>Bara du: som i spelet."
                   "<br>Även motståndare: de sista varven mer sällan i täten.",
    "startpos_row": "Startplats", "startpos": ("efter ställning", "längst bak"),
    "startpos_info": "Var startar du i ett mästerskap?<br>Efter ställning: som i spelet."
                     "<br>Längst bak: från sista plats i varje lopp.",
    "karts_info": "Hur många datorkartar kör mot dig?<br>6 (5 med två spelare): som i spelet. Fler: kopior är med (Hank 2 ...)."
                  "<br>Slump: 1 till 49, nytt antal i varje mästerskap.",
    "new_info": "Hur många av de sex förarna kör den inlärda linjen?"
                "<br>De bromsar före kurvor och kör mer sällan av banan.<br>0: som i spelet. Kopior också: Hank 2 kör som Hank.",
    "size_all_value": "storlek %d %%",
    "size_all_info": "Gäller för alla kartar, även din, i lopp mot datorkartar.<br>Stora kartar är tyngre, små är lättare.",
    "perchar_row": "Per förare",
    "perchar_info": "Av: Tempo, Bättre förare och Storlek nedan gäller för alla."
                    "<br>Annars: varje förare har egna värden enligt den valda mallen."
                    "<br>Enter visar alla mallar.",
    "cp_equal": "Lika snabba", "cp_rival": "Rival", "cp_reverse": "Omvänt", "cp_pros": "Proffs",
    "cp_giants": "Jättar", "cp_dwarfs": "Dvärgar", "cp_david": "David och Goljat",
    "cp_snowmen": "Snögubbar", "cp_chaos": "Kaos", "cp_std": "Standard",
    "cp_goliath": "Goliat", "cp_bullies": "Knuffare", "cp_half": "Halvt om halvt", "cp_hens": "Hönsduell", "cp_mouse": "Mus och elefant",
    "figl_heads": ("Egna", "Tempo", "Storlek", "Förare"),
    "figl_info": {
        "changed": "Dina värden, inte sparade än.<br>Redigera, sedan Spara en kopia: en egen plats.",
        "own": "Din egen mall.<br>Redigera ändrar den och sparar automatiskt.",
        "cp_std": "Motståndarna som i spelet:<br>klassens tempo, storlek 100 %.",
        "cp_equal": "Alla förare med den snabbastes toppfart,<br>i varje klass och trimning.",
        "cp_rival": "Snögubbe kör med 200 %,<br>de andra i spelets tempo.",
        "cp_reverse": "De långsamma snabbt, de snabba långsamt:<br>tempo 50 till 200 %.",
        "cp_pros": "Alla förare med 150 % och förbättrade.<br>För prestationen Proffs.",
        "cp_giants": "Datorkartar i storlek 400 %,<br>din kart som vanligt.",
        "cp_dwarfs": "Datorkartar i storlek 25 %,<br>din kart som vanligt.",
        "cp_david": "Datorkartar i storlek 200 %%,<br>din kart 50 %%. För prestationen"
                    "<br>David och Goljat med minst %d datorkartar." % DAVID_MIN,
        "cp_snowmen": "Bara Snögubbe är på:<br>alla datorkartar är snögubbar.",
        "cp_chaos": "Varje förare med egen storlek<br>och eget tempo.",
        "cp_goliath": "Din kart i storlek 200 %,<br>datorkartarna bara 50 %.",
        "cp_bullies": "Datorkartar i storlek 50 %, men med styrka 200 %.<br>Din kart har normal storlek och bara styrka 50 %.",
        "cp_half": "Moorhuhn, Moorfrosch, Snögubbe och Hank:<br>förbättrade, tempo och storlek 120 %. De andra som i spelet.",
        "cp_hens": "Bara Moorhuhn och Lesshuhn är på:<br>alla datorkartar är höns.",
        "cp_mouse": "De snabba små, de långsamma stora:<br>tempo som i Omvänt, storlek 50 till 200 %."},
    "chars_title": "Mallar per förare", "chars_heads": ("Tempo", "Bättre"),
    "yesno": ("Nej", "Ja"),
    "char_tempo_info": "Hur snabb är den här föraren? Som Tempo under Motståndare.<br>Gäller när Per förare är på.",
    "char_smart_info": "Kör den här föraren den inlärda linjen?<br>Gäller när Per förare är på.",
    "chars_head_on": "På",
    "char_on_info": "Är den här föraren med som datorkart? Även din egen.<br>Minst en förare är alltid på."
                    "<br>Gäller när Per förare är på.",
    "chars_head_size": "Storlek", "size_du_name": "Du",
    "chars_head_str": "Styrka", "char_str_same": "som storlek",
    "char_str_info": "Vikt vid krockar. 100 %: som föraren i originalspelet.<br>En stark kart knuffar undan andra"
                     " och kör lika fort som förut.<br>Som storlek: en dubbelt så stor kart är dubbelt så stark.",
    "str_du_info": "Din karts vikt vid krockar (två spelare: båda kartarna).<br>"
                   "100 %: som din förare i originalspelet. Tempot är detsamma.<br>Som storlek: en dubbelt så stor kart är dubbelt så stark.",
    "char_size_info": "Storleken på den här förarens kart i procent.<br>"
                      "Gäller med Per förare i lopp mot datorkartar.",
    "size_du_info": "Storleken på din kart i procent (två spelare: båda kartarna).<br>"
                    "Gäller med Per förare i lopp mot datorkartar.",
    "opp_info": "Standard: upp till 150 cc 0 %, 200 cc 50 %, från 250 cc 100 %"
                "<br>0 %: bromsade som i spelet, 100 %: full gas som du"
                "<br>över 100 %: mer motorkraft än du, under 0 %: långsammare",
    "info": ("Utväxlingens längd, som faktorn för en klass:<br>längre: högre toppfart."
             "<br>150 cc: 1.30, 200 cc: 1.47, 250 cc: 1.55",
             "Motorns kraft, och hur mycket av den däcken<br>får ner i vägen."
             "<br>150 cc: 100 %, 200 cc: 150 %, 250 cc: 200 %",
             "Däckens grepp, i sidled och i körriktningen.<br>Lite grepp: hjulen spinner,"
             "<br>karten sladdar. 100 %: förarens värde",
             "Kartens massa. Lätt: snabb start, men<br>lägre toppfart."
             "<br>100 %: förarens värde",
             "Bromskraft.<br>100 %: förarens värde",
             "Största styrvinkel.<br>100 %: förarens värde",
             "Trycker karten mot vägen när farten ökar:<br>mer grepp i kurvor,"
             " lägre toppfart.<br>100 %: förarens värde",
             "Tyngdkraften i hela loppet: alla kartar<br>och lösa föremål."
             "<br>100 %: som i spelet. Låg: långa hopp"),
}
GAME = {
    100: "Varv %d/3", 101: "Plats %d", 102: "Tid", 103: "Varv", 104: "Bästa tid", 110: "Fel håll!",
    120: "GO", 121: "1", 122: "2", 123: "3",
    130: "Paus", 135: "Fortsätt köra", 136: "Starta om", 137: "Avsluta loppet",
    147: "Du vann!!!",
    200: "Huvudmeny", 201: "Tävlingsläge", 202: "Rekord", 203: "Inställningar", 204: "Medverkande", 205: "Avsluta",
    210: "Inställningar", 217: "Tillbaka",
    230: "Vill du avsluta spelet?", 231: "Ja, avsluta", 232: "Nej, spela vidare",
    280: "Tävlingsläge", 281: "En spelare", 282: "Tidslopp", 283: "Mästerskap", 284: "Två spelare", 286: "Mästerskap",
    287: "Tillbaka", 290: "Upplösning", 291: "Tillbaka",
    300: "Välj förare", 301: "Spelare 1", 302: "Spelare 2", 303: "OK", 304: "Tillbaka",
    310: "Moorhuhn", 311: "Lesshuhn", 312: "Moorfrosch", 313: "Pumpkin", 314: "Snögubbe", 315: "Kröt", 316: "Hank",
    320: "Välj bana", 321: "Bästa tider", 322: "Starta loppet", 323: "Tillbaka",
    330: "Motorklass", 331: "Välj motorklass", 332: "50 cc", 333: "100 cc", 334: "150 cc",
    340: "EXEMPEL", 341: "Tillbaka", 350: "Välj mästerskap", 353: "Starta mästerskapet", 354: "Tillbaka",
    400: "Moorhuhn X", 402: "Ön", 403: "Egypten", 404: "Fabriken", 405: "Gruvan", 406: "Borgen", 407: "Träsket",
    480: "Eget val", 481: "Slump", 482: "Mästerskap 1", 483: "Mästerskap 2",
    358: "Spelare 1", 359: "Spelare 2", 360: "Resultat", 361: "Varv 1: %s", 362: "Varv 2: %s", 363: "Varv 3: %s",
    364: "Totalt: %s", 367: "Nästa", 368: "Vinnare",
    370: "Rekord", 371: "Spelare", 372: "Totalt", 373: "Förare", 374: "Fantomkart", 375: "NY", 376: "Kör loppet igen",
    378: "Huvudmeny", 379: "Bästa varv", 380: "Plats", 382: "FANTOMKART", 383: "NY",
    390: "Banans resultat", 391: "Kör loppet igen", 392: "Nästa", 394: "Bästa varv",
    500: "Ställning", 501: "Slutställning", 502: "Nästa bana", 503: "Huvudmeny", 504: "Nästa",
    510: "Nytt rekord", 511: "Du har satt ett nytt rekord!<br>Vad heter du?",
    512: "Nytt rekord för spelare 1!<br>Vad heter du?", 513: "Nytt rekord för spelare 2!<br>Vad heter du?", 514: "Nästa",
    520: "Rekord", 521: "Välj rekordlista", 522: "Tidslopp", 523: "Mästerskap", 524: "Tillbaka",
    530: "Rekord<br>Tidslopp", 531: "Ladda fantomkart", 532: "Tillbaka", 533: "Poäng", 534: "Rekord<br>Mästerskap",
    569: "Nästa",
    570: "Ingen här kör lika bra som du!", 571: "Riktigt starkt kört!", 572: "Toppen!", 573: "Det var hyfsat!",
    574: "Du kan bättre!", 575: "Somnade du på vägen?", 576: "Vi pratar inte om det...",
}
ROLES = ("Utgivare", "Spelidé", "Koncept", "Projektledning", "Ljud", "Kvalitetssäkring", "Onlineprogrammering", "Webbdesign",
         "Omslag", "Manual", "Sättning", "Utveckling", "Programmering", "Bangrafik", "Figurer och bangrafik",
         "Figuranimation", "Spel och banor", "Banor", "Projektadministration", "Betatest", "Vid ratten")
END = "Tack för att du spelade!"
