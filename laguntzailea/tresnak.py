# tresnak.py
#
# LLMak erabil ditzakeen TOOL-ak (5. saioa: "Tools: LLM-ei funtzioak erabiltzen utzi").
#
# Tool bakoitza = Python funtzio bat + bere eskema (name, description, parameters).
# LLMak ez du ezer exekutatzen: tool-eskaera bat itzultzen du, eta GUK exekutatzen dugu
# hemengo funtzioarekin, argumentuak aurretik egiaztatuta ("inoiz ez fidatu ereduaren
# argumentuez").

import difflib
import json
import uuid

from pymongo import MongoClient
from pymongo.errors import WriteError

from datu_basea.eskemak import ESKEMAK
from .skill_kargatzailea import SKILL_TRESNAK, aktibatu_skill, irakurri_fitxategia

BILDUMAK = list(ESKEMAK)
MAX_EMAITZAK = 50  # LLMari itzultzen zaizkion dokumentu kopuru maximoa

db = MongoClient("mongodb://localhost:27017/")["pokedex"]


# =============================================================================
# KONTSULTEN EGIAZTAPENA (exekutatu aurretik)
# =============================================================================

def _eskemaren_eremuak(propietateak: dict, aurrizkia: str = "") -> set[str]:
    """$jsonSchema-tik eremu-bide guztiak atera: "estatistikak.erasoa", "trebetasunak.ezkutukoa_da"..."""
    eremuak = set()
    for izena, zehaztapena in propietateak.items():
        bidea = aurrizkia + izena
        eremuak.add(bidea)
        if "properties" in zehaztapena:  # azpidokumentua
            eremuak |= _eskemaren_eremuak(zehaztapena["properties"], bidea + ".")
        elementuak = zehaztapena.get("items", {})
        if "properties" in elementuak:  # objektuen arraya
            eremuak |= _eskemaren_eremuak(elementuak["properties"], bidea + ".")
    return eremuak


# Bilduma bakoitzeko eremu baliodunak, eskemak.py-tik zuzenean (iturri bakarra)
EREMUAK = {
    izena: _eskemaren_eremuak(eskema["$jsonSchema"]["properties"])
    for izena, eskema in ESKEMAK.items()
}


def _baldintzen_eremuak(baldintza: dict) -> list[str]:
    """
    $match/$sort baten eremu-izenak itzuli, $or / $and / $nor barruan ere.
    {"$or": [{"a": 1}, {"b.c": 2}]} -> ["a", "b.c"]
    """
    eremuak = []
    for gakoa, balioa in baldintza.items():
        if gakoa in ("$or", "$and", "$nor") and isinstance(balioa, list):
            for azpi in balioa:
                if isinstance(azpi, dict):
                    eremuak += _baldintzen_eremuak(azpi)
        elif not gakoa.startswith("$"):   # $expr, $text... ezin dira egiaztatu
            eremuak.append(gakoa)
    return eremuak


def _eremu_ezezaguna(bilduma: str, eremua: str) -> str:
    """
    Errore-mezua eremu ezezagun baterako, antzekoena proposatuz (difflib).
    Iradokizun zehatz batekin, LLMak hobeto zuzentzen du hurrengo saiakeran.
    """
    baliodunak = sorted(EREMUAK.get(bilduma, set()) - {"_id"})
    mezua = f'El campo "{eremua}" no existe en la colección "{bilduma}".'

    # "trebetasunak.izena": erroa badago baina azpi-eremua ez -> benetako azpi-eremuak erakutsi
    erroa = eremua.split(".")[0]
    azpiak = [b for b in baliodunak if b.startswith(erroa + ".")]
    if "." in eremua and azpiak:
        return (mezua + f' "{erroa}" solo tiene estos campos: {", ".join(azpiak)}. '
                f"Si necesitas datos de otra colección (nombre, tipo...), haz un $lookup.")

    antzekoak = difflib.get_close_matches(eremua, baliodunak, n=1, cutoff=0.6)
    if antzekoak:
        mezua += f' ¿Quisiste decir "{antzekoak[0]}"?'
    return mezua + f" Campos válidos: {', '.join(baliodunak)}"


