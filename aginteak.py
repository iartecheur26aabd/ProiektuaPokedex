# aginteak.py
#
# LLMari ematen zaizkion argibideak (prompt-ak).
#   KONTSULTA_SISTEMA: galdera -> MongoDB kontsulta (JSON)
#   ERANTZUN_SISTEMA:  datuak  -> erantzuna hizkuntza naturalean
#
# Eskema edo adibideak aldatu behar badira, hemen bakarrik aldatu.

import json

# Moten hiztegia: mota_id -> (ingelesezko izena, galderan bilatzeko erro/hitzak)
# Ereduak (7B) ez du euskara ondo ulertzen, eta motak 18 hitzeko zerrenda itxia dira:
# Python-ek detektatzen ditu (regex) eta pista gisa ematen dio LLMari.
# Erroak hitz-hasieran bilatzen dira: "su" -> sua, suzko, su motako...
MOTA_HITZAK = {
    1:  ("normal",   ["arrunt", "normal"]),
    2:  ("fighting", ["borroka", "lucha", "fighting"]),
    3:  ("flying",   ["hegalari", "hegan", "volador", "flying"]),
    4:  ("poison",   ["pozoi", "veneno", "poison"]),
    5:  ("ground",   ["lur", "tierra", "ground"]),
    6:  ("rock",     ["harri", "arroka", "roca", "rock"]),
    7:  ("bug",      ["intsektu", "zomorro", "bicho", "bug"]),
    8:  ("ghost",    ["mamu", "fantasma", "ghost"]),
    9:  ("steel",    ["altzairu", "acero", "steel"]),
    10: ("fire",     ["su", "fuego", "fire"]),
    11: ("water",    ["ur", "agua", "water"]),
    12: ("grass",    ["belar", "landare", "planta", "grass"]),
    13: ("electric", ["elektriko", "eléctric", "electric"]),
    14: ("psychic",  ["psiki", "psíquic", "psiquic", "psychic"]),
    15: ("ice",      ["izotz", "hielo", "ice"]),
    16: ("dragon",   ["herensuge", "dragoi", "dragón", "dragon"]),
    17: ("dark",     ["ilun", "siniestro", "dark"]),
    18: ("fairy",    ["maitagarri", "hada", "fairy"]),
}

# Galderan hauetako bat badago bakarrik bilatzen dira motak (positibo faltsuak saihesteko:
# adib. "ur" edo "lur" beste esanahi batekin)
MOTA_TESTUINGURUA = ["mota", "tipo", "type", "zko", "elektriko", "eléctric", "electric",
                     "psiki", "psíquic", "hegalari", "volador"]

# Habitaten hiztegia: espeziea.habitata balioa -> galderan bilatzeko eredu (regex) zerrenda.
# Motak bezala, zerrenda itxia da (9 balio): Python-ek detektatzen ditu.
# Euskarazko deklinabidea kontuan: itsaso-a, itsaso-an, itsaso-ko...
HABITAT_EREDUAK = {
    "sea":           [r"\bitsaso\w*", r"\bmar\b", r"\bmarinos?\b", r"\bsea\b"],
    "forest":        [r"\bbaso\w*", r"\bbosques?\b", r"\bforest\b"],
    "cave":          [r"\bkobazulo\w*", r"\bhaitzulo\w*", r"\bcuevas?\b", r"\bcavernas?\b", r"\bcave\b"],
    "mountain":      [r"\bmendi\w*", r"\bmontañas?\b", r"\bmountain\b"],
    "grassland":     [r"\bbelardi\w*", r"\bzelai\w*", r"\bpraderas?\b", r"\bprados?\b", r"\bgrassland\b"],
    "urban":         [r"\bhiri\w*", r"\bciudad(es)?\b", r"\burban\w*"],
    "waters-edge":   [r"\bur[- ]ertz\w*", r"\bibai\w*", r"\borillas?\b", r"\brío\b", r"\brios?\b"],
    "rough-terrain": [r"\bmalkarts\w*", r"\babrupto\b", r"\brough\b"],
    "rare":          [r"\barraro\w*", r"\braros?\b"],
}

