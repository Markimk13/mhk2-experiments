"""Spanish (español). The rules of these files: __init__.py."""
from ..consts import *

TEXTS = {
    "language": ("Idioma", "Español"),
    "phys": "Física a 60 FPS", "off": "No", "on": "Sí", "tuning": "Tuning",
    "unlock_all": "Todo desbloqueado",
    "v11": "Datos V1.1", "v11_builtin": "Sí (del juego)", "restart": "(reinicio)", "res": "Resolución", "res_button": "Elegir",
    "upd": "Buscar actualizaciones", "upd_button": "Actualización %s disponible", "groups": ("Sonido e imagen", "Juego"),
    "opt_volumes": ("Música", "Efectos"), "quality": "Calidad", "qualities": ("Baja", "Media", "Alta"),
    "rows": ("Transmisión", "Potencia", "Agarre", "Peso", "Frenos", "Dirección", "Carga aero", "Gravedad"),
    "limit": ("Al límite: extremo, pero manejable", "Justo al límite: apenas manejable"),
    "points": "dificultad %d, riesgo %d", "points_low": "Dificultad %%d (al límite desde %d), riesgo %%d",
    "points_over": "Dificultad %%d, riesgo %%d: demasiado riesgo (manejable hasta %d)",
    "next": "Seguir", "back": "Volver",
    "kart": "Kart", "world": "Mundo", "preset": "Plantilla",
    "presets": ("50 cc", "100 cc", "150 cc", "200 cc", "250 cc", "Cohete", "Fórmula 1", "Rally", "Hielo negro", "Sin frenos", "Peso pesado",
                "Peso pluma", "Ultraligero", "300 cc", "Caracol", "Locura", "En la Luna", "Cohete lunar", "Júpiter", "Energía máxima"),
    "unsaved": "Sin guardar", "own_default": "Propia",
    "pick_heads": ("Propias", "Rápidas", "Distintas", "Clases"),
    "pick_changed": "Cambiada", "edit": "Editar",
    "erw_values": ("Ritmo %d %%", "mejorados %d", "karts %s", "último", "Especial %d %%", "Nueva caja %s"),
    "all_presets": "Todas las plantillas", "erw": "Avanzado", "erw_random": "Al azar", "erw_std": "Normal",
    "erw_hint": "Intro: Editar", "shot": ("F12: Captura", "Captura guardada", "Captura no guardada"), "hot_r": "R: Al azar", "hot_std": "Supr: Normal", "hot_preset": "Supr: como la plantilla", "hot_saved": "Supr: como lo guardado",
    "chg_more": "+ %d más", "chg_all": "Todos", "chg_du": "Tu kart", "chg_changed": "%s (cambiada)",
    "chg_only": ("Solo %s", "Sin %s", "trampas", "Todos los pilotos", "Todos los objetos"),
    "reset_vals": ("normal", "al instante"), "reset_rows": ("Agua / abismo", "Borde de pista", "Tecla de rescate"),
    "reset_short": ("agua %s", "borde %s", "tecla %s"),
    "opp_tab": "¿Cuántos karts corren contra ti, desde dónde sales y qué ritmo tienen los rivales?",
    "items_tab": "¿Cuánto tarda en volver una caja y qué fuerza tienen los objetos?",
    "reset_tab": "¿Cuántas vueltas tiene una carrera<br>y cuánto espera un kart hasta volver a la pista?",
    "tv": "Variantes de pistas", "tv_values": ("Original", "Al revés", "En espejo", "Al revés + espejo"), "tv_height": "Altura %d %%",
    "tv_gone": "Falta el archivo", "tv_info": "Las pistas en un campeonato.<br>Tus pistas del editor (.txt) van en la carpeta<br>data/tracks y luego aparecen también aquí.", "tv_short": "variantes: %d",
    "grav_info": "Gravedad en todas las carreras del campeonato.<br>Normal: como en el juego, en la clase tuning el valor de la plantilla.", "grav_short": "gravedad %d %%",
    "lap_times": ("Vuelta", "Total"), "laps": "Vueltas", "laps_short": "vueltas %d",
    "laps_info": "¿Cuántas vueltas tiene una carrera de campeonato?<br>3: como en el juego.",
    "reset_infos": ("¿Cuánto espera un kart que ha caído al agua"
                    "<br>o al vacío hasta volver a la pista?<br>Normal: como en el juego, de 1.1 a 1.4 s según el piloto.",
                    "¿Cuánto espera un kart que toca el límite"
                    "<br>de la pista hasta volver a ella?<br>Al instante: como en el juego.",
                    "¿Cuánto espera tu kart cuando lo devuelves"
                    "<br>tú a la pista?<br>Al instante: como en el juego."),
    "chg_chars": ("ritmo %d %%", "mejorado", "tamaño %d %%", "fuerza %d %%"),
    "chg_more_texts": ("ritmo normal", "sin mejorar", "fuerza según tamaño", "misma frecuencia", "según el puesto"),
    "erw_conf": ("¿Elegir al azar?", "¿Volver a lo normal?"),
    "erw_conf_info": "Los valores que has cambiado no están guardados<br>en ninguna plantilla y se perderán.",
    "edit_title": "%s", "edit_changed": " (cambiada)",
    "tour": (
        ("Nuevo: Avanzado", "La página *Elige campeonato* tiene ahora el botón"
         "<br>*Avanzado*. Ahí, en *Rivales*, ajustas dos cosas:"
         "<br><br>*Ritmo*: lo rápido que van los karts de la CPU"
         "<br>*Pilotos mejorados*: cuántos siguen una trazada mejor"
         "<br><br>Gana con un *Ritmo* más rápido que el normal o con"
         "<br>*Pilotos mejorados*. Entonces se abre lo siguiente."),
        ("Nuevo: más karts", "En *Avanzado*, *Rivales*, hay tres filas nuevas:"
         "<br><br>*Karts de la CPU*: hasta 49 rivales en una carrera"
         "<br>*Puesto de salida*: sal último en el campeonato"
         "<br>*Atajos*: los karts de la CPU también los toman"
         "<br><br>Gana un campeonato con una de ellas cambiada.<br>Después, cada piloto tendrá sus propios valores."),
        ("Nuevo: Por piloto", "En *Avanzado*, *Rivales*, está ahora *Por piloto*:"
         "<br>así cada piloto tiene su propio ritmo y su propio tamaño."
         "<br><br>Actívalo y elige una plantilla en *Pilotos*."
         "<br>*Mismo ritmo* ya está elegida: todos corren igual."
         "<br><br>También es nueva la pestaña *Pista*: el número de vueltas<br>y cuánto espera un kart hasta volver a la pista."
         "<br><br>Gana un campeonato con una de estas plantillas.<br>Después les toca a los objetos."),
        ("Nuevo: Objetos", "En *Avanzado* están ahora los *Objetos*:"
         "<br><br>*Nueva caja*: cuánto tarda en volver una caja"
         "<br>*Objetos especiales*: cada cuánto un objeto es mucho más fuerte"
         "<br><br>En *Pilotos*, *Editar* abre todos los valores"
         "<br>y puedes guardar tus propias plantillas."
         "<br><br>Gana un campeonato con los objetos cambiados."),
        ("Nuevo: Por objeto", "En *Avanzado*, *Objetos*, está ahora *Por objeto*:"
         "<br>así cada objeto tiene su propia cuota y su propia fuerza."
         "<br>Actívalo. *Todos iguales* ya está elegida."
         "<br><br>Gana un campeonato con una plantilla de<br>*Por objeto* (no *Estándar*)."),
        ("Nuevo: editar objetos", "En *Avanzado*, *Objetos*, *Editar* abre ahora"
         "<br>todos los valores y puedes guardar tus plantillas."
         "<br><br>Con *Por objeto* en No, *Tamaño*, *Impacto* y *Duración*<br>valen para todos los objetos."
         "<br><br>Gana un campeonato con tus propios valores<br>en *Por objeto*. Después, cada objeto tendrá variantes."),
        ("Nuevo: Tuning", "La *clase Tuning* es la sexta clase. Aquí conduces"
         "<br>karts y mundos que no existen en el juego."
         "<br><br>Empiezas con cinco plantillas. *300 cc* ya está"
         "<br>elegida, así que puedes salir enseguida."
         "<br><br>Gana un campeonato en esta clase.<br>Entonces se abren todas las plantillas."),
        ("Tuning: todo abierto", "*Editar* muestra ahora los ocho valores: también agarre,"
         "<br>peso, frenos, dirección, carga y gravedad."
         "<br><br>¿Te gusta un kart? *Guardar copia* lo convierte en"
         "<br>tu propia plantilla. Tienes sitio para ocho."
         "<br><br>Prueba una *Gravedad* por debajo del 50 %: ¡qué saltos!"
         "<br>La fila *Al límite* te dice si aún se puede manejar."),
        ("Tu primer logro", "Has conseguido tu primer logro."
         "<br><br>Todos los logros y tus estadísticas están en"
         "<br>*Récords*, *Estadísticas*."),
        ("Tu primer récord", "Has batido un récord en contrarreloj."
         "<br><br>Esta carrera es ahora tu fantasma: en la próxima"
         "<br>contrarreloj de esta pista corre contra ti."
         "<br><br>Si lo superas, correrás contra el nuevo."),
        ("Tuning: todas las plantillas", "La página *Tuning* muestra ahora todas las plantillas."
         "<br><br>También es nuevo *Editar*. Ahí cambias dos valores"
         "<br>de la plantilla que has elegido:"
         "<br>*Transmisión*: lo rápido que puede ir el kart"
         "<br>*Potencia*: la fuerza con la que acelera"
         "<br><br>Prueba: toma *300 cc* y sube los dos."
         "<br><br>Gana un campeonato con los valores cambiados.<br>Entonces se abren los otros seis."),
        ("Nuevo: Variantes", "Cada objeto puede tener hasta cinco *variantes*:"
         "<br>pequeñas e inofensivas, enormes y raras, como quieras."
         "<br>El azar decide cuál recibe un kart."
         "<br><br>*Normal* y *Especial* ya existen. En los objetos,"
         "<br>abre *Editar* y elige un objeto en *Variantes*."
         "<br><br>El *icono* te muestra en la carrera"
         "<br>qué variante tienes. ¡Diviértete probando!"),
     ("Nuevo: Desafíos", "El *Modo de carrera* tiene ahora *Desafío*:"
         "<br>tramos cortos contra el reloj, con medallas."
         "<br>"
         "<br>*Niveles*: 48 pruebas. El bronce abre el nivel siguiente."
         "<br>"
         "<br>*2 jugadores*: conducís el mismo tramo uno tras otro,"
         "<br>el más rápido se lleva el punto."
         "<br>"
         "<br>Cuando avances en los niveles,"
         "<br>se abrirán nuevos tipos de desafíos.")),
    "tour_goals": ("Gana un campeonato y podrás ajustar los rivales.",
                   "Próxima meta: gana con un Ritmo más rápido o con Pilotos mejorados.",
                   "Próxima meta: cambia Karts, Puesto de salida o Atajos y gana.",
                   "Próxima meta: gana con Por piloto y una plantilla.",
                   "Próxima meta: cambia algo en los objetos y gana.",
                   "Próxima meta: gana con Por objeto y una plantilla.",
                   "Próxima meta: gana con una plantilla de tuning para abrirlas todas.",
                   "Próxima meta: cambia Transmisión o Potencia y gana.",
                   "Próxima meta: gana con tus propios valores en Por objeto."),
    "tour_pick": ("Más rápido que todas las clases del juego, pero fácil de llevar.",
                  "Rapidísimo y con mucho agarre. ¡Solo para reflejos rápidos!",
                  "Casi sin agarre: el kart derrapa en cada curva.",
                  "Poca gravedad: cada cresta es un salto largo.",
                  "Lento y tranquilo, para mirar las pistas."),
    "edit_buttons": ("Guardar", "Renombrar", "Borrar", "Restaurar", "Volver"), "edit_copy": "Guardar copia",
    "ph_transfer": "Transferir fantasma", "hs_views": ("Clasificación", "Por piloto"), "hs_driver": "Piloto",
    "edit_full": "Los 8 sitios están ocupados: borra antes una plantilla propia.",
    "kart_place": "¡Puesto %d!",
    "finish_place": "¡Puesto %d!",
    "slot": "Sitio", "empty": "(vacío)",
    "delete": "Borrar", "rename_title": "Renombrar plantilla",
    "rename_prompt": "Nuevo nombre para el sitio %d:<br>(déjalo vacío para el nombre normal)",
    "name_taken": "Este nombre ya existe:",
    "hint": "Antes de poder elegir una clase superior"
            "<br>tienes que ganar los dos campeonatos.",
    "unlock": "¡Has desbloqueado el %s campeonato<br>de la clase %scc!",
    "first": "primer", "second": "segundo",
    "winter": "Invierno", "class_unlocked": "¡Has desbloqueado la clase %s cc!",
    "tuning_unlocked": "¡Has desbloqueado la clase Tuning!",
    "ach_hidden": ("?", "Un logro oculto. Aparecerá<br>en cuanto puedas conseguirlo."),
    "erw_last": ("Sin ajustes propios", "En los récords cuenta como normal"),
    "hs_tune": "Tuning: %s", "hs_tune_other": "otros valores", "ch_custom": "%s: ajustes propios",
    "res_custom": "%s, ajustes propios", "res_custom2": "%s<br>ajustes propios",
    "opp": "Rivales", "resets": "Pista", "opp_row": "Ritmo", "std": "normal", "random": "Al azar", "class": "Clase",
    "top": "Velocidad máx.:", "top_about": "unos %d km/h", "top_two": "unos %d / %d km/h",
    "ch_left": "Quedan %d m",
    "lv_tab": "Niveles", "lv_month": "Mes %d/%d", "lv_month_before": "Mes pasado %d/%d", "lv_pager": "%d-%d de %d", "lv_pager_levels": "%d.1-%d.8 (%d de %d)",
    "wk_this": "Esta semana", "wk_last": "Semana pasada", "wk_date": "%s %%02d/%%02d", "wk_days": ("Lu", "Ma", "Mi", "Ju", "Vi", "Sá", "Do"),
    "wk_of": "%d de 7", "wk_over": "Terminada",
    # the challenges open step by step: per part what opens it, that it is new, the line at the medal
    "chu_off": "Gana antes el campeonato 2 en 150 cc", "chu_why": "%s: antes bronce en el nivel %d.8",
    "chu_new": ("Nuevo: Diario, cada día un tramo", "Nuevo: Guardar tramos", "Nuevo: Al azar, siempre otro tramo", "Nuevo: Escribir código", "Nuevo: Mes y mes pasado"),
    "chu_won": "Nueva medalla: nivel %%d.%%d y %s abiertos", "chu_won_what": ("Diario", "Guardar", "Al azar", "código", "Mes"),
    "lv_locked": "Bloqueado", "lv_why": "Bloqueado: gana antes el bronce en el nivel %d.%d",
    "lv_name": "Nivel %d.%d", "lv_name_month": "Mes %d/%d, nivel %d.%d", "ch_next": "Nivel siguiente", "ch_next_day": "Día siguiente",
    "mode_players": ("1 jugador", "2 jugadores"), "tp_player": "Jugador %d", "tp_starts": "Empieza el jugador %d", "tp_next": "Le toca al jugador %d",
    "tp_wins": "El jugador %d gana la ronda",
    "tp_tie": "Empate: ningún punto", "tp_nobody": "Sin tiempo no hay punto", "tp_none": "sin tiempo",
    "tp_rules": "%d:%02d minutos seguidos cada uno, cuenta el mejor tiempo",
    "tp_new": "Otro tramo", "tp_giveup": "Rendirse", "tp_reset": "Poner a cero",
    "tp_conf": ("¿Poner los puntos a cero?", "El marcador vuelve a 0 : 0.<br>El jugador 1 empieza la próxima ronda."), "tp_end": "Listo",
    "tp_hud": ("%d:%02d", "<scale 0.8>Se acabó</scale>"), "trap_hud": "Trampas", "race_again": "Repetir carrera",
    "tp_r": ("Tiempo restante %d:%02d", "Se acabó el tiempo", "Faltan %d.%02d s"), "tp_r_tie": ("Empate, ¡corre más!", "Empate"), "tp_fin": ("Has ganado", "Has perdido"), "tp_ask": "Elige una de las tres plantillas",
    "tp_sum": ("Todas las plantillas, %s", "Tres ofertas, mezcla %%d %%%%, %s"), "tp_sum_traps": ("trampas no", "trampas sí"), "traps_set": ("%d trampa puesta", "%d trampas puestas"),
    "tr_title": "Reglas", "tr_fixed": "Se puede cambiar antes de la próxima ronda",
    "trap_row": "Trampas:", "tp_p_head": "Jugador %d, tiempo restante %d:%02d",
    "ch_mode": "Desafío", "ch_return": "Desafíos", "values_none": "Valores normales", "duel": "Duelo", "ch_random": "Al azar", "ch_daily": "Diario",
    "ch_draw": "Pista: %s, %d m desde el %d %%",
    "ch_best": "Tu mejor tiempo de hoy: %s", "ch_best_none": "Hoy aún sin tiempo",
    "ch_p_daily": "Desafío diario", "ch_p_random": "Desafío al azar:",
    "ch_p_date": "%02d/%02d/%d", "ch_l_date": "%02d/%02d/%02d", "ch_p_best": "Mejor tiempo:", "ch_p_best_none": "aún sin tiempo",
    "ch_r_new": "Nuevo mejor tiempo", "ch_r_won": ("Nueva medalla", "Nueva medalla, nivel %d.%d desbloqueado"), "ch_r_lack": ("Faltan %d.%02d s para el oro", "Faltan %d.%02d s para la plata", "Faltan %d.%02d s para el bronce"),
    "ch_save": "Guardar", "ch_saved": "Guardado", "ch_list": "Guardados",
    "conf": ("¿Borrar el desafío?", "¿Borrar la plantilla?"),
    "conf_delete": "Sí, borrar", "conf_overwrite": "Sí, sobrescribir", "conf_cancel": "Cancelar",
    "conf_reset": ("¿Borrar las estadísticas?", "¿Borrar los logros?"), "conf_reset_yes": "Sí, borrar",
    "conf_reset_info": ("Todos los números de las estadísticas vuelven a cero.<br>Tus logros se quedan.",
                        "Todos los logros y su progreso vuelven a cero.<br>Tus estadísticas se quedan."),
    "st_reset": "Borrar estadísticas", "ach_reset": "Borrar logros",
    "chl_title": "Guardados", "chl_name": "Guardado %d", "chl_no": "Núm. %d", "conf_chl_all": "Se borrarán las %d plantillas, con sus tiempos.",
    "chl_empty": "Aún no hay desafíos guardados",
    "chl_seed": "Escribir código", "chl_seed_title": "Escribir código",
    "chl_seed_prompt": "Escribe el código de un desafío:", "chl_count": "%d de %d",
    "chl_seed_bad": "Código no válido (6 cifras, primera: 1 a 8):",
    "ch_best_any": "Tu mejor tiempo: %s", "ch_best_any_none": "Aún sin tiempo",
    "ch_seed": "Cód. %u %03u", "ch_preset": "Plantilla:", "ch_driver": "Piloto:", "ch_choice": "Opciones:", "ch_choices": ("Todas las plantillas", "Tres ofertas"),
    "ch_mix": "Mezcla %d", "ch_chance": "Prob. mezcla:", "ch_known_none": "aún sin tiempo",
    "rs": ("Velocidad máx.:", "Media:", "Accidentes:", "Power-ups:", "%d usados, %d aciertos, %d impactos recibidos"),
    "st_popup": "Logro:", "st_button": "Estadísticas", "st_title": "Estadísticas", "ach_title": "Logros",
    "st_ach": "Logros: %d de %d", "st_none": "aún ninguna",
    "st_names": (("Tiempo de carrera", "Distancia recorrida", "Velocidad máxima", "Mejor media", "Carreras", "Victorias"),
                 ("Puesto medio", "Campeonatos", "Nuevos récords", "Desafíos"),
                 ("Días seguidos", "Power-ups", "Impactos recibidos", "Accidentes")),
    "st_l1": "%d h %02d min<br>%d km<br>%d km/h<br>%d km/h (%s)<br>%d, %d de ellas contra la CPU<br>%d",
    "st_l2": "%d.%d<br>%d<br>%d en contrarreloj<br>%d: {gold}, {silver}, {bronze}, sin medalla %d",
    "st_l3": "%d días, mejor racha: %d días<br>%d usados, %d aciertos<br>%d veces<br>%d",
    "ach_done": "¡Conseguido!", "ach_prog": "Progreso: %d de %d", "ach_presets": "Gana una carrera con cada una de estas %d plantillas: %s.",
    "ach": {"m50": ("Campeón 50 cc", "Gana un campeonato en 50 cc."),
            "m100": ("Campeón 100 cc", "Gana un campeonato en 100 cc."),
            "m150": ("Campeón 150 cc", "Gana un campeonato en 150 cc."),
            "m200": ("Campeón 200 cc", "Gana un campeonato en 200 cc."),
            "m250": ("Campeón 250 cc", "Gana un campeonato en 250 cc."),
            "mtune": ("Campeón de tuning", "Gana un campeonato en la clase Tuning."),
            "grand": ("Gran campeón", "Gana todos los campeonatos en todas las clases."),
            "kmh250": ("250 km/h", "Alcanza 250 km/h en 250 cc."),
            "kmh500": ("500 km/h", "Alcanza 500 km/h antes de usar una lata turbo en esa carrera."),
            "km100": ("100 km", "Recorre 100 km en total."),
            "km1000": ("1000 km", "Recorre 1000 km en total."),
            "gold": ("¡Oro!", "Gana una medalla de oro en un desafío."),
            "dgold10": ("Días de oro", "Gana el oro en el desafío diario 10 días distintos."),
            "week": ("Una semana", "Corre todos los desafíos diarios de una semana, de lunes a domingo, cada uno en su día."),
            "records10": ("Cazafantasmas", "Supera 10 veces a tu propio fantasma en contrarreloj."),
            "rival200": ("Cara a cara", "Gana una carrera contra un solo kart de la CPU con Ritmo 200 %, mejorado."),
            "used100": ("Experto en power-ups", "Usa 100 power-ups."),
            "noitems": ("Sin ayuda", "Gana una carrera sin recoger ningún power-up."),
            "f1": ("Fórmula 1", "Gana una carrera en la clase Tuning con la plantilla Fórmula 1."),
            "presets": ("Todas las plantillas", "Gana una carrera con cada una de las %d plantillas a partir de Cohete." % len(PRESETS_OWN)),
            "ch50": ("Desafiante", "Termina 50 desafíos."),
            "perfect": ("Carrera perfecta", "Gana una carrera de 150 cc a 250 cc sin accidentes y sin recibir impactos."),
            "allhit": ("Hay para todos", "Alcanza a todos los demás karts con un power-up en una sola carrera."),
            "lapshit": ("Archienemigo", "Alcanza al mismo kart en cada vuelta de una carrera de tres vueltas o más."),
            "escape": ("Por los pelos", "Haz que un misil guiado que te persigue explote a %d m de ti como mucho,"
                       " sin escudo, sirena ni retorno a la pista." % PU_ESCAPE_M),
            "sniper": ("Francotirador", "Alcanza a un kart con una bola viscosa que haya volado al menos %d m." % PU_SNIPER_M),
            "xfield": ("Retrovisor", "Alcanza al kart que va justo detrás de ti con el campo X."),
            "fake": ("Señuelo", "Deja una caja falsa junto a una de verdad y alcanza a un kart con ella."),
            "hole": ("En el blanco", "Lanza un agujero negro justo delante del kart que te precede."),
            "shield": ("¡Rebote!", "Haz que un misil guiado rebote en tu escudo."),
            "hits500": ("Maestro de power-ups", "Alcanza %d veces a un kart con un power-up." % HITS_N),
            "boxes": ("Coleccionista", "Recoge todas las cajas en cada vuelta de una carrera. Basta con una de cada fila."),
            "comeback": ("Remontada", "Gana una carrera de dos vueltas o más en la que ibas último al empezar la última vuelta."),
            "ram": ("¡Paso!", "Embiste a un kart con la sirena para que tenga un accidente o se caiga de la pista."),
            "crashes15": ("Nunca te rindas", "Gana una carrera de 150 cc a 250 cc a pesar de al menos %d accidentes." % CRASHES_N),
            "photo": ("Final turbo", "Adelanta para ganar en los últimos %d segundos de una carrera"
                      " con una lata turbo activa." % PHOTO_S),
            "hundred49": ("Cien contra %d" % ACH_OPP, "Consigue %d puntos en un campeonato de 250 cc contra %d"
                          " karts de la CPU,<br>sin otros ajustes propios." % (HUNDRED_POINTS, ACH_OPP)),
            "pros": ("Expertos", "Gana una carrera en 250 cc contra %d karts de la CPU<br>con la plantilla Expertos de Por piloto." % ACH_OPP),
            "david": ("David y Goliat", "Gana una carrera de campeonato con tamaño %d %% contra al menos %d karts"
                      " de la CPU, todos con tamaño %d %%." % (DAVID_DU, DAVID_MIN, DAVID_OPP)),
            "lvall": ("Todos los niveles", "Gana una medalla en cada uno de los %d niveles." % ACH_LISTS["lvall"]),
            "lv48": ("Coleccionista de oro", "Gana el oro en cada uno de los %d niveles." % ACH_LISTS["lv48"]),
            "lvmonth": ("Mes de oro", "Gana el oro en cada uno de los %d niveles de un mes." % ACH_LISTS["lvmonth"]),
            "drivers7": ("Todos al volante", "Marca un tiempo en contrarreloj con cada uno de los 7 pilotos,<br>todos en la misma pista y en la misma clase."),
            "mix10": ("Buena mezcla", "Termina desafíos con %d plantillas Mix distintas." % ACH_LISTS["mix10"])},
    "medals": ("Oro", "Plata", "Bronce"),
    "volumes": ("Volumen de la música", "Volumen de los efectos"),
    "ch_r_medals": ("Medalla de oro", "Medalla de plata", "Medalla de bronce"),
    "ch_r_none": "Sin medalla",
    "chars": ("Moorhuhn", "Lesshuhn", "Moorfrosch", "Pumpkin", "Muñeco", "Kröt", "Hank"),
    "new_row": "Pilotos mejorados", "karts_row": "Karts de la CPU",
    "items": "Objetos", "item_respawn": "Nueva caja", "item_special": "Objetos especiales",
    "item_respawn_info": "¿Cuánto tarda en volver una caja<br>después de que un kart la coja?<br>3 s: como en el juego.",
    "item_special_info": "¿Cada cuánto es especial un objeto, tres veces más fuerte?"
                         "<br>Es más grande, dura más o llega más lejos."
                         "<br>Vale para todos los karts. El tuyo brilla entonces en dorado.",
    "peritem_row": "Por objeto",
    "items_all_infos": ("¿Qué tamaño tienen bola viscosa, agujero negro, caja falsa y campo X?"
                        "<br>Los grandes también alcanzan más lejos.<br>100 %: como en el juego.",
                        "¿Cuánto tiempo detiene un impacto a un kart? Vale para misil guiado,"
                        "<br>bola viscosa, agujero negro, caja falsa y campo X.<br>100 %: como en el juego.",
                        "¿Cuánto duran sirena, escudo y lata turbo?"
                        "<br>100 %: como en el juego, 8 s, 15 s y 5 s."),
    "peritem_info": "No: lo que está debajo vale para todos los objetos."
                    "<br>Con plantilla: cada objeto tiene los valores de la plantilla elegida."
                    "<br>Intro muestra todas las plantillas.",
    "itml_title": "Plantillas por objeto",
    "item_names": ("Misil guiado", "Bola viscosa", "Sirena", "Escudo", "Agujero negro", "Caja falsa", "Campo X", "Lata turbo"),
    "itemd_cols": ("Cuota", "Especial", "Tamaño", "Duración", "Empuje", "Impacto", "Alcance", "En pista", "Velocidad"),
    "range_to": " a ",
    "itemd_heads": ("Cuota", "Especial", "Fuerzas"),
    "item_all": "Todos los objetos",
    "itemd_str": ("como en el juego", "cambiado"),
    "itemd_mixed": "mixto",
    "itemd_line_none": "todas las fuerzas como en el juego",
    "itemd_line_end": "Intro o clic: cambiar las fuerzas",
    "itemx_title": "Fuerzas: %s",
    "itemd_place": "puesto",
    "itemd_never": "Nunca",
    "itemd_info": ("¿Cada cuánto recibe un kart este objeto? Las cuotas son relativas,"
                   "<br>no hace falta que sumen 100. Con cuotas propias, el objeto ya no depende"
                   "<br>del puesto. Todas a 0 (puesto): como en el juego.",
                   "¿Cada cuánto es especial este objeto, tres veces más fuerte?"
                   "<br>En tanto por ciento, para todos los karts.",
                   "¿Qué tamaño tiene el objeto: hasta dónde alcanza, cómo de grande se ve?"
                   "<br>100 %: como en el juego.",
                   "¿Cuánto duran los objetos, en % de su propio tiempo?"
                   "<br>100 %: como en el juego, sirena 8 s, escudo 15 s, lata turbo 5 s.",
                   "¿Con qué fuerza empuja el objeto a tu kart?<br>100 %: como en el juego.",
                   "¿Cuánto tiempo detiene un impacto al kart?"
                   "<br>100 %: como en el juego, {} s, según el objeto y el piloto.",
                   "¿Hasta dónde vuela o busca el objeto?<br>100 %: como en el juego.",
                   "¿Cuánto tiempo se queda el objeto en la pista antes de desaparecer?"
                   "<br>Nunca: hasta que un kart lo pise, como en el juego.",
                   "¿Qué velocidad lleva el misil guiado?"
                   "<br>100 %: como en el juego. Nunca más lento que los karts."),
    "rocket_reach_info": "¿Hasta dónde vuela y busca el misil guiado?"
                         "<br>Con más alcance también es más grande."
                         "<br>100 %: como en el juego.",
    "itemd_time_info": ("¿Cuánto dura el objeto?<br>{} s: como en el juego.",
                        "¿Cuánto tiempo detiene un impacto al kart? Después sigue."
                        "<br>100 %: como en el juego, {} s, según el piloto."
                        "<br>Con más se queda quemado más tiempo.",
                        "¿Cuánto tiempo desaparece un kart que cae en el agujero negro?"
                        "<br>100 %: como en el juego, {} s, según el piloto.",
                        "¿Cuánto tiempo frena el campo X a un kart?<br>100 %: como en el juego, {} s."),
    "itml_names": {"ip_std": "Estándar", "ip_equal": "Todos iguales", "ip_attack": "Solo ataque",
                   "ip_speed": "Solo velocidad", "ip_strong": "Objetos fuertes", "ip_weak": "Objetos débiles",
                   "ip_chaos": "Caos", "ip_bigtraps": "Trampas grandes", "ip_longstop": "Parada larga",
                   "ip_shortstop": "Parada corta", "ip_trapchaos": "Caos de trampas",
                   "ip_lucky": "Bolsa sorpresa", "ip_jackpot": "Premio gordo", "ip_turbolotto": "Lotería turbo",
                   "ip_trapmix": "Mix de trampas",
                   "ip_rockets": "Lluvia de misiles", "ip_slime": "Batalla viscosa", "ip_holes": "Solo agujeros", "ip_smallbig": "Pequeño y matón", "ip_triple": "Pack triple"},
    "itml_info": {
        "changed": "Tus valores, aún sin guardar.<br>Editar, luego Guardar copia: un sitio propio.",
        "own": "Tu propia plantilla.<br>Con Editar la cambias y se guarda sola.",
        "ip_std": "Los objetos como en el juego:<br>sorteados según el puesto, cada fuerza al 100 %.",
        "ip_equal": "Todos los objetos con la misma frecuencia,<br>en cualquier puesto.",
        "ip_attack": "Solo misil guiado, bola viscosa, agujero negro,<br>caja falsa y campo X.",
        "ip_speed": "Solo sirena y lata turbo.",
        "ip_strong": "Cada fuerza al 400 %, solo Impacto al 200 %,<br>los objetos según el puesto.",
        "ip_weak": "Cada fuerza al 25 %,<br>los objetos según el puesto.",
        "ip_chaos": "Más objetos de ataque, 3 veces cada uno, 30 %<br>especiales (1 vez): grandes, rápidos, impactos cortos.",
        "ip_bigtraps": "Solo agujero negro, caja falsa y campo X,<br>cuatro veces más grandes.",
        "ip_longstop": "Solo misil guiado, bola viscosa, agujero negro,<br>caja falsa y campo X, con paradas el doble de largas.",
        "ip_shortstop": "Solo misil guiado, bola viscosa, agujero negro,<br>caja falsa y campo X, con paradas la mitad de largas.",
        "ip_trapchaos": "Agujero negro, caja falsa, campo X, 3 veces,<br>el doble de grandes, 70 % especiales (1 vez), impacto corto.",
        "ip_lucky": "50 % normales, 25 % la mitad de fuertes (azul),<br>25 % el doble (dorado), cada variante de 1 a 5 veces.",
        "ip_jackpot": "Los objetos como en el juego,<br>pero uno de cada diez es cuatro veces más fuerte (dorado).",
        "ip_turbolotto": "Solo sirena y lata turbo en cuatro<br>variantes: de la mitad de fuerte (azul) a cuatro veces (dorado).",
        "ip_trapmix": "Solo agujero negro, caja falsa y campo X:<br>normales, pequeños con impactos largos o grandes con cortos.",
        "ip_rockets": "80 % misiles guiados, de pequeños y ágiles<br>(3 veces) a enormes y rapidísimos, 20 % escudos.",
        "ip_slime": "Solo bolas viscosas en cinco variantes, de<br>pequeñas y rápidas (5 veces) a ocho veces más grandes (oro).",
        "ip_holes": "Solo agujeros negros de cinco tamaños por igual:<br>50 (5 veces), 100, 200 (3 veces), 300 y 400 %.",
        "ip_smallbig": "Solo objetos que paran un kart:<br>pequeños (azul) 4 veces más tiempo, grandes (oro) muy poco.",
        "ip_triple": "Los objetos como en el juego,<br>pero puedes usar cada uno tres veces."},
    "itml_heads": ("Propias", "Cuotas", "Fuerza", "Trampas"),
    "vars_head": "Variantes", "vars_line_end": "Intro o clic: cambiar las variantes",
    "vars_title": "Variantes: %s", "vars_normal": "Normal", "vars_special": "Especial", "vars_n": "Variante %d",
    "vars_del": "Borrar", "vars_new": "Nueva variante", "chg_vars": "%d variantes",
    "vars_look": "Icono", "vars_num": "Usos",
    "vname_info": "Intro o clic: un nombre propio para esta variante,<br>de hasta %d caracteres.",
    "vname_title": "Renombrar variante", "vname_prompt": "Nuevo nombre, hasta %d caracteres:<br>(déjalo vacío para: %%s)",
    "vars_info_share": "¿Cada cuánto sale esta variante? Las cuotas son relativas,"
                       "<br>no hace falta que sumen 100. Al lado está su parte en tanto por ciento.<br>Todas a 0: siempre %s.",
    "vars_info_num": "¿Cuántas veces puedes usar el objeto? Cada pulsación gasta uno,"
                     "<br>el icono de la carrera va contando. Una caja nueva sustituye el resto.",
    "vars_info_look": "Icono: %s<br>Así ves en la carrera que tienes esta variante.",
    "vars_info_del": "Borra esta variante.",
    "vars_info_new": "Otra variante con una cuota de %d, por lo demás como la última.<br>Puede haber cinco.",
    "vars_colors": ("sin color", "azul", "dorado"), "vars_sizes": ("pequeño", "tamaño normal", "grande"), "vars_look_std": "como en el juego",
    "routes_row": "Atajos", "routes_value": "atajos",
    "routes": ("Solo tú", "Rivales también"),
    "routes_info": "¿Quién toma atajos?<br>Solo tú: como en el juego."
                   "<br>Rivales también: en las últimas vueltas, menos veces en cabeza.",
    "startpos_row": "Puesto de salida", "startpos": ("según el puesto", "último"),
    "startpos_info": "¿Desde dónde sales en un campeonato?<br>Según el puesto: como en el juego."
                     "<br>Último: desde el último puesto en cada carrera.",
    "karts_info": "¿Cuántos karts de la CPU corren contigo?<br>6 (5 con dos jugadores): como en el juego. Más: con copias (Hank 2 ...)."
                  "<br>Al azar: de 1 a 49, distinto en cada campeonato.",
    "new_info": "¿Cuántos de los seis pilotos siguen la trazada aprendida?"
                "<br>Frenan antes de las curvas y se salen menos.<br>0: como en el juego. Las copias también: Hank 2 conduce como Hank.",
    "size_all_value": "tamaño %d %%",
    "size_all_info": "Vale para todos los karts, también el tuyo, en carreras contra la CPU.<br>Los grandes pesan más, los pequeños menos.",
    "perchar_row": "Por piloto",
    "perchar_info": "No: Ritmo, Pilotos mejorados y Tamaño, abajo, valen para todos."
                    "<br>Con plantilla: cada piloto tiene los valores de la plantilla elegida."
                    "<br>Intro muestra todas las plantillas.",
    "cp_equal": "Mismo ritmo", "cp_rival": "Rival", "cp_reverse": "Al revés", "cp_pros": "Expertos",
    "cp_giants": "Gigantes", "cp_dwarfs": "Enanos", "cp_david": "David y Goliat",
    "cp_snowmen": "Muñecos", "cp_chaos": "Caos", "cp_std": "Estándar",
    "cp_goliath": "Goliat", "cp_bullies": "Empujones", "cp_half": "Mitad y mitad", "cp_hens": "Duelo de gallinas", "cp_mouse": "Ratón y elefante",
    "figl_heads": ("Propias", "Ritmo", "Tamaño", "Pilotos"),
    "figl_info": {
        "changed": "Tus valores, aún sin guardar.<br>Editar, luego Guardar copia: un sitio propio.",
        "own": "Tu propia plantilla.<br>Con Editar la cambias y se guarda sola.",
        "cp_std": "Los rivales como en el juego:<br>el ritmo de la clase, tamaño 100 %.",
        "cp_equal": "Cada piloto a la velocidad máxima<br>del más rápido, en cada clase y cada tuning.",
        "cp_rival": "Muñeco va al 200 %,<br>los demás al ritmo del juego.",
        "cp_reverse": "Los lentos, rápidos, y los rápidos, lentos:<br>ritmo de 50 a 200 %.",
        "cp_pros": "Todos los pilotos al 150 % y mejorados.<br>Para el logro Expertos.",
        "cp_giants": "Karts de la CPU con tamaño 400 %,<br>tu kart como siempre.",
        "cp_dwarfs": "Karts de la CPU con tamaño 25 %,<br>tu kart como siempre.",
        "cp_david": "Karts de la CPU con tamaño 200 %%,<br>tu kart 50 %%. Para el logro"
                    "<br>David y Goliat con %d karts de la CPU o más." % DAVID_MIN,
        "cp_snowmen": "Solo Muñeco está activo:<br>todos los karts de la CPU son muñecos de nieve.",
        "cp_chaos": "Cada piloto con su propio tamaño<br>y su propio ritmo.",
        "cp_goliath": "Tu kart con tamaño 200 %,<br>los karts de la CPU solo 50 %.",
        "cp_bullies": "Karts de la CPU con tamaño 50 %, pero fuerza 200 %.<br>Tu kart, con tamaño normal y solo fuerza 50 %.",
        "cp_half": "Moorhuhn, Moorfrosch, Muñeco y Hank:<br>mejorados, ritmo y tamaño 120 %. Los demás como en el juego.",
        "cp_hens": "Solo Moorhuhn y Lesshuhn están activos:<br>todos los karts de la CPU son gallinas.",
        "cp_mouse": "Los rápidos, pequeños, y los lentos, grandes:<br>ritmo como en Al revés, tamaño de 50 a 200 %."},
    "chars_title": "Plantillas por piloto", "chars_heads": ("Ritmo", "Mejora"),
    "yesno": ("No", "Sí"),
    "char_tempo_info": "¿Qué ritmo tiene este piloto? Como Ritmo en Rivales.<br>Vale mientras Por piloto está activo.",
    "char_smart_info": "¿Sigue este piloto la trazada aprendida?<br>Vale mientras Por piloto está activo.",
    "chars_head_on": "Activo",
    "char_on_info": "¿Corre este piloto como kart de la CPU? También el tuyo.<br>Siempre queda un piloto activo."
                    "<br>Vale mientras Por piloto está activo.",
    "chars_head_size": "Tamaño", "size_du_name": "Tú",
    "chars_head_str": "Fuerza", "char_str_same": "Por tamaño",
    "char_str_info": "Peso en los choques. 100 %: como este piloto en el juego original.<br>Un kart fuerte aparta a los demás"
                     " y corre igual que antes.<br>Por tamaño: un kart el doble de grande es el doble de fuerte.",
    "str_du_info": "Peso de tu kart en los choques (con dos jugadores: ambos karts).<br>"
                   "100 %: como tu piloto en el juego original. El ritmo no cambia.<br>Por tamaño: un kart el doble de grande es el doble de fuerte.",
    "char_size_info": "Tamaño del kart de este piloto en tanto por ciento.<br>"
                      "Vale con Por piloto en carreras contra la CPU.",
    "size_du_info": "Tamaño de tu kart en tanto por ciento (con dos jugadores: ambos karts).<br>"
                    "Vale con Por piloto en carreras contra la CPU.",
    "opp_info": "Normal: hasta 150 cc 0 %, 200 cc 50 %, desde 250 cc 100 %"
                "<br>0 %: frenados como en el juego, 100 %: a todo gas como tú"
                "<br>más de 100 %: más potencia que tú, menos de 0 %: más lentos",
    "info": ("Relación de transmisión, como el factor de una clase:<br>más larga: más velocidad máxima."
             "<br>150 cc: 1.30, 200 cc: 1.47, 250 cc: 1.55",
             "Empuje del motor y cuánto de él pasan<br>los neumáticos a la pista."
             "<br>150 cc: 100 %, 200 cc: 150 %, 250 cc: 200 %",
             "Agarre de los neumáticos, de lado y en el sentido de la marcha.<br>Poco agarre: las ruedas patinan,"
             "<br>el kart derrapa. 100 %: el valor del piloto",
             "Masa del kart. Ligero: sale rápido, pero<br>con menos velocidad máxima."
             "<br>100 %: el valor del piloto",
             "Fuerza de frenado.<br>100 %: el valor del piloto",
             "Ángulo máximo de giro.<br>100 %: el valor del piloto",
             "Aprieta el kart contra la pista con la velocidad:<br>más agarre en las curvas,"
             " menos velocidad máxima.<br>100 %: el valor del piloto",
             "Gravedad de toda la carrera: todos los karts<br>y los objetos sueltos."
             "<br>100 %: como en el juego. Poca: saltos largos"),
}
GAME = {
    100: "Vuelta %d/3", 101: "Puesto %d", 102: "Tiempo", 103: "Vuelta", 104: "Récord", 110: "¡Sentido contrario!",
    120: "GO", 121: "1", 122: "2", 123: "3",
    130: "Pausa", 135: "Continuar", 136: "Reiniciar", 137: "Terminar carrera",
    147: "¡Has ganado!",
    200: "Menú principal", 201: "Modo de carrera", 202: "Récords", 203: "Ajustes", 204: "Créditos", 205: "Salir",
    210: "Ajustes", 217: "Volver",
    230: "¿Quieres salir del juego?", 231: "Sí, salir", 232: "No, seguir jugando",
    280: "Modo de carrera", 281: "Un jugador", 282: "Contrarreloj", 283: "Campeonato", 284: "Dos jugadores", 286: "Campeonato",
    287: "Volver", 290: "Resolución", 291: "Volver",
    300: "Elige piloto", 301: "Jugador 1", 302: "Jugador 2", 303: "OK", 304: "Volver",
    310: "Moorhuhn", 311: "Lesshuhn", 312: "Moorfrosch", 313: "Pumpkin", 314: "Muñeco", 315: "Kröt", 316: "Hank",
    320: "Elige pista", 321: "Mejores tiempos", 322: "Empezar carrera", 323: "Volver",
    330: "Clase", 331: "Elige clase", 332: "50 cc", 333: "100 cc", 334: "150 cc",
    340: "EJEMPLO", 341: "Volver", 350: "Elige campeonato", 353: "Empezar campeonato", 354: "Volver",
    400: "Moorhuhn X", 402: "Isla", 403: "Egipto", 404: "Fábrica", 405: "Mina", 406: "Castillo", 407: "Pantano",
    480: "Tu elección", 481: "Al azar", 482: "Campeonato 1", 483: "Campeonato 2",
    358: "Jugador 1", 359: "Jugador 2", 360: "Resultado", 361: "Vuelta 1: %s", 362: "Vuelta 2: %s", 363: "Vuelta 3: %s",
    364: "Total: %s", 367: "Seguir", 368: "Ganador",
    370: "Récords", 371: "Jugador", 372: "Total", 373: "Piloto", 374: "Fantasma", 375: "NUEVO", 376: "Repetir carrera",
    378: "Menú principal", 379: "Mejor vuelta", 380: "Puesto", 382: "FANTASMA", 383: "NUEVO",
    390: "Resultado de la pista", 391: "Repetir carrera", 392: "Seguir", 394: "Mejor vuelta",
    500: "Clasificación", 501: "Clasificación final", 502: "Pista siguiente", 503: "Menú principal", 504: "Seguir",
    510: "Nuevo récord", 511: "¡Has batido un récord!<br>¿Cómo te llamas?",
    512: "¡Nuevo récord del jugador 1!<br>¿Cómo te llamas?", 513: "¡Nuevo récord del jugador 2!<br>¿Cómo te llamas?", 514: "Seguir",
    520: "Récords", 521: "Elige una lista de récords", 522: "Contrarreloj", 523: "Campeonato", 524: "Volver",
    530: "Récords<br>Contrarreloj", 531: "Cargar fantasma", 532: "Volver", 533: "Puntos", 534: "Récords<br>Campeonato",
    569: "Seguir",
    570: "¡Aquí nadie conduce tan bien como tú!", 571: "¡Muy buena carrera!", 572: "¡Genial!", 573: "¡No ha estado mal!",
    574: "¡Puedes hacerlo mejor!", 575: "¿Te has dormido por el camino?", 576: "Mejor no hablemos de ello...",
}
ROLES = ("Editora", "Idea del juego", "Concepto", "Dirección del proyecto", "Sonido", "Control de calidad", "Programación en línea", "Diseño web",
         "Diseño de la caja", "Manual", "Maquetación", "Desarrollo", "Programación", "Gráficos de las pistas", "Personajes y gráficos de las pistas",
         "Animación de los personajes", "Juego y pistas", "Pistas", "Gestión del proyecto", "Pruebas beta", "Al volante")
END = "¡Gracias por jugar!"