def egiaztatu_eremuak(bilduma: str, pipeline: list):
    """
    $match eta $sort-ek erabiltzen dituzten eremuak benetan existitzen direla egiaztatu.
    LLMak batzuetan eremuak asmatzen ditu ("potencia" -> "potentzia" beharrean).
    Dokumentuaren forma aldatzen duen lehen etapan gelditzen da ($group, $project...).
    """
    baliodunak = set(EREMUAK.get(bilduma, set()))
    for etapa in pipeline:
        if not isinstance(etapa, dict) or len(etapa) != 1:
            return
        eragilea, edukia = next(iter(etapa.items()))
        if eragilea in ("$lookup", "$graphLookup"):
            baliodunak.add(edukia.get("as", ""))   # ezizen berria onartu
            continue
        if eragilea in ("$limit", "$skip", "$unwind"):
            continue
        if eragilea not in ("$match", "$sort"):
            return  # forma aldatu da: hemendik aurrera ezin da egiaztatu
        for eremua in _baldintzen_eremuak(edukia):
            erroa = eremua.split(".")[0]
            if eremua not in baliodunak and erroa not in baliodunak - EREMUAK.get(bilduma, set()):
                raise ValueError(_eremu_ezezaguna(bilduma, eremua))


# $expr barruko konparazio-eragileak: bi eremu konparatu behar dituzte
KONPARAZIOAK = {"$gt", "$gte", "$lt", "$lte", "$eq", "$ne", "$in"}


def _expr_akatsak(adierazpena):
    """
    $expr barruan, konparazio bakoitzak gutxienez bi eremu ("$...") erabili behar ditu.
    {"$in": ["$pokemonak.metodoak", ["old-rod"]]} -> eremu bakarra -> $expr ez da behar.
    """
    if isinstance(adierazpena, dict):
        for eragilea, argumentuak in adierazpena.items():
            if eragilea in KONPARAZIOAK and isinstance(argumentuak, list):
                # "Dinamikoa" = eremu bat ("$...") edo adierazpen bat ({"$size": ...})
                dinamikoak = [a for a in argumentuak
                              if (isinstance(a, str) and a.startswith("$")) or isinstance(a, dict)]
                if len(dinamikoak) < 2 and not any(isinstance(a, dict) for a in argumentuak):
                    raise ValueError(
                        "$expr solo sirve para comparar DOS campos. Para comparar con un valor "
                        'fijo usa un $match normal, por ejemplo {"pokemonak.metodoak": "old-rod"} '
                        'o {"p.mota_id": 11}.'
                    )
            _expr_akatsak(argumentuak)
    elif isinstance(adierazpena, list):
        for elementua in adierazpena:
            _expr_akatsak(elementua)


def _match_akatsak(baldintza, expr_barruan: bool = False):
    """
    $match baten barruko akats ohikoak bilatu:
      - "$eremua" balio gisa $expr gabe -> testu batekin konparatzen du, ez eremuarekin
      - $match bat beste $match baten barruan
    """
    if isinstance(baldintza, dict):
        for gakoa, balioa in baldintza.items():
            if gakoa == "$match":
                raise ValueError("No se puede poner un $match dentro de otro $match. "
                                 "Haz primero $lookup + $unwind y luego un $match sobre el alias.")
            if gakoa == "$expr":
                _expr_akatsak(balioa)
            _match_akatsak(balioa, expr_barruan or gakoa == "$expr")
    elif isinstance(baldintza, list):
        for elementua in baldintza:
            _match_akatsak(elementua, expr_barruan)
    elif isinstance(baldintza, str) and baldintza.startswith("$") and not expr_barruan:
        raise ValueError(
            f'"{baldintza}" es un campo, pero aquí se compara como texto. '
            f'Para comparar dos campos usa $expr: '
            f'{{"$match": {{"$expr": {{"$gt": ["$campo1", "$campo2"]}}}}}}'
        )