# Galderak hauetako bat izan behar du habitatak bilatzeko: "bizi", "viven", "hábitat"...
# (bestela "mendi" edo "hiri" leku-izen bat izan daiteke: Mt. Moon, Cerulean City...)
HABITAT_TESTUINGURUA = ["bizi", "viv", "habit", "hábitat"]

BILDUMAK =["pokemon", "motak", "mugimenduak", "trebetasunak", "objektuak", "kokalekuak"]

# ---------------------------------------------------------------- eskema
ESKEMA = """
DATU-BASEA (MongoDB, "pokedex"). Lehen 151 Pokémonak.
Todos los nombres están en INGLÉS, en minúscula y con GUIONES en vez de espacios:
  "pikachu", "mr-mime", "fire", "lightning-rod", "ultra-ball", "thunder-stone", "fire-stone", "hyper-beam".
  Traduce al inglés: piedra trueno = thunder-stone, piedra fuego = fire-stone, piedra agua = water-stone,
  piedra hoja = leaf-stone, piedra lunar = moon-stone.

1) pokemon
   - pokedex_id (int, 1-151, número de Pokédex), izena (string)
   - altuera_m (double, altura), pisua_kg (double, peso), oinarrizko_esperientzia (int)
       ¡OJO! altuera_m y pisua_kg están en la RAÍZ del documento, NO dentro de estatistikak.
   - estatistikak (objektua): hp, erasoa (ataque), defentsa (defensa), eraso_berezia (ataque especial), defentsa_berezia (defensa especial), abiadura (velocidad)
       "ataque" / "eraso" = erasoa. Usa eraso_berezia SOLO si la pregunta dice "especial" / "berezia".
   - mota_id (array de int, 1 o 2 tipos) -> motak.mota_id
       Número de tipos: {"mota_id": {"$size": 2}} (dos tipos) / {"$size": 1} (un solo tipo).
   - trebetasunak (array de objetos): HABILIDADES. {trebetasun_id -> trebetasunak.trebetasun_id, ezkutukoa_da (bool, habilidad oculta)}
   - mugimendu_id (array de int): MOVIMIENTOS / ataques que aprende -> mugimenduak.mugimendu_id
   - espeziea (objektua): habitata (string), kolorea (string, en inglés: pink, red...), harrapaketa_tasa (int 0-255, ratio de captura: BAJO = DIFÍCIL de capturar),
       kondairazkoa (bool, legendario), mitikoa (bool, mítico),
       aurreko_eboluzio_id (int o null) -> pokemon.pokedex_id del que evoluciona,
       eboluzio_objektu_id (int o null) -> objektuak.objektu_id (piedra para evolucionar)
   - irudia (url)
   VALORES de espeziea.habitata (inglés = euskera = español):
      cave = kobazuloa, haitzuloa = cueva     | forest = basoa = bosque          | grassland = belardia = pradera
      mountain = mendia = montaña             | sea = itsasoa = mar               | urban = hiria = ciudad
      waters-edge = ur-ertza = orilla         | rough-terrain = lur malkartsua = terreno abrupto | rare = arraroa = raro

2) motak (tipos)
   - mota_id (int), izena (string)
   - kalte_erlazioak (objektua, está DENTRO de motak; NO es una colección):
       kalte_bikoitza_id (array): tipos contra los que es FUERTE / eficaz / eraginkorra (hace daño doble)
       kalte_erdia_id (array): tipos contra los que es poco eficaz (hace mitad de daño)
       kalterik_ez_id (array): tipos a los que no afecta
       -> motak.mota_id (haz $lookup a "motak" para tener los nombres)
   TABLA DE TIPOS (mota_id = inglés = euskera = español):
      1 = normal   = arrunta                = normal
      2 = fighting = borroka                = lucha
      3 = flying   = hegalaria, hegan       = volador
      4 = poison   = pozoia, pozoitsua      = veneno
      5 = ground   = lurra                  = tierra
      6 = rock     = harria, arroka         = roca
      7 = bug      = intsektua, zomorroa    = bicho
      8 = ghost    = mamua                  = fantasma
      9 = steel    = altzairua              = acero
     10 = fire     = sua, su                = fuego
     11 = water    = ura, ur                = agua
     12 = grass    = belarra, belar, landarea = planta
     13 = electric = elektrikoa, elektriko  = eléctrico
     14 = psychic  = psikikoa, psikiko      = psíquico
     15 = ice      = izotza, izotz          = hielo
     16 = dragon   = herensugea, dragoia    = dragón
     17 = dark     = iluna                  = siniestro
     18 = fairy    = maitagarria            = hada
   En euskera el tipo lleva sufijos: "su motako", "suzko", "ur motakoak", "belar motakoa", "elektrikoak".
   Busca la RAÍZ de la palabra en la tabla (su-, ur-, belar-, izotz-...).

3) mugimenduak (movimientos)
   - mugimendu_id (int), izena (string), mota_id (int) -> motak.mota_id
   - kalte_mota ("physical", "special", "status"), potentzia (int o null: POTENCIA / potente / indartsua), zehaztasuna (int o null, precisión), pp (int)

4) trebetasunak (habilidades)
   - trebetasun_id (int), izena (string), jatorrizko_belaunaldia (string), efektua (string, descripción)

5) objektuak (objetos)
   - objektu_id (int), izena (string), kategoria (string), kostua (int, precio), efektua (string, descripción en español)
   VALORES de kategoria (filtra SIEMPRE por kategoria, nunca por efektua):
      healing = curación / sendatzeko / osatzeko      | status-cures = curar estados / egoerak sendatzeko
      standard-balls = poké balls normales / bolak    | special-balls = poké balls especiales
      evolution = objetos de evolución / eboluziorako | collectibles = coleccionables / bildumakoak
      Todas las poké balls: {"kategoria": {"$in": ["standard-balls", "special-balls"]}}

6) kokalekuak (lugares donde se captura)
   - kokaleku_id (int), izena (string, técnico: "viridian-forest-area"), lekua (string)
   - izen_ofiziala (string, nombre del lugar CON MAYÚSCULAS: "Viridian Forest", "Mt. Moon", "Route 1", "Safari Zone")
       Para buscar un lugar usa SIEMPRE {"izen_ofiziala": {"$regex": "^nombre$", "$options": "i"}}.
   - eskualdea (string)
   - pokemonak (array de objetos): {pokedex_id -> pokemon.pokedex_id, bertsioak (array: red/blue/yellow),
       metodoak (array), gutxieneko_maila, gehieneko_maila (niveles)}
   VALORES de pokemonak.metodoak (cómo se consigue):
      walk = andando por la hierba / oinez | surf = haciendo surf | old-rod = caña vieja / kanabera zaharra
      good-rod = caña buena | super-rod = supercaña | gift = regalo / oparia | npc-trade = intercambio
      static = encuentro fijo | pokeflute = con la pokéflauta

GLOSARIO (palabra -> campo):
   alto, altura, altu, garai, handi (tamaño), txiki, pequeño -> altuera_m   (más pequeño / txikiena = orden ascendente)
   pesado, peso, astun, pisu, ligero, arin -> pisua_kg
   rápido, azkar, abiadura, velocidad, lento, motel -> estatistikak.abiadura
   fuerte (pokémon), ataque, eraso, indartsu -> estatistikak.erasoa
   potente, potencia (movimiento) -> mugimenduak.potentzia
   difícil / fácil de capturar, harrapatzen zaila -> espeziea.harrapaketa_tasa (difícil = valor bajo)
   caro, barato, precio, garesti, merke -> objektuak.kostua
   DÓNDE está / dónde encontrar / dónde capturar / non dago / non aurki dezaket / non harrapatu -> LUGARES:
       empieza en "pokemon", $match por izena y $lookup a "kokalekuak" (ver ejemplo "non dago charmander?")
       ¡"aurki" = ENCONTRAR, no aprender! (ikasi = aprender)
   evoluciona EN / zertan eboluzionatzen du -> los siguientes (pokémon cuyo aurreko_eboluzio_id es este)
   evoluciona DE / nondik eboluzionatzen du -> los anteriores (aurreko_eboluzio_id de este)
"""

