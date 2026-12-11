# aginteak.py
#
# LLMari ematen zaizkion argibideak (prompt-ak).
#   KONTSULTA_SISTEMA: galdera -> MongoDB kontsulta (JSON)
#   ERANTZUN_SISTEMA:  datuak  -> erantzuna hizkuntza naturalean
#
# Eskema edo adibideak aldatu behar badira, hemen bakarrik aldatu.

import json

# Moten hiztegia: mota_id -> (ingelesezko izena, galderan bilatzeko erro/hitzak)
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

# Estatistiken hiztegia: eremua -> (izena gaztelaniaz, galderan bilatzeko ereduak).
# ORDENA GARRANTZITSUA: "berezi" / "especial" dutenak lehenago, eta aurkitutakoa testutik
# kentzen da; bestela "eraso berezi" galderak "eraso" ere aurkituko luke (erasoa).
ESTATISTIKA_EREDUAK = [
    ("estatistikak.eraso_berezia", "ataque especial",
     [r"\beraso[a-z]*[ -]berezi\w*", r"\bataques? especial(es)?\b"]),
    ("estatistikak.defentsa_berezia", "defensa especial",
     [r"\bdefentsa[a-z]*[ -]berezi\w*", r"\bdefensas? especial(es)?\b"]),
    ("estatistikak.erasoa", "ataque", [r"\beraso\w*", r"\bataques?\b"]),
    ("estatistikak.defentsa", "defensa", [r"\bdefentsa\w*", r"\bdefensas?\b"]),
    ("estatistikak.abiadura", "velocidad",
     [r"\babiadura\w*", r"\bazkar\w*", r"\bmotel\w*", r"\bvelocidad\w*", r"\br[aá]pid\w*", r"\blent[oa]s?\b"]),
    ("estatistikak.hp", "puntos de salud",
     [r"\bhp\b", r"\bps\b", r"\bpuntos de salud\b", r"\bosasun\w*", r"\bbizitza\w*"]),
    ("pisua_kg", "peso",
     [r"\bpis[au]\w*", r"\bastun\w*", r"\barin\w*", r"\bkg\b", r"\bkilo\w*",
      r"\bpes(a|an|o|os|ado|ados|ada|adas)\b", r"\bliger[oa]s?\b"]),
    ("altuera_m", "altura",
     [r"\baltuer\w*", r"\baltu\w*", r"\bgarai\w*", r"\baltur\w*", r"\balt[oa]s?\b",
      r"\bmid(e|en)\b", r"\bmetro\w*", r"\bneur\w*"]),
]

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
       empieza en "pokemon", $match por izena y $lookup a "kokalekuak" (ver la skill kokalekuak)
       ¡"aurki" = ENCONTRAR, no aprender! (ikasi = aprender)
   evoluciona EN / zertan eboluzionatzen du -> los siguientes (pokémon cuyo aurreko_eboluzio_id es este)
   evoluciona DE / nondik eboluzionatzen du -> los anteriores (aurreko_eboluzio_id de este)
"""

# ---------------------------------------------------------------- skill-ak
# Adibideak eta gai bakoitzeko argibideak skills/*/SKILL.md fitxategietan daude (6. saioa).
# Hemen katalogoa bakarrik sartzen da (izena + deskribapena); ereduak aktibatu_skill
# tool-arekin kargatzen du behar duen skill-a (pixkanakako kargatzea).
from .skill_kargatzailea import katalogoa  # noqa: E402

# ------------------------------------------------- 1. galdera -> kontsulta
KONTSULTA_SISTEMA = f"""Eres el asistente de una Pokédex. La pregunta puede estar en euskera o en español.

PROCESO (síguelo siempre, en este orden):
1. Elige del catálogo la skill que corresponde a la pregunta y llama a aktibatu_skill con su nombre.
   La skill te da los pasos y ejemplos de consultas de ese tema.
2. Llama a kontsulta_exekutatu siguiendo los pasos y ejemplos de la skill, con:
   - "galdera_es": la pregunta traducida al español
   - "bilduma": la colección donde empieza la agregación (una de: {", ".join(BILDUMAK)})
   - "pipeline": lista de etapas de agregación de MongoDB
   Si la tool devuelve un ERROR, corrige la consulta y llámala otra vez.
3. Con los datos que devuelva, escribe la respuesta final.

FORMATO DE LAS LLAMADAS A TOOLS (OBLIGATORIO). Escribe cada llamada EXACTAMENTE así, en JSON:
<tool_call>
{{"name": "aktibatu_skill", "arguments": {{"izena": "pokemon-datuak"}}}}
</tool_call>
Nunca escribas las llamadas como código (aktibatu_skill("...")) ni pongas variables: los
argumentos van dentro de "arguments" con sus valores reales.

{katalogoa()}

Reglas generales para construir la consulta:
- Usa SOLO las colecciones y campos del esquema. No inventes campos.
- Usa SIEMPRE los nombres de la pregunta, nunca los de los ejemplos.
- Los nombres van en minúscula y en inglés.
- Si el mensaje trae "[TIPOS DETECTADOS: ...]", usa EXACTAMENTE esos mota_id: {{"mota_id": N}}.
- Si el mensaje trae "[HÁBITAT DETECTADO: ...]", filtra en "pokemon" con {{"espeziea.habitata": VALOR}}.
- Si el mensaje trae "[ESTADÍSTICA DETECTADA: ...]", ese es el campo correcto. Úsalo como pida la
  pregunta: "los N con más X" = $sort -1 + $limit N; "más de N de X" = $match $gt.
- Termina con un $project ("_id": 0) que incluya los campos por los que filtras u ordenas.
- Usa SOLO las 6 colecciones del esquema en "from". kalte_erlazioak, estatistikak y espeziea son campos.
- $expr SOLO para comparar DOS campos. En arrays, {{"campo": valor}} ya significa "contiene ese valor".
- Para filtrar por un campo de OTRA colección: primero $lookup + $unwind, DESPUÉS $match sobre el alias.
- Nunca uses $out ni $merge.
{ESKEMA}"""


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


# ------------------------------------------- sistema-mezu osoa (tool-ekin)
# Begizta bakarrean, LLMak kontsulta egiten du (tool-a) eta gero erantzuna idazten du;
# horregatik bi zatiak sistema-mezu berean doaz.
SISTEMA = (
    KONTSULTA_SISTEMA
    + "\nCUANDO TENGAS LOS DATOS DE LA TOOL, ESCRIBE LA RESPUESTA FINAL ASÍ:\n"
    + ERANTZUN_SISTEMA
)