def egiaztatu(kontsulta: dict):
    """Kontsulta segurua eta zuzena dela egiaztatu, exekutatu aurretik."""
    if kontsulta.get("bilduma") not in BILDUMAK:
        raise ValueError(f"La colección \"{kontsulta.get('bilduma')}\" no existe. "
                         f"Colecciones: {', '.join(BILDUMAK)}")
    if not isinstance(kontsulta.get("pipeline"), list):
        raise ValueError('"pipeline" debe ser una lista de etapas de MongoDB.')
    testua = json.dumps(kontsulta["pipeline"])
    if "$out" in testua or "$merge" in testua:
        raise ValueError("$out y $merge no están permitidos: esta tool solo lee datos.")
    for etapa in kontsulta["pipeline"]:
        if isinstance(etapa, dict) and "$match" in etapa:
            _match_akatsak(etapa["$match"])
    egiaztatu_eremuak(kontsulta["bilduma"], kontsulta["pipeline"])


# =============================================================================
# TOOL-AK
# =============================================================================

def kontsulta_exekutatu(bilduma: str, pipeline: list, galdera_es: str = "") -> list[dict]:
    """
    TOOL: irakurketa-agregazio bat exekutatu MongoDB-n.
    Errorea badago, ValueError altxatzen du (mezua LLMari itzultzen zaio, zuzentzeko).
    """
    kontsulta = {"bilduma": bilduma, "pipeline": pipeline}
    egiaztatu(kontsulta)
    emaitza = list(db[bilduma].aggregate(pipeline))
    for dok in emaitza:
        dok.pop("_id", None)  # ObjectId ez da JSON eta ez du ezer gehitzen
    return emaitza


# =============================================================================
# ALDAKETAK BAIEZTAPENAREKIN (enuntziatua: "datuak aldatu edo ezabatu aurretik
# baieztapena eskatzen du")
#
# Tool hauek EZ dute ezer aldatzen: eragiketa PRESTATZEN dute (zenbat dokumenturi eragiten
# dion, zeintzuk diren) eta "zain" uzten dute. Pertsonak baieztatzen duenean bakarrik
# exekutatzen da (baieztatu_aldaketa). Horrela, LLMak huts egin arren, inork ikusi gabe
# ezin da daturik aldatu.
# =============================================================================

MAX_ALDATUAK = 10  # segurtasuna: eragiketa batek ezin ditu hainbat dokumentu baino gehiago ukitu

ZAIN_DAUDENAK: dict[str, dict] = {}  # id -> baieztatzeko zain dagoen eragiketa


def _egiaztatu_iragazkia(bilduma: str, iragazkia: dict):
    """Aldaketen iragazkia: ez hutsik, eremu existitzen direnak, akats ohikorik gabe."""
    if bilduma not in BILDUMAK:
        raise ValueError(f'La colección "{bilduma}" no existe. Colecciones: {", ".join(BILDUMAK)}')
    if not isinstance(iragazkia, dict) or not iragazkia:
        raise ValueError("El filtro no puede estar vacío: modificaría o borraría TODA la colección.")
    _match_akatsak(iragazkia)
    egiaztatu_eremuak(bilduma, [{"$match": iragazkia}])


def _aurrebista(bilduma: str, iragazkia: dict) -> tuple[int, list[str]]:
    """Zenbat dokumenturi eragiten dion eta haien izenak (baieztapenean erakusteko)."""
    kopurua = db[bilduma].count_documents(iragazkia)
    if kopurua == 0:
        raise ValueError("Ningún documento cumple ese filtro: no hay nada que modificar o borrar.")
    if kopurua > MAX_ALDATUAK:
        raise ValueError(f"El filtro afecta a {kopurua} documentos (máximo {MAX_ALDATUAK}). "
                         "Usa un filtro más concreto (por ejemplo, por izena).")
    izenak = [d.get("izena") or d.get("izen_ofiziala") or "?"
              for d in db[bilduma].find(iragazkia, {"izena": 1, "izen_ofiziala": 1})]
    return kopurua, izenak