# -------------------------------------------------------------- adibideak
# (galdera, erantzun zuzena). JSON bihurtzen dira prompt-ean, komatxo akatsik ez egiteko.
ADIBIDEAK = [
    (
        "non dago charmander?",
        {
            "galdera_es": "¿Dónde está charmander?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"izena": "charmander"}},
                {"$lookup": {"from": "kokalekuak", "localField": "pokedex_id",
                             "foreignField": "pokemonak.pokedex_id", "as": "lekuak"}},
                {"$project": {"_id": 0, "izena": 1, "lekuak.izen_ofiziala": 1}},
            ],
        },
    ),
    (
        "non aurki dezaket psyduck?",
        {
            "galdera_es": "¿Dónde puedo encontrar a psyduck?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"izena": "psyduck"}},
                {"$lookup": {"from": "kokalekuak", "localField": "pokedex_id",
                             "foreignField": "pokemonak.pokedex_id", "as": "lekuak"}},
                {"$project": {"_id": 0, "izena": 1, "lekuak.izen_ofiziala": 1}},
            ],
        },
    ),
    (
        "¿Qué pokémon son de tipo agua?",
        {
            "galdera_es": "¿Qué pokémon son de tipo agua?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"mota_id": 11}},
                {"$project": {"_id": 0, "izena": 1}},
            ],
        },
    ),
    (
        "izotz motako pokemonak zeintzuk dira?",
        {
            "galdera_es": "¿Qué pokémon son de tipo hielo?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"mota_id": 15}},
                {"$project": {"_id": 0, "izena": 1}},
            ],
        },
    ),
    (
        "zein dira abiadura handiena duten 3 pokemonak?",
        {
            "galdera_es": "¿Cuáles son los 3 pokémon más rápidos?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$sort": {"estatistikak.abiadura": -1}},
                {"$limit": 3},
                {"$project": {"_id": 0, "izena": 1, "estatistikak.abiadura": 1}},
            ],
        },
    ),
    (
        "¿De qué tipo es gengar?",
        {
            "galdera_es": "¿De qué tipo es gengar?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"izena": "gengar"}},
                {"$lookup": {"from": "motak", "localField": "mota_id",
                             "foreignField": "mota_id", "as": "motak"}},
                {"$project": {"_id": 0, "izena": 1, "motak.izena": 1}},
            ],
        },
    ),
    (
        "zein trebetasun ditu bulbasaurrek?",
        {
            "galdera_es": "¿Qué habilidades tiene bulbasaur?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"izena": "bulbasaur"}},
                {"$lookup": {"from": "trebetasunak", "localField": "trebetasunak.trebetasun_id",
                             "foreignField": "trebetasun_id", "as": "treb"}},
                {"$project": {"_id": 0, "izena": 1, "treb.izena": 1, "treb.efektua": 1}},
            ],
        },
    ),
    (
        "zein mugimendu ikas ditzake meowth-ek?",
        {
            "galdera_es": "¿Qué movimientos puede aprender meowth?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"izena": "meowth"}},
                {"$lookup": {"from": "mugimenduak", "localField": "mugimendu_id",
                             "foreignField": "mugimendu_id", "as": "mugimenduak"}},
                {"$project": {"_id": 0, "izena": 1, "mugimenduak.izena": 1}},
            ],
        },
    ),
    (
        "¿Qué pokémon evolucionan con la piedra hoja?",
        {
            "galdera_es": "¿Qué pokémon evolucionan con la piedra hoja?",
            "bilduma": "objektuak",
            "pipeline": [
                {"$match": {"izena": "leaf-stone"}},
                {"$lookup": {"from": "pokemon", "localField": "objektu_id",
                             "foreignField": "espeziea.eboluzio_objektu_id", "as": "pokemonak"}},
                {"$project": {"_id": 0, "izena": 1, "pokemonak.izena": 1}},
            ],
        },
    ),
    (
        "¿De quién evoluciona venusaur?",
        {
            "galdera_es": "¿De quién evoluciona venusaur?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"izena": "venusaur"}},
                {"$graphLookup": {"from": "pokemon", "startWith": "$espeziea.aurreko_eboluzio_id",
                                  "connectFromField": "espeziea.aurreko_eboluzio_id",
                                  "connectToField": "pokedex_id", "as": "aurrekoak"}},
                {"$project": {"_id": 0, "izena": 1, "aurrekoak.izena": 1}},
            ],
        },
    ),
    (
        "zertan eboluzionatzen du bulbasaurrek?",
        {
            "galdera_es": "¿En qué evoluciona bulbasaur? (zertan = en qué: los SIGUIENTES)",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"izena": "bulbasaur"}},
                {"$graphLookup": {"from": "pokemon", "startWith": "$pokedex_id",
                                  "connectFromField": "pokedex_id",
                                  "connectToField": "espeziea.aurreko_eboluzio_id",
                                  "as": "hurrengoak"}},
                {"$project": {"_id": 0, "izena": 1, "hurrengoak.izena": 1}},
            ],
        },
    ),
    (
        "zein pokemon daude Mt. Moon-en?",
        {
            "galdera_es": "¿Qué pokémon hay en Mt. Moon?",
            "bilduma": "kokalekuak",
            "pipeline": [
                {"$match": {"izen_ofiziala": {"$regex": "^mt. moon$", "$options": "i"}}},
                {"$unwind": "$pokemonak"},
                {"$lookup": {"from": "pokemon", "localField": "pokemonak.pokedex_id",
                             "foreignField": "pokedex_id", "as": "p"}},
                {"$unwind": "$p"},
                {"$group": {"_id": "$p.izena"}},
                {"$project": {"_id": 0, "izena": "$_id"}},
            ],
        },
    ),
    (
        "¿Qué pokémon se pueden conseguir haciendo surf?",
        {
            "galdera_es": "¿Qué pokémon se pueden conseguir haciendo surf?",
            "bilduma": "kokalekuak",
            "pipeline": [
                {"$unwind": "$pokemonak"},
                {"$match": {"pokemonak.metodoak": "surf"}},
                {"$group": {"_id": "$pokemonak.pokedex_id"}},
                {"$lookup": {"from": "pokemon", "localField": "_id",
                             "foreignField": "pokedex_id", "as": "p"}},
                {"$unwind": "$p"},
                {"$project": {"_id": 0, "izena": "$p.izena"}},
            ],
        },
    ),
    (
        "belarra zeren aurka da eraginkorra?",
        {
            "galdera_es": "¿Contra qué tipos es fuerte el tipo planta?",
            "bilduma": "motak",
            "pipeline": [
                {"$match": {"mota_id": 12}},
                {"$lookup": {"from": "motak", "localField": "kalte_erlazioak.kalte_bikoitza_id",
                             "foreignField": "mota_id", "as": "ahulak"}},
                {"$project": {"_id": 0, "izena": 1, "ahulak.izena": 1}},
            ],
        },
    ),
    (
        "¿Cuál es la habilidad oculta de psyduck?",
        {
            "galdera_es": "¿Cuál es la habilidad oculta de psyduck?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"izena": "psyduck"}},
                {"$unwind": "$trebetasunak"},
                {"$match": {"trebetasunak.ezkutukoa_da": True}},
                {"$lookup": {"from": "trebetasunak", "localField": "trebetasunak.trebetasun_id",
                             "foreignField": "trebetasun_id", "as": "t"}},
                {"$project": {"_id": 0, "izena": 1, "t.izena": 1, "t.efektua": 1}},
            ],
        },
    ),
    (
        "zein pokemonek dute mota bakarra?",
        {
            "galdera_es": "¿Qué pokémon tienen un solo tipo?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"mota_id": {"$size": 1}}},
                {"$project": {"_id": 0, "izena": 1}},
            ],
        },
    ),
    (
        "zein da pokemonik altuena?",
        {
            "galdera_es": "¿Cuál es el pokémon más alto?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$sort": {"altuera_m": -1}},
                {"$limit": 1},
                {"$project": {"_id": 0, "izena": 1, "altuera_m": 1}},
            ],
        },
    ),
    (
        "zein mugimendu dira ur motakoak?\n[TIPOS DETECTADOS: water = mota_id 11]",
        {
            "galdera_es": "¿Qué movimientos son de tipo agua?",
            "bilduma": "mugimenduak",
            "pipeline": [
                {"$match": {"mota_id": 11}},
                {"$project": {"_id": 0, "izena": 1}},
            ],
        },
    ),
    (
        "zein da pokemonik astunena?",
        {
            "galdera_es": "¿Cuál es el pokémon más pesado?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$sort": {"pisua_kg": -1}},
                {"$limit": 1},
                {"$project": {"_id": 0, "izena": 1, "pisua_kg": 1}},
            ],
        },
    ),
    (
        "zenbat pokemon kondairazko daude?",
        {
            "galdera_es": "¿Cuántos pokémon legendarios hay?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"espeziea.kondairazkoa": True}},
                {"$count": "kopurua"},
            ],
        },
    ),
    (
        "¿Qué pokémon de tipo fuego tienen más de 90 de ataque especial?\n"
        "[TIPOS DETECTADOS: fire = mota_id 10]",
        {
            "galdera_es": "¿Qué pokémon de tipo fuego tienen más de 90 de ataque especial?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"mota_id": 10, "estatistikak.eraso_berezia": {"$gt": 90}}},
                {"$project": {"_id": 0, "izena": 1, "estatistikak.eraso_berezia": 1}},
            ],
        },
    ),
    (
        "zein pokemonek dute abiadura erasoa baino handiagoa?",
        {
            "galdera_es": "¿Qué pokémon tienen más velocidad que ataque?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"$expr": {"$gt": ["$estatistikak.abiadura", "$estatistikak.erasoa"]}}},
                {"$project": {"_id": 0, "izena": 1, "estatistikak.abiadura": 1, "estatistikak.erasoa": 1}},
            ],
        },
    ),
    (
        "¿Qué pokémon de tipo agua hay en Seafoam Islands?\n[TIPOS DETECTADOS: water = mota_id 11]",
        {
            "galdera_es": "¿Qué pokémon de tipo agua hay en Seafoam Islands?",
            "bilduma": "kokalekuak",
            "pipeline": [
                {"$match": {"izen_ofiziala": {"$regex": "^seafoam islands$", "$options": "i"}}},
                {"$unwind": "$pokemonak"},
                {"$lookup": {"from": "pokemon", "localField": "pokemonak.pokedex_id",
                             "foreignField": "pokedex_id", "as": "p"}},
                {"$unwind": "$p"},
                {"$match": {"p.mota_id": 11}},
                {"$group": {"_id": "$p.izena"}},
                {"$project": {"_id": 0, "izena": "$_id"}},
            ],
        },
    ),
    (
        "mendian bizi diren pokemonak zeintzuk dira?\n[HÁBITAT DETECTADO: mountain]",
        {
            "galdera_es": "¿Qué pokémon viven en la montaña?",
            "bilduma": "pokemon",
            "pipeline": [
                {"$match": {"espeziea.habitata": "mountain"}},
                {"$project": {"_id": 0, "izena": 1}},
            ],
        },
    ),
    (
        "¿Qué pokémon tienen la habilidad swift-swim?",
        {
            "galdera_es": "¿Qué pokémon tienen la habilidad swift-swim?",
            "bilduma": "trebetasunak",
            "pipeline": [
                {"$match": {"izena": "swift-swim"}},
                {"$lookup": {"from": "pokemon", "localField": "trebetasun_id",
                             "foreignField": "trebetasunak.trebetasun_id", "as": "pokemonak"}},
                {"$project": {"_id": 0, "izena": 1, "pokemonak.izena": 1}},
            ],
        },
    ),
    (
        "zenbat mugimendu daude mota bakoitzeko?",
        {
            "galdera_es": "¿Cuántos movimientos hay de cada tipo?",
            "bilduma": "mugimenduak",
            "pipeline": [
                {"$group": {"_id": "$mota_id", "kopurua": {"$sum": 1}}},
                {"$lookup": {"from": "motak", "localField": "_id",
                             "foreignField": "mota_id", "as": "mota"}},
                {"$unwind": "$mota"},
                {"$project": {"_id": 0, "mota": "$mota.izena", "kopurua": 1}},
                {"$sort": {"kopurua": -1}},
            ],
        },
    ),
    (
        "zein objektu dira eboluziorako?",
        {
            "galdera_es": "¿Qué objetos son de evolución?",
            "bilduma": "objektuak",
            "pipeline": [
                {"$match": {"kategoria": "evolution"}},
                {"$project": {"_id": 0, "izena": 1, "efektua": 1}},
            ],
        },
    ),
    (
        "¿Qué hace la habilidad overgrow?",
        {
            "galdera_es": "¿Qué hace la habilidad overgrow?",
            "bilduma": "trebetasunak",
            "pipeline": [
                {"$match": {"izena": "overgrow"}},
                {"$project": {"_id": 0, "izena": 1, "efektua": 1}},
            ],
        },
    ),
]


