"""French (français). The rules of these files: __init__.py."""
from ..consts import *

TEXTS = {
    "language": ("Langue", "Français"),
    "phys": "Physique 60 FPS", "off": "Non", "on": "Oui", "tuning": "Tuning",
    "unlock_all": "Tout débloquer",
    "v11": "Données V1.1", "v11_builtin": "Oui (du jeu)", "restart": "(redémarrer)", "res": "Résolution", "res_button": "Choisir",
    "upd": "Mises à jour", "upd_button": "Mise à jour %s disponible", "groups": ("Son et image", "Jeu"),
    "opt_volumes": ("Musique", "Effets"), "quality": "Qualité", "qualities": ("Basse", "Moyenne", "Haute"),
    "rows": ("Transmission", "Puissance", "Adhérence", "Poids", "Freins", "Direction", "Appui", "Gravité"),
    "limit": ("À la limite : extrême, mais pilotable", "À l'extrême limite : à peine pilotable"),
    "points": "difficulté %d, risque %d", "points_low": "Difficulté %%d (à la limite dès %d), risque %%d",
    "points_over": "Difficulté %%d, risque %%d : trop risqué (pilotable jusqu'à %d)",
    "next": "Suite", "back": "Retour",
    "kart": "Kart", "world": "Monde", "preset": "Modèle",
    "presets": ("50 cc", "100 cc", "150 cc", "200 cc", "250 cc", "Fusée", "Formule 1", "Rallye", "Verglas", "Sans freins", "Poids lourd",
                "Poids plume", "Ultraléger", "300 cc", "Escargot", "Folie", "Sur la Lune", "Fusée lunaire", "Jupiter", "Énergie maximale"),
    "unsaved": "Non enregistré", "own_default": "Perso",
    "pick_heads": ("Perso", "Rapides", "Différents", "Classes"),
    "pick_changed": "Modifié", "edit": "Modifier",
    "erw_values": ("Allure %d %%", "améliorés %d", "karts %s", "tout au fond", "Spécial %d %%", "Délai caisses %s"),
    "all_presets": "Tous les modèles", "erw": "Avancé", "erw_random": "Aléatoire", "erw_std": "Par défaut",
    "erw_hint": "Entrée : Modifier", "shot": ("F12 : Capture d'écran", "Capture enregistrée", "Capture non enregistrée"), "hot_r": "R : Aléatoire", "hot_std": "Suppr : Par défaut", "hot_preset": "Suppr : comme le modèle", "hot_saved": "Suppr : comme enregistré",
    "chg_more": "+ %d autres", "chg_all": "Tous", "chg_du": "Ton kart", "chg_changed": "%s (modifié)",
    "chg_only": ("Seulement %s", "Sans %s", "pièges", "Tous les pilotes", "Tous les objets"),
    "reset_vals": ("par défaut", "aussitôt"), "reset_rows": ("Eau / ravin", "Bord du circuit", "Touche reset"),
    "reset_short": ("eau %s", "bord %s", "touche %s"),
    "opp_tab": "Combien de karts courent contre toi, d'où pars-tu, et quelle est l'allure des adversaires ?",
    "items_tab": "Au bout de combien de temps une caisse revient-elle, et quelle est la force des objets ?",
    "reset_tab": "Combien de tours compte une course,<br>et combien de temps un kart attend-il avant de revenir en piste ?",
    "tv": "Variantes de circuits", "tv_values": ("Original", "À l'envers", "En miroir", "À l'envers + miroir"), "tv_height": "Hauteur %d %%",
    "tv_gone": "Fichier absent", "tv_info": "Les circuits d'un championnat.<br>Tes circuits de l'éditeur (.txt) vont dans le<br>dossier data/tracks et apparaissent aussi ici.", "tv_short": "variantes : %d",
    "grav_info": "Gravité dans toutes les courses du championnat.<br>Par défaut : comme dans le jeu, en classe tuning la valeur du modèle.", "grav_short": "gravité %d %%",
    "lap_times": ("Tour", "Total"), "laps": "Tours", "laps_short": "tours %d",
    "laps_info": "Combien de tours compte une course de championnat ?<br>3 : comme dans le jeu.",
    "reset_infos": ("Combien de temps attend un kart tombé à l'eau"
                    "<br>ou dans le vide avant de revenir en piste ?<br>Par défaut : comme dans le jeu, 1.1 à 1.4 s selon le pilote.",
                    "Combien de temps attend un kart qui touche le bord"
                    "<br>du circuit avant de revenir en piste ?<br>Aussitôt : comme dans le jeu.",
                    "Combien de temps attend ton kart quand tu le remets"
                    "<br>toi-même en piste ?<br>Aussitôt : comme dans le jeu."),
    "chg_chars": ("allure %d %%", "amélioré", "taille %d %%", "force %d %%"),
    "chg_more_texts": ("allure par défaut", "non amélioré", "force selon taille", "même fréquence", "selon la place"),
    "erw_conf": ("Choisir au hasard ?", "Valeurs par défaut ?"),
    "erw_conf_info": "Tes valeurs modifiées ne sont enregistrées dans aucun modèle<br>et seront perdues.",
    "edit_title": "%s", "edit_changed": " (modifié)",
    "tour": (
        ("Nouveau : Avancé", "La page *Choix du championnat* a maintenant le bouton"
         "<br>*Avancé*. Sous *Adversaires*, tu y règles deux choses :"
         "<br><br>*Allure* : à quelle vitesse roulent les karts de l'ordinateur"
         "<br>*Pilotes améliorés* : combien ont une meilleure trajectoire"
         "<br><br>Gagne avec une *Allure* plus rapide que par défaut ou avec"
         "<br>des *Pilotes améliorés*. La suite s'ouvrira alors."),
        ("Nouveau : plus de karts", "Sous *Avancé*, *Adversaires*, il y a trois nouvelles lignes :"
         "<br><br>*Karts ordinateur* : jusqu'à 49 adversaires par course"
         "<br>*Place de départ* : pars tout au fond en championnat"
         "<br>*Raccourcis* : les karts de l'ordinateur en prennent aussi"
         "<br><br>Gagne un championnat en modifiant l'une d'elles.<br>Ensuite, chaque pilote aura ses propres valeurs."),
        ("Nouveau : Par pilote", "Sous *Avancé*, *Adversaires*, il y a maintenant *Par pilote* :"
         "<br>chaque pilote a ainsi sa propre allure et sa propre taille."
         "<br><br>Active-le et choisis un modèle sous *Pilotes*."
         "<br>*Même allure* est déjà choisi : tous roulent à la même vitesse."
         "<br><br>L'onglet *Piste* est nouveau aussi : le nombre de tours,<br>et le temps d'attente d'un kart avant son retour en piste."
         "<br><br>Gagne un championnat avec l'un de ces modèles.<br>Ensuite, ce sera le tour des objets."),
        ("Nouveau : Objets", "*Avancé* a maintenant l'onglet *Objets* :"
         "<br><br>*Délai caisses* : au bout de combien de temps elles reviennent"
         "<br>*Objets spéciaux* : la fréquence des objets bien plus forts"
         "<br><br>Sous *Pilotes*, *Modifier* ouvre toutes les valeurs,"
         "<br>et tu peux enregistrer tes propres modèles."
         "<br><br>Gagne un championnat avec des objets modifiés."),
        ("Nouveau : Par objet", "Sous *Avancé*, *Objets*, il y a maintenant *Par objet* :"
         "<br>chaque objet a ainsi sa propre part et sa propre force."
         "<br>Active-le. *Tous égaux* est déjà choisi."
         "<br><br>Gagne un championnat avec un modèle de<br>*Par objet* (pas *Standard*)."),
        ("Nouveau : modifier les objets", "Sous *Avancé*, *Objets*, *Modifier* ouvre maintenant"
         "<br>toutes les valeurs, et tu peux enregistrer tes modèles."
         "<br><br>Avec *Par objet* sur Non, *Taille*, *Impact* et *Durée*<br>valent pour tous les objets."
         "<br><br>Gagne un championnat avec tes propres valeurs<br>pour *Par objet*. Chaque objet aura alors des variantes."),
        ("Nouveau : Tuning", "La *classe Tuning* est la sixième classe. Tu y trouves"
         "<br>des karts et des mondes qui n'existent pas dans le jeu."
         "<br><br>Tu commences avec cinq modèles. *300 cc* est déjà"
         "<br>choisi, tu peux donc partir tout de suite."
         "<br><br>Gagne un championnat dans cette classe.<br>Tous les modèles s'ouvriront alors."),
        ("Tuning : tout est ouvert", "*Modifier* montre maintenant les huit valeurs : aussi adhérence,"
         "<br>poids, freins, direction, appui et gravité."
         "<br><br>Un kart te plaît ? *Copier* en fait ton propre modèle."
         "<br>Tu as de la place pour huit."
         "<br><br>Essaie une *Gravité* sous 50 % : les sauts sont très longs."
         "<br>La ligne *À la limite* te dit si c'est encore pilotable."),
        ("Ton premier succès", "Tu as obtenu ton premier succès."
         "<br><br>Tous les succès et tes statistiques sont sous"
         "<br>*Records*, *Statistiques*."),
        ("Ton premier record", "Tu as établi un record en contre-la-montre."
         "<br><br>Cette course est maintenant ton fantôme : au prochain"
         "<br>contre-la-montre sur ce circuit, il court contre toi."
         "<br><br>Si tu le bats, tu courras contre le nouveau."),
        ("Tuning : tous les modèles", "La page *Tuning* montre maintenant tous les modèles."
         "<br><br>*Modifier* est nouveau aussi. Tu y changes deux valeurs"
         "<br>du modèle que tu as choisi :"
         "<br>*Transmission* : la vitesse maximale du kart"
         "<br>*Puissance* : la force de son accélération"
         "<br><br>Essaie : prends *300 cc* et augmente les deux."
         "<br><br>Gagne un championnat avec des valeurs modifiées.<br>Les six autres s'ouvriront alors."),
        ("Nouveau : Variantes", "Chaque objet peut maintenant avoir jusqu'à cinq *variantes* :"
         "<br>petites et inoffensives, énormes et rares, comme tu veux."
         "<br>Le hasard décide laquelle un kart reçoit."
         "<br><br>*Normal* et *Spécial* existent déjà. Pour les objets,"
         "<br>ouvre *Modifier* et choisis un objet sous *Variantes*."
         "<br><br>L'*icône* te montre en course"
         "<br>quelle variante tu as. Amuse-toi bien !"),
     ("Nouveau : Défis", "Le *Mode de course* a maintenant *Défi* :"
         "<br>de courts tronçons contre la montre, avec médailles."
         "<br>"
         "<br>*Niveaux* : 48 épreuves. Le bronze ouvre le niveau suivant."
         "<br>"
         "<br>*2 joueurs* : vous roulez sur le même tronçon l'un après"
         "<br>l'autre, le plus rapide gagne le point."
         "<br>"
         "<br>En avançant dans les niveaux,"
         "<br>tu ouvres de nouveaux types de défis.")),
    "tour_goals": ("Gagne un championnat, puis tu pourras régler les adversaires.",
                   "Prochain but : gagne avec plus d'Allure ou des Pilotes améliorés.",
                   "Prochain but : modifie Karts, Place de départ ou Raccourcis et gagne.",
                   "Prochain but : gagne avec Par pilote et un modèle.",
                   "Prochain but : change un réglage des objets et gagne.",
                   "Prochain but : gagne avec Par objet et un modèle.",
                   "Prochain but : gagne avec un modèle de tuning pour ouvrir tous les autres.",
                   "Prochain but : modifie Transmission ou Puissance et gagne.",
                   "Prochain but : gagne avec tes propres valeurs pour Par objet."),
    "tour_pick": ("Plus rapide que toutes les classes du jeu, mais facile à piloter.",
                  "Extrêmement rapide, très adhérent. Réservé aux bons réflexes !",
                  "Presque aucune adhérence : le kart glisse à chaque virage.",
                  "Peu de gravité : chaque bosse devient un long saut.",
                  "Lent et tranquille, pour admirer les circuits."),
    "edit_buttons": ("Enregistrer", "Renommer", "Supprimer", "Rétablir", "Retour"), "edit_copy": "Copier",
    "ph_transfer": "Transférer le fantôme", "hs_views": ("Classement", "Par pilote"), "hs_driver": "Pilote",
    "edit_full": "Les 8 places sont prises : supprime d'abord un de tes modèles.",
    "kart_place": "Position %d !",
    "finish_place": "Position %d !",
    "slot": "Place", "empty": "(vide)",
    "delete": "Supprimer", "rename_title": "Renommer le modèle",
    "rename_prompt": "Nouveau nom pour la place %d :<br>(laisse vide pour le nom par défaut)",
    "name_taken": "Ce nom existe déjà :",
    "hint": "Avant de pouvoir choisir une classe supérieure,"
            "<br>tu dois d'abord gagner les deux championnats !",
    "unlock": "Tu as débloqué le %s championnat<br>de la classe %scc !",
    "first": "premier", "second": "deuxième",
    "winter": "Hiver", "class_unlocked": "Tu as débloqué la classe %s cc !",
    "tuning_unlocked": "Tu as débloqué la classe Tuning !",
    "ach_hidden": ("?", "Un succès caché. Il apparaîtra<br>dès que tu pourras l'obtenir."),
    "erw_last": ("Aucun réglage personnel", "Compte comme par défaut dans les records"),
    "hs_tune": "Tuning : %s", "hs_tune_other": "autres valeurs", "ch_custom": "%s : réglages perso",
    "res_custom": "%s, réglages perso", "res_custom2": "%s<br>réglages perso",
    "opp": "Adversaires", "resets": "Piste", "opp_row": "Allure", "std": "par défaut", "random": "Aléatoire", "class": "Classe",
    "top": "Vitesse max. :", "top_about": "env. %d km/h", "top_two": "env. %d / %d km/h",
    "ch_left": "Encore %d m",
    "lv_tab": "Niveaux", "lv_month": "Mois %d/%d", "lv_month_before": "Mois dernier %d/%d", "lv_pager": "%d-%d sur %d", "lv_pager_levels": "%d.1-%d.8 (%d sur %d)",
    "wk_this": "Cette semaine", "wk_last": "Semaine dernière", "wk_date": "%s %%02d/%%02d", "wk_days": ("Lu", "Ma", "Me", "Je", "Ve", "Sa", "Di"),
    "wk_of": "%d sur 7", "wk_over": "Terminé",
    # the challenges open step by step: per part what opens it, that it is new, the line at the medal
    "chu_off": "Gagne d'abord le championnat 2 en 150 cc", "chu_why": "%s : d'abord le bronze au niveau %d.8",
    "chu_new": ("Nouveau : Du jour, un tronçon par jour", "Nouveau : Enregistrer des tronçons", "Nouveau : Hasard, toujours différent", "Nouveau : Saisir un code", "Nouveau : Mois et mois dernier"),
    "chu_won": "Nouvelle médaille : niveau %%d.%%d et %s ouverts", "chu_won_what": ("Du jour", "Enregistrer", "Hasard", "le code", "Mois"),
    "lv_locked": "Bloqué", "lv_why": "Bloqué : gagne d'abord le bronze au niveau %d.%d",
    "lv_name": "Niveau %d.%d", "lv_name_month": "Mois %d/%d, niveau %d.%d", "ch_next": "Niveau suivant", "ch_next_day": "Jour suivant",
    "mode_players": ("1 joueur", "2 joueurs"), "tp_player": "Joueur %d", "tp_starts": "Le joueur %d commence", "tp_next": "Au tour du joueur %d",
    "tp_wins": "Le joueur %d gagne la manche",
    "tp_tie": "Égalité : pas de point", "tp_nobody": "Pas de temps, pas de point", "tp_none": "pas de temps",
    "tp_rules": "%d:%02d minutes d'affilée chacun, le meilleur temps compte",
    "tp_new": "Autre tronçon", "tp_giveup": "Abandonner", "tp_reset": "Remettre à zéro",
    "tp_conf": ("Remettre les points à zéro ?", "Le score revient à 0 : 0.<br>Le joueur 1 commence la prochaine manche."), "tp_end": "Terminer",
    "tp_hud": ("%d:%02d", "<scale 0.65>Temps écoulé</scale>"), "trap_hud": "Pièges", "race_again": "Refaire la course",
    "tp_r": ("Temps restant %d:%02d", "Le temps est écoulé", "Il manque %d.%02d s"), "tp_r_tie": ("Égalité, va plus vite !", "Égalité"), "tp_fin": ("Gagné", "Perdu"), "tp_ask": "Choisis un des trois modèles",
    "tp_sum": ("Tous les modèles, %s", "Trois propositions, mix %%d %%%%, %s"), "tp_sum_traps": ("sans pièges", "avec pièges"), "traps_set": ("%d piège posé", "%d pièges posés"),
    "tr_title": "Règles", "tr_fixed": "Modifiable avant la prochaine manche",
    "trap_row": "Pièges :", "tp_p_head": "Joueur %d, temps restant %d:%02d",
    "ch_mode": "Défi", "ch_return": "Défis", "values_none": "Valeurs par défaut", "duel": "Duel", "ch_random": "Hasard", "ch_daily": "Du jour",
    "ch_draw": "Circuit : %s, %d m depuis %d %%",
    "ch_best": "Ton meilleur temps du jour : %s", "ch_best_none": "Pas encore de temps aujourd'hui",
    "ch_p_daily": "Défi du jour", "ch_p_random": "Défi au hasard :",
    "ch_p_date": "%02d/%02d/%d", "ch_l_date": "%02d/%02d/%02d", "ch_p_best": "Meilleur temps :", "ch_p_best_none": "pas encore de temps",
    "ch_r_new": "Nouveau meilleur temps", "ch_r_won": ("Nouvelle médaille", "Nouvelle médaille, niveau %d.%d débloqué"), "ch_r_lack": ("Il manque %d.%02d s pour l'or", "Il manque %d.%02d s pour l'argent", "Il manque %d.%02d s pour le bronze"),
    "ch_save": "Enregistrer", "ch_saved": "Enregistré", "ch_list": "Enregistrés",
    "conf": ("Supprimer le défi ?", "Supprimer le modèle ?"),
    "conf_delete": "Oui, supprimer", "conf_overwrite": "Oui, remplacer", "conf_cancel": "Annuler",
    "conf_reset": ("Effacer les statistiques ?", "Effacer les succès ?"), "conf_reset_yes": "Oui, effacer",
    "conf_reset_info": ("Tous les chiffres des statistiques reviennent à zéro.<br>Tes succès restent.",
                        "Tous les succès et leur progression reviennent à zéro.<br>Tes statistiques restent."),
    "st_reset": "Effacer les statistiques", "ach_reset": "Effacer les succès",
    "chl_title": "Enregistrés", "chl_name": "Enregistré %d", "chl_no": "No %d", "conf_chl_all": "Les %d modèles seront supprimés, avec leurs temps.",
    "chl_empty": "Aucun défi enregistré",
    "chl_seed": "Saisir un code", "chl_seed_title": "Saisir un code",
    "chl_seed_prompt": "Tape le code d'un défi :", "chl_count": "%d sur %d",
    "chl_seed_bad": "Code incorrect (6 chiffres, premier : 1 à 8) :",
    "ch_best_any": "Ton meilleur temps : %s", "ch_best_any_none": "Pas encore de temps",
    "ch_seed": "Code %u %03u", "ch_preset": "Modèle :", "ch_driver": "Pilote :", "ch_choice": "Choix :", "ch_choices": ("Tous les modèles", "Trois propositions"),
    "ch_mix": "Mix %d", "ch_chance": "Chance de mix :", "ch_known_none": "pas encore de temps",
    "rs": ("Vitesse max. :", "Moyenne :", "Accidents :", "Bonus :", "%d utilisés, %d au but, touché %d fois"),
    "st_popup": "Succès :", "st_button": "Statistiques", "st_title": "Statistiques", "ach_title": "Succès",
    "st_ach": "Succès : %d sur %d", "st_none": "aucune",
    "st_names": (("Temps de course", "Distance parcourue", "Vitesse maximale", "Meilleure moyenne", "Courses", "Victoires"),
                 ("Place moyenne", "Championnats", "Nouveaux records", "Défis"),
                 ("Jours d'affilée", "Bonus", "Touché par un bonus", "Accidents")),
    "st_l1": "%d h %02d min<br>%d km<br>%d km/h<br>%d km/h (%s)<br>%d, dont %d contre l'ordinateur<br>%d",
    "st_l2": "%d.%d<br>%d<br>%d en contre-la-montre<br>%d : {gold}, {silver}, {bronze}, sans médaille %d",
    "st_l3": "%d jours, record %d jours<br>%d utilisés, %d au but<br>%d fois<br>%d",
    "ach_done": "Obtenu !", "ach_prog": "Progression : %d sur %d", "ach_presets": "Gagne une course avec chacun de ces %d modèles : %s.",
    "ach": {"m50": ("Champion 50 cc", "Gagne un championnat en 50 cc."),
            "m100": ("Champion 100 cc", "Gagne un championnat en 100 cc."),
            "m150": ("Champion 150 cc", "Gagne un championnat en 150 cc."),
            "m200": ("Champion 200 cc", "Gagne un championnat en 200 cc."),
            "m250": ("Champion 250 cc", "Gagne un championnat en 250 cc."),
            "mtune": ("Champion du tuning", "Gagne un championnat dans la classe Tuning."),
            "grand": ("Grand champion", "Gagne tous les championnats dans toutes les classes."),
            "kmh250": ("250 km/h", "Roule à 250 km/h en 250 cc."),
            "kmh500": ("500 km/h", "Roule à 500 km/h avant d'utiliser une canette turbo dans la même course."),
            "km100": ("100 km", "Parcours 100 km au total."),
            "km1000": ("1000 km", "Parcours 1000 km au total."),
            "gold": ("De l'or !", "Gagne une médaille d'or dans un défi."),
            "dgold10": ("Jours en or", "Gagne l'or au défi du jour pendant 10 jours."),
            "week": ("Une semaine", "Relève chaque défi du jour d'une semaine, du lundi au dimanche, le jour même."),
            "records10": ("Chasseur de fantômes", "Bats 10 fois ton propre fantôme en contre-la-montre."),
            "rival200": ("Face à face", "Gagne une course contre un seul kart de l'ordinateur, Allure 200 %, amélioré."),
            "used100": ("Pro des bonus", "Utilise 100 bonus."),
            "noitems": ("Sans aide", "Gagne une course sans ramasser de bonus."),
            "f1": ("Formule 1", "Gagne une course dans la classe Tuning avec le modèle Formule 1."),
            "presets": ("Tous les modèles", "Gagne une course avec chacun des %d modèles à partir de Fusée." % len(PRESETS_OWN)),
            "ch50": ("Amateur de défis", "Termine 50 défis."),
            "perfect": ("Course parfaite", "Gagne une course de 150 cc à 250 cc sans accident et sans être touché."),
            "allhit": ("Pas de jaloux", "Touche tous les autres karts avec un bonus en une seule course."),
            "lapshit": ("Ennemi juré", "Touche le même kart à chaque tour d'une course d'au moins trois tours."),
            "escape": ("Échappé", "Laisse un missile guidé qui te vise exploser à %d m de toi au plus,"
                       " sans bouclier, gyrophare ni retour en piste." % PU_ESCAPE_M),
            "sniper": ("Tireur d'élite", "Touche un kart avec une boule de glu qui a volé au moins %d m." % PU_SNIPER_M),
            "xfield": ("Rétroviseur", "Touche le kart juste derrière toi avec le champ X."),
            "fake": ("Leurre", "Pose une fausse caisse à côté d'une vraie et touche un kart avec."),
            "hole": ("Dans le mille", "Lance un trou noir juste devant le kart qui te précède."),
            "shield": ("Ricochet", "Fais rebondir un missile guidé sur ton bouclier."),
            "hits500": ("Maître des bonus", "Touche %d fois un kart avec un bonus." % HITS_N),
            "boxes": ("Collectionneur", "Ramasse toutes les caisses à chaque tour d'une course. Une par rangée suffit."),
            "comeback": ("Remontée", "Gagne une course d'au moins deux tours où tu étais dernier au début du dernier tour."),
            "ram": ("Place !", "Percute un kart avec le gyrophare pour qu'il ait un accident ou quitte le circuit."),
            "crashes15": ("Increvable", "Gagne une course de 150 cc à 250 cc malgré au moins %d accidents." % CRASHES_N),
            "photo": ("Final turbo", "Double pour gagner dans les %d dernières secondes d'une course,"
                      " avec une canette turbo active." % PHOTO_S),
            "hundred49": ("Cent contre %d" % ACH_OPP, "Marque %d points en championnat 250 cc contre %d"
                          " karts de l'ordinateur,<br>sans autre réglage personnel." % (HUNDRED_POINTS, ACH_OPP)),
            "pros": ("Pros", "Gagne une course en 250 cc contre %d karts de l'ordinateur<br>avec le modèle Pros de Par pilote." % ACH_OPP),
            "david": ("David et Goliath", "Gagne une course de championnat en taille %d %% contre au moins %d karts"
                      " de l'ordinateur, tous en taille %d %%." % (DAVID_DU, DAVID_MIN, DAVID_OPP)),
            "lvall": ("Tous les niveaux", "Gagne une médaille dans chacun des %d niveaux." % ACH_LISTS["lvall"]),
            "lv48": ("Collectionneur d'or", "Gagne l'or dans chacun des %d niveaux." % ACH_LISTS["lv48"]),
            "lvmonth": ("Mois en or", "Gagne l'or dans chacun des %d niveaux d'un même mois." % ACH_LISTS["lvmonth"]),
            "drivers7": ("Tous au volant", "Fais un temps en contre-la-montre avec chacun des 7 pilotes,<br>tous sur le même circuit et dans la même classe."),
            "mix10": ("Bien mixé", "Termine des défis avec %d modèles Mix différents." % ACH_LISTS["mix10"])},
    "medals": ("Or", "Argent", "Bronze"),
    "volumes": ("Volume de la musique", "Volume des effets"),
    "ch_r_medals": ("Médaille d'or", "Médaille d'argent", "Médaille de bronze"),
    "ch_r_none": "Pas de médaille",
    "chars": ("Moorhuhn", "Lesshuhn", "Moorfrosch", "Pumpkin", "Bonhomme", "Kröt", "Hank"),
    "new_row": "Pilotes améliorés", "karts_row": "Karts ordinateur",
    "items": "Objets", "item_respawn": "Délai caisses", "item_special": "Objets spéciaux",
    "item_respawn_info": "Au bout de combien de temps une caisse revient-elle<br>après qu'un kart l'a prise ?<br>3 s : comme dans le jeu.",
    "item_special_info": "À quelle fréquence un objet est-il spécial, trois fois plus fort ?"
                         "<br>Il est plus grand, agit plus longtemps ou va plus loin."
                         "<br>Vaut pour tous les karts. Le tien brille alors en or.",
    "peritem_row": "Par objet",
    "items_all_infos": ("Quelle est la taille de boule de glu, trou noir, fausse caisse et champ X ?"
                        "<br>Les grands touchent aussi de plus loin.<br>100 % : comme dans le jeu.",
                        "Combien de temps un impact arrête-t-il un kart ? Vaut pour missile guidé,"
                        "<br>boule de glu, trou noir, fausse caisse et champ X.<br>100 % : comme dans le jeu.",
                        "Combien de temps agissent gyrophare, bouclier et canette turbo ?"
                        "<br>100 % : comme dans le jeu, 8 s, 15 s et 5 s."),
    "peritem_info": "Non : ce qui est en dessous vaut pour tous les objets."
                    "<br>Sinon : chaque objet a ses propres valeurs, selon le modèle choisi."
                    "<br>Entrée montre tous les modèles.",
    "itml_title": "Modèles par objet",
    "item_names": ("Missile guidé", "Boule de glu", "Gyrophare", "Bouclier", "Trou noir", "Fausse caisse", "Champ X", "Canette turbo"),
    "itemd_cols": ("Part", "Spécial", "Taille", "Durée", "Poussée", "Impact", "Portée", "Au sol", "Vitesse"),
    "range_to": " à ",
    "itemd_heads": ("Part", "Spécial", "Forces"),
    "item_all": "Tous les objets",
    "itemd_str": ("comme le jeu", "modifié"),
    "itemd_mixed": "mixte",
    "itemd_line_none": "toutes les forces comme dans le jeu",
    "itemd_line_end": "Entrée ou clic : modifier les forces",
    "itemx_title": "Forces : %s",
    "itemd_place": "place",
    "itemd_never": "Illimité",
    "itemd_info": ("À quelle fréquence un kart reçoit-il cet objet ? Les parts sont relatives,"
                   "<br>leur somme n'a pas à faire 100. Avec tes propres parts, l'objet ne dépend"
                   "<br>plus de la place. Toutes à 0 (place) : comme dans le jeu.",
                   "À quelle fréquence cet objet est-il spécial, trois fois plus fort ?"
                   "<br>En pour cent, pour tous les karts.",
                   "Quelle est la taille de l'objet : sa portée, son aspect ?"
                   "<br>100 % : comme dans le jeu.",
                   "Combien de temps agissent les objets, en % de leur propre durée ?"
                   "<br>100 % : comme dans le jeu, gyrophare 8 s, bouclier 15 s, canette turbo 5 s.",
                   "Avec quelle force l'objet pousse-t-il ton kart ?<br>100 % : comme dans le jeu.",
                   "Combien de temps un impact arrête-t-il le kart ?"
                   "<br>100 % : comme dans le jeu, {} s, selon l'objet et le pilote.",
                   "Jusqu'où l'objet vole-t-il ou cherche-t-il ?<br>100 % : comme dans le jeu.",
                   "Combien de temps l'objet reste-t-il au sol avant de disparaître ?"
                   "<br>Illimité : jusqu'à ce qu'un kart roule dessus, comme dans le jeu.",
                   "À quelle vitesse vole le missile guidé ?"
                   "<br>100 % : comme dans le jeu. Jamais plus lent que les karts."),
    "rocket_reach_info": "Jusqu'où le missile guidé vole-t-il et cherche-t-il ?"
                         "<br>Avec plus, il est aussi plus grand, avec moins, plus petit."
                         "<br>100 % : comme dans le jeu.",
    "itemd_time_info": ("Combien de temps agit l'objet ?<br>{} s : comme dans le jeu.",
                        "Combien de temps un impact arrête-t-il le kart ? Ensuite, il repart."
                        "<br>100 % : comme dans le jeu, {} s, selon le pilote."
                        "<br>Avec plus, il reste brûlé plus longtemps.",
                        "Combien de temps disparaît un kart tombé dans le trou noir ?"
                        "<br>100 % : comme dans le jeu, {} s, selon le pilote.",
                        "Combien de temps le champ X freine-t-il un kart ?<br>100 % : comme dans le jeu, {} s."),
    "itml_names": {"ip_std": "Standard", "ip_equal": "Tous égaux", "ip_attack": "Attaque seule",
                   "ip_speed": "Vitesse seule", "ip_strong": "Objets forts", "ip_weak": "Objets faibles",
                   "ip_chaos": "Chaos", "ip_bigtraps": "Grands pièges", "ip_longstop": "Arrêt long",
                   "ip_shortstop": "Arrêt court", "ip_trapchaos": "Pièges en folie",
                   "ip_lucky": "Pochette surprise", "ip_jackpot": "Jackpot", "ip_turbolotto": "Loterie turbo",
                   "ip_trapmix": "Mix de pièges",
                   "ip_rockets": "Pluie de missiles", "ip_slime": "Bataille de glu", "ip_holes": "Que des trous", "ip_smallbig": "Petit mais costaud", "ip_triple": "Pack de trois"},
    "itml_info": {
        "changed": "Tes valeurs, pas encore enregistrées.<br>Modifier, puis Copier : ton propre modèle.",
        "own": "Ton propre modèle.<br>Modifier le change et l'enregistre tout seul.",
        "ip_std": "Les objets comme dans le jeu : tirés selon la place,<br>chaque force à 100 %.",
        "ip_equal": "Même fréquence pour chaque objet,<br>quelle que soit la place.",
        "ip_attack": "Seulement missile guidé, boule de glu,<br>trou noir, fausse caisse et champ X.",
        "ip_speed": "Seulement gyrophare et canette turbo.",
        "ip_strong": "Chaque force à 400 %, seul Impact à 200 %,<br>les objets selon la place.",
        "ip_weak": "Chaque force à 25 %,<br>les objets selon la place.",
        "ip_chaos": "Plus d'objets d'attaque, 3 fois chacun, 30 % spéciaux<br>(1 fois) : grands, rapides, durables, impacts courts.",
        "ip_bigtraps": "Seulement trou noir, fausse caisse et champ X,<br>quatre fois plus grands.",
        "ip_longstop": "Seulement missile guidé, boule de glu, trou noir,<br>fausse caisse et champ X, arrêts deux fois plus longs.",
        "ip_shortstop": "Seulement missile guidé, boule de glu, trou noir,<br>fausse caisse et champ X, arrêts deux fois plus courts.",
        "ip_trapchaos": "Trou noir, fausse caisse, champ X, 3 fois,<br>deux fois plus grands, 70 % spéciaux (1 fois), impact court.",
        "ip_lucky": "50 % normales, 25 % à demi-force (bleu),<br>25 % au double (or), chaque variante de 1 à 5 fois.",
        "ip_jackpot": "Les objets comme dans le jeu,<br>mais un sur dix est quatre fois plus fort (or).",
        "ip_turbolotto": "Seulement gyrophare et canette turbo<br>en quatre variantes : de demi-force (bleu) à quatre fois (or).",
        "ip_trapmix": "Seulement trou noir, fausse caisse et champ X :<br>normaux, petits à impact long ou grands à impact court.",
        "ip_rockets": "80 % de missiles guidés, de petits et vifs<br>(3 fois) à énormes et fulgurants, 20 % de boucliers.",
        "ip_slime": "Que des boules de glu en cinq variantes, de<br>petites et rapides (5 fois) à huit fois plus grandes (or).",
        "ip_holes": "Que des trous noirs, cinq tailles à parts égales :<br>50 (5 fois), 100, 200 (3 fois), 300 et 400 %.",
        "ip_smallbig": "Seulement les objets qui arrêtent un kart :<br>petits (bleu) 4 fois plus longtemps, grands (or) très peu.",
        "ip_triple": "Les objets comme dans le jeu,<br>mais chacun sert trois fois."},
    "itml_heads": ("Perso", "Parts", "Force", "Pièges"),
    "vars_head": "Variantes", "vars_line_end": "Entrée ou clic : modifier les variantes",
    "vars_title": "Variantes : %s", "vars_normal": "Normal", "vars_special": "Spécial", "vars_n": "Variante %d",
    "vars_del": "Supprimer", "vars_new": "Nouvelle variante", "chg_vars": "%d variantes",
    "vars_look": "Icône", "vars_num": "Nombre",
    "vname_info": "Entrée ou clic : ton propre nom pour cette variante,<br>jusqu'à %d caractères.",
    "vname_title": "Renommer la variante", "vname_prompt": "Nouveau nom, jusqu'à %d caractères :<br>(laisse vide pour : %%s)",
    "vars_info_share": "À quelle fréquence sort cette variante ? Les parts sont relatives,"
                       "<br>leur somme n'a pas à faire 100. À côté, sa part en pour cent.<br>Toutes à 0 : toujours %s.",
    "vars_info_num": "Combien de fois peux-tu utiliser l'objet ? Chaque appui en prend un,"
                     "<br>l'icône en course décompte. Une nouvelle caisse remplace le reste.",
    "vars_info_look": "Icône : %s<br>En course, tu vois ainsi que tu as cette variante.",
    "vars_info_del": "Supprime cette variante.",
    "vars_info_new": "Une variante de plus avec une part de %d, sinon comme la dernière.<br>Il peut y en avoir cinq.",
    "vars_colors": ("sans couleur", "bleu", "or"), "vars_sizes": ("petit", "taille normale", "grand"), "vars_look_std": "comme dans le jeu",
    "routes_row": "Raccourcis", "routes_value": "raccourcis",
    "routes": ("Toi seul", "Adversaires aussi"),
    "routes_info": "Qui prend les raccourcis ?<br>Toi seul : comme dans le jeu."
                   "<br>Adversaires aussi : plus rarement en tête dans les derniers tours.",
    "startpos_row": "Place de départ", "startpos": ("classement", "tout au fond"),
    "startpos_info": "D'où pars-tu dans un championnat ?<br>Classement : comme dans le jeu."
                     "<br>Tout au fond : de la dernière place à chaque course.",
    "karts_info": "Combien de karts de l'ordinateur courent avec toi ?<br>6 (5 à deux joueurs) : comme dans le jeu. Plus : avec copies (Hank 2 ...)."
                  "<br>Aléatoire : 1 à 49, nouveau tirage à chaque championnat.",
    "new_info": "Combien des six pilotes suivent la trajectoire apprise ?"
                "<br>Ils freinent avant les virages et sortent moins souvent.<br>0 : comme dans le jeu. Les copies aussi : Hank 2 roule comme Hank.",
    "size_all_value": "taille %d %%",
    "size_all_info": "Vaut pour tous les karts, le tien aussi, en course contre l'ordinateur.<br>Les grands sont plus lourds, les petits plus légers.",
    "perchar_row": "Par pilote",
    "perchar_info": "Non : Allure, Pilotes améliorés et Taille ci-dessous valent pour tous."
                    "<br>Sinon : chaque pilote a ses propres valeurs, selon le modèle choisi."
                    "<br>Entrée montre tous les modèles.",
    "cp_equal": "Même allure", "cp_rival": "Rival", "cp_reverse": "Inversé", "cp_pros": "Pros",
    "cp_giants": "Géants", "cp_dwarfs": "Nains", "cp_david": "David et Goliath",
    "cp_snowmen": "Bonshommes", "cp_chaos": "Chaos", "cp_std": "Standard",
    "cp_goliath": "Goliath", "cp_bullies": "Bousculeurs", "cp_half": "Moitié-moitié", "cp_hens": "Duel de poules", "cp_mouse": "Souris et éléphant",
    "figl_heads": ("Perso", "Allure", "Taille", "Pilotes"),
    "figl_info": {
        "changed": "Tes valeurs, pas encore enregistrées.<br>Modifier, puis Copier : ton propre modèle.",
        "own": "Ton propre modèle.<br>Modifier le change et l'enregistre tout seul.",
        "cp_std": "Les adversaires comme dans le jeu :<br>l'allure de la classe, taille 100 %.",
        "cp_equal": "Chaque pilote à la vitesse maximale<br>du plus rapide, dans chaque classe et chaque tuning.",
        "cp_rival": "Bonhomme roule à 200 %,<br>les autres à l'allure du jeu.",
        "cp_reverse": "Les lents rapides, les rapides lents :<br>allure de 50 à 200 %.",
        "cp_pros": "Tous les pilotes à 150 % et améliorés.<br>Pour le succès Pros.",
        "cp_giants": "Karts de l'ordinateur en taille 400 %,<br>ton kart comme d'habitude.",
        "cp_dwarfs": "Karts de l'ordinateur en taille 25 %,<br>ton kart comme d'habitude.",
        "cp_david": "Karts de l'ordinateur en taille 200 %%,<br>ton kart à 50 %%. Pour le succès"
                    "<br>David et Goliath dès %d karts de l'ordinateur." % DAVID_MIN,
        "cp_snowmen": "Seul Bonhomme participe :<br>tous les karts de l'ordinateur sont<br>des bonshommes de neige.",
        "cp_chaos": "Chaque pilote avec sa propre taille<br>et sa propre allure.",
        "cp_goliath": "Ton kart en taille 200 %,<br>les karts de l'ordinateur seulement 50 %.",
        "cp_bullies": "Karts de l'ordinateur : taille 50 %, mais force 200 %.<br>Ton kart : taille normale et seulement force 50 %.",
        "cp_half": "Moorhuhn, Moorfrosch, Bonhomme et Hank :<br>améliorés, allure et taille 120 %. Sinon comme dans le jeu.",
        "cp_hens": "Seuls Moorhuhn et Lesshuhn participent :<br>tous les karts de l'ordinateur sont des poules.",
        "cp_mouse": "Les rapides petits, les lents grands :<br>allure comme dans Inversé, taille de 50 à 200 %."},
    "chars_title": "Modèles par pilote", "chars_heads": ("Allure", "Amélioré"),
    "yesno": ("Non", "Oui"),
    "char_tempo_info": "Quelle est l'allure de ce pilote ? Comme Allure sous Adversaires.<br>Vaut tant que Par pilote est actif.",
    "char_smart_info": "Ce pilote suit-il la trajectoire apprise ?<br>Vaut tant que Par pilote est actif.",
    "chars_head_on": "Actif",
    "char_on_info": "L'ordinateur joue-t-il ce pilote ? Vaut aussi pour le tien.<br>Un pilote reste toujours actif."
                    "<br>Vaut tant que Par pilote est actif.",
    "chars_head_size": "Taille", "size_du_name": "Toi",
    "chars_head_str": "Force", "char_str_same": "Comme taille",
    "char_str_info": "Poids dans les chocs. 100 % : comme ce pilote dans le jeu original.<br>Un kart fort repousse les autres"
                     " et roule aussi vite qu'avant.<br>Comme taille : un kart deux fois plus grand est deux fois plus fort.",
    "str_du_info": "Poids de ton kart dans les chocs (à deux joueurs : les deux karts).<br>"
                   "100 % : comme ton pilote dans le jeu original. L'allure ne change pas.<br>Comme taille : un kart deux fois plus grand est deux fois plus fort.",
    "char_size_info": "Taille du kart de ce pilote en pour cent.<br>"
                      "Vaut avec Par pilote dans les courses contre l'ordinateur.",
    "size_du_info": "Taille de ton kart en pour cent (à deux joueurs : les deux karts).<br>"
                    "Vaut avec Par pilote dans les courses contre l'ordinateur.",
    "opp_info": "Par défaut : jusqu'à 150 cc 0 %, 200 cc 50 %, dès 250 cc 100 %"
                "<br>0 % : freinés comme dans le jeu, 100 % : à fond comme toi"
                "<br>plus de 100 % : plus puissants que toi, moins de 0 % : plus lents",
    "info": ("Longueur des rapports, comme le facteur d'une classe :<br>plus longs : vitesse maximale plus élevée."
             "<br>150 cc : 1.30, 200 cc : 1.47, 250 cc : 1.55",
             "Poussée du moteur, et ce que les pneus<br>en transmettent à la route."
             "<br>150 cc : 100 %, 200 cc : 150 %, 250 cc : 200 %",
             "Adhérence des pneus, de côté et dans le sens de la marche.<br>Peu d'adhérence : les roues patinent,"
             "<br>le kart glisse. 100 % : la valeur du pilote",
             "Masse du kart. Léger : départ rapide, mais<br>vitesse maximale plus basse."
             "<br>100 % : la valeur du pilote",
             "Force de freinage.<br>100 % : la valeur du pilote",
             "Angle de braquage maximal.<br>100 % : la valeur du pilote",
             "Plaque le kart à la route avec la vitesse :<br>plus d'adhérence en virage,"
             " vitesse maximale plus basse.<br>100 % : la valeur du pilote",
             "Gravité de toute la course : tous les karts<br>et les décors mobiles."
             "<br>100 % : comme dans le jeu. Peu : longs sauts"),
}
GAME = {
    100: "Tour %d/3", 101: "Position %d", 102: "Temps", 103: "Tour", 104: "Record", 110: "Mauvais sens !",
    120: "GO", 121: "1", 122: "2", 123: "3",
    130: "Pause", 135: "Continuer", 136: "Recommencer", 137: "Quitter la course",
    147: "Gagné !!!",
    200: "Menu principal", 201: "Mode de course", 202: "Records", 203: "Réglages", 204: "Crédits", 205: "Quitter",
    210: "Réglages", 217: "Retour",
    230: "Veux-tu quitter le jeu ?", 231: "Oui, quitter", 232: "Non, continuer",
    280: "Mode de course", 281: "Un joueur", 282: "Contre-la-montre", 283: "Championnat", 284: "Deux joueurs", 286: "Championnat",
    287: "Retour", 290: "Résolution", 291: "Retour",
    300: "Choix du pilote", 301: "Joueur 1", 302: "Joueur 2", 303: "OK", 304: "Retour",
    310: "Moorhuhn", 311: "Lesshuhn", 312: "Moorfrosch", 313: "Pumpkin", 314: "Bonhomme", 315: "Kröt", 316: "Hank",
    320: "Choix du circuit", 321: "Meilleurs temps", 322: "Lancer la course", 323: "Retour",
    330: "Classe", 331: "Choix de la classe", 332: "50 cc", 333: "100 cc", 334: "150 cc",
    340: "EXEMPLE", 341: "Retour", 350: "Choix du championnat", 353: "Lancer le championnat", 354: "Retour",
    400: "Moorhuhn X", 402: "Île", 403: "Égypte", 404: "Usine", 405: "Mine", 406: "Château", 407: "Marais",
    480: "Ton choix", 481: "Aléatoire", 482: "Championnat 1", 483: "Championnat 2",
    358: "Joueur 1", 359: "Joueur 2", 360: "Résultat", 361: "Tour 1 : %s", 362: "Tour 2 : %s", 363: "Tour 3 : %s",
    364: "Total : %s", 367: "Suite", 368: "Vainqueur",
    370: "Records", 371: "Joueur", 372: "Total", 373: "Pilote", 374: "Fantôme", 375: "NOUVEAU", 376: "Refaire la course",
    378: "Menu principal", 379: "Meilleur tour", 380: "Place", 382: "FANTÔME", 383: "NOUVEAU",
    390: "Résultat du circuit", 391: "Refaire la course", 392: "Suite", 394: "Meilleur tour",
    500: "Classement", 501: "Classement final", 502: "Circuit suivant", 503: "Menu principal", 504: "Suite",
    510: "Nouveau record", 511: "Tu as établi un nouveau record !<br>Comment t'appelles-tu ?",
    512: "Nouveau record pour le joueur 1 !<br>Comment t'appelles-tu ?", 513: "Nouveau record pour le joueur 2 !<br>Comment t'appelles-tu ?", 514: "Suite",
    520: "Records", 521: "Choisis une liste de records", 522: "Contre-la-montre", 523: "Championnat", 524: "Retour",
    530: "Records<br>Contre-la-montre", 531: "Charger le fantôme", 532: "Retour", 533: "Points", 534: "Records<br>Championnat",
    569: "Suite",
    570: "Personne ici ne pilote aussi bien !", 571: "Très belle conduite !", 572: "Super !", 573: "Pas mal du tout !",
    574: "Tu peux faire mieux !", 575: "Tu t'es endormi en route ?", 576: "N'en parlons pas...",
}
ROLES = ("Éditeur", "Idée du jeu", "Concept", "Direction du projet", "Son", "Assurance qualité", "Programmation en ligne", "Site web",
         "Emballage", "Manuel", "Mise en page", "Développement", "Programmation", "Graphismes des circuits", "Personnages et circuits",
         "Animation des personnages", "Jeu et circuits", "Circuits", "Gestion du projet", "Bêta-test", "Au volant")
END = "Merci d'avoir joué !"