def datuak_aldatu(bilduma: str, iragazkia: dict, aldaketak: dict, galdera_es: str = "") -> dict:
    """TOOL: dokumentu batzuen eremuak aldatzea PRESTATU ($set). Ez du ezer aldatzen."""
    _egiaztatu_iragazkia(bilduma, iragazkia)
    if not isinstance(aldaketak, dict) or not aldaketak:
        raise ValueError('"aldaketak" debe ser un objeto con los campos y sus nuevos valores.')
    for eremua in aldaketak:
        if eremua.startswith("$") or eremua not in EREMUAK[bilduma]:
            raise ValueError(_eremu_ezezaguna(bilduma, eremua))
        if eremua in ("_id", "pokedex_id", "mota_id", "mugimendu_id", "trebetasun_id",
                      "objektu_id", "kokaleku_id"):
            raise ValueError(f'No se puede modificar el identificador "{eremua}".')
    kopurua, izenak = _aurrebista(bilduma, iragazkia)
    id_ = uuid.uuid4().hex[:8]
    ZAIN_DAUDENAK[id_] = {"mota": "aldatu", "bilduma": bilduma, "iragazkia": iragazkia,
                          "aldaketak": aldaketak, "kopurua": kopurua, "izenak": izenak}
    return {"baieztapena_behar": True, "id": id_, "mota": "aldatu", "bilduma": bilduma,
            "kopurua": kopurua, "izenak": izenak, "aldaketak": aldaketak}


def datuak_ezabatu(bilduma: str, iragazkia: dict, galdera_es: str = "") -> dict:
    """TOOL: dokumentu batzuk ezabatzea PRESTATU. Ez du ezer ezabatzen."""
    _egiaztatu_iragazkia(bilduma, iragazkia)
    kopurua, izenak = _aurrebista(bilduma, iragazkia)
    id_ = uuid.uuid4().hex[:8]
    ZAIN_DAUDENAK[id_] = {"mota": "ezabatu", "bilduma": bilduma, "iragazkia": iragazkia,
                          "kopurua": kopurua, "izenak": izenak}
    return {"baieztapena_behar": True, "id": id_, "mota": "ezabatu", "bilduma": bilduma,
            "kopurua": kopurua, "izenak": izenak}


def baieztatu_aldaketa(id_: str, onartua: bool) -> dict:
    """
    Pertsonaren erabakia (EZ LLMarena): onartua=True bada exekutatu, bestela baztertu.
    MongoDB-ren eskema-baliozkotzeak aldaketa baliogabeak baztertzen ditu (adib. pisua testua).
    """
    eragiketa = ZAIN_DAUDENAK.pop(id_, None)
    if eragiketa is None:
        return {"ondo": False, "mezua": "Ez dago baieztatzeko zain dagoen eragiketa hori."}
    if not onartua:
        return {"ondo": True, "egoera": "ezeztatuta", "mezua": "Ados, ez da ezer aldatu.",
                "eragiketa": eragiketa}
    bilduma = db[eragiketa["bilduma"]]
    try:
        if eragiketa["mota"] == "aldatu":
            r = bilduma.update_many(eragiketa["iragazkia"], {"$set": eragiketa["aldaketak"]})
            mezua = f"{r.modified_count} dokumentu aldatu dira."
            kopurua = r.modified_count
        else:
            r = bilduma.delete_many(eragiketa["iragazkia"])
            mezua = f"{r.deleted_count} dokumentu ezabatu dira."
            kopurua = r.deleted_count
    except WriteError as e:
        # Eskema-baliozkotzeak baztertua (eskemak.py)
        return {"ondo": False, "egoera": "baztertuta",
                "mezua": f"MongoDB-k aldaketa baztertu du (eskema-baliozkotzea): {e.details.get('errmsg', e)}",
                "eragiketa": eragiketa}
    return {"ondo": True, "egoera": "baieztatuta", "mezua": mezua, "kopurua": kopurua,
            "eragiketa": eragiketa}