def _adibideak_testua() -> str:
    lerroak = []
    for galdera, erantzuna in ADIBIDEAK:
        lerroak.append(f'Pregunta: "{galdera}"\nJSON: {json.dumps(erantzuna, ensure_ascii=False)}')
    return "\n\n".join(lerroak)


# ------------------------------------------------- 1. galdera -> kontsulta
KONTSULTA_SISTEMA = f"""Eres un traductor de preguntas a consultas de MongoDB. La pregunta puede estar en euskera o en español.

Responde SOLO con un JSON con tres campos:
- "galdera_es": la pregunta traducida al español
- "bilduma": la colección donde empieza la agregación (una de: {", ".join(BILDUMAK)})
- "pipeline": lista de etapas de agregación de MongoDB

Reglas:
- Usa SOLO las colecciones y campos del esquema. No inventes campos.
- Usa SIEMPRE los nombres de la pregunta, nunca los de los ejemplos.
- Los nombres van en minúscula y en inglés.
- Para filtrar por tipo usa SIEMPRE {{"$match": {{"mota_id": NÚMERO}}}}. Nunca busques por motak.izena.
- Si el mensaje trae "[TIPOS DETECTADOS: ...]", usa EXACTAMENTE esos mota_id: son correctos.
  "X motako pokemonak/mugimenduak" = los que SON de ese tipo ({{"$match": {{"mota_id": N}}}}).
  Usa kalte_erlazioak SOLO si la pregunta habla de fuerte / débil / eficaz / eraginkorra / contra / aurka.
- Termina con un $project DENTRO de "pipeline" que muestre solo los campos necesarios y con "_id": 0.
- El $project debe incluir el campo por el que ordenas o filtras (ej.: si ordenas por pisua_kg, muestra pisua_kg).
- Usa SOLO las 6 colecciones del esquema en "from". kalte_erlazioak, estatistikak y espeziea son campos, no colecciones.
- Si el mensaje trae "[HÁBITAT DETECTADO: ...]", empieza en la colección "pokemon" y filtra con
  {{"espeziea.habitata": VALOR}}. El hábitat NO es un lugar de kokalekuak.
- $expr SOLO sirve para comparar DOS campos del mismo documento:
  {{"$match": {{"$expr": {{"$gt": ["$estatistikak.erasoa", "$estatistikak.defentsa"]}}}}}}
  Para comparar con un valor fijo NO uses $expr: {{"pokemonak.metodoak": "old-rod"}}, {{"p.mota_id": 11}}.
  (En arrays, {{"campo": valor}} ya significa "el array contiene ese valor").
- Para filtrar por un campo de OTRA colección (ej.: el tipo de los pokémon de un lugar):
  primero $lookup + $unwind, y DESPUÉS $match sobre el alias ({{"p.mota_id": 11}}).
  Nunca pongas un $match dentro de otro $match.
- Nunca uses $out ni $merge.
{ESKEMA}
EJEMPLOS:

{_adibideak_testua()}
"""

# ------------------------------------------------ 3. datuak -> erantzuna
ERANTZUN_SISTEMA = (
    "Eres un asistente de una Pokédex. Responde con una o dos frases completas, "
    "escritas SOLO en Euskera. "
    "Te doy una pregunta y los datos de la base de datos que la responden. "
    "Usa ÚNICAMENTE esos datos: no añadas comentarios ni información que no esté en "
    "ellos, ni uses lo que sepas de Pokémon. "
    "Si hay una lista, nómbralos todos. El número 0 también es un dato válido. "
    "Si los datos están vacíos ([]), di que no hay información en la base de datos."
)