# Tool-en eskemak (5. saioa): name, description (LLMak honekin erabakitzen du NOIZ
# erabili) eta parameters (JSON Schema).
TRESNAK = [
    {
        "type": "function",
        "function": {
            "name": "kontsulta_exekutatu",
            "description": (
                "Ejecuta una agregación de LECTURA en la base de datos MongoDB 'pokedex' "
                "(los 151 primeros Pokémon: estadísticas, tipos, habilidades, movimientos, "
                "objetos, evoluciones y lugares donde se capturan) y devuelve los documentos. "
                "Úsala SIEMPRE que la pregunta sea sobre Pokémon: nunca respondas de memoria."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "galdera_es": {
                        "type": "string",
                        "description": "La pregunta del usuario traducida al español.",
                    },
                    "bilduma": {
                        "type": "string",
                        "enum": BILDUMAK,
                        "description": "Colección donde empieza la agregación.",
                    },
                    "pipeline": {
                        "type": "array",
                        "items": {"type": "object"},
                        "description": "Lista de etapas de agregación de MongoDB.",
                    },
                },
                "required": ["galdera_es", "bilduma", "pipeline"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "datuak_aldatu",
            "description": (
                "Prepara una MODIFICACIÓN de datos (cambiar el valor de uno o varios campos). "
                "NO modifica nada: la persona tendrá que confirmarlo. Úsala solo si la pregunta "
                "pide cambiar, modificar o poner un valor nuevo."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "galdera_es": {"type": "string",
                                   "description": "La petición traducida al español."},
                    "bilduma": {"type": "string", "enum": BILDUMAK},
                    "iragazkia": {"type": "object",
                                  "description": 'Filtro de los documentos, p.ej. {"izena": "pikachu"}.'},
                    "aldaketak": {"type": "object",
                                  "description": 'Campos y nuevos valores, p.ej. {"pisua_kg": 7.5}.'},
                },
                "required": ["galdera_es", "bilduma", "iragazkia", "aldaketak"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "datuak_ezabatu",
            "description": (
                "Prepara el BORRADO de uno o varios documentos. NO borra nada: la persona tendrá "
                "que confirmarlo. Úsala solo si la pregunta pide borrar o eliminar."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "galdera_es": {"type": "string",
                                   "description": "La petición traducida al español."},
                    "bilduma": {"type": "string", "enum": BILDUMAK},
                    "iragazkia": {"type": "object",
                                  "description": 'Filtro de los documentos, p.ej. {"izena": "mew"}.'},
                },
                "required": ["galdera_es", "bilduma", "iragazkia"],
            },
        },
    },
] + SKILL_TRESNAK  # aktibatu_skill eta irakurri_fitxategia (skill_kargatzailea.py)

# Hiztegi bidezko bidalketa (5. saioa): LLMak eskatutako izena -> Python funtzioa
TRESNAK_HIZTEGIA = {
    "kontsulta_exekutatu": kontsulta_exekutatu,
    "datuak_aldatu": datuak_aldatu,
    "datuak_ezabatu": datuak_ezabatu,
    "aktibatu_skill": aktibatu_skill,
    "irakurri_fitxategia": irakurri_fitxategia,
}


def exekutatu_tresna(izena: str, argumentuak: dict) -> tuple[bool, object]:
    """
    LLMak eskatutako tool-a exekutatu.
    Itzultzen du (ondo, emaitza): ondo=False bada, emaitza errore-mezua da.
    """
    funtzioa = TRESNAK_HIZTEGIA.get(izena)
    if funtzioa is None:
        return False, f"La tool \"{izena}\" no existe. Tools: {', '.join(TRESNAK_HIZTEGIA)}"
    if not isinstance(argumentuak, dict):
        return False, "Los argumentos deben ser un objeto JSON."
    try:
        return True, funtzioa(**argumentuak)
    except TypeError as e:  # argumentu falta edo soberakinak
        return False, f"Argumentos incorrectos para {izena}: {e}"
    except Exception as e:  # egiaztapen-erroreak edo MongoDB-ren erroreak
        return False, str(e)
