# laguntzailea.py
#
# Laguntzailearen logika: galdera -> kontsulta -> MongoDB -> erantzuna.
# Terminaletik (proba_ollama.py) eta webetik (app.py) erabiltzen da.

import json
import re

import ollama
from pymongo import MongoClient

from aginteak import (BILDUMAK, ERANTZUN_SISTEMA, KONTSULTA_SISTEMA,
                      MOTA_HITZAK, MOTA_TESTUINGURUA)
from eskemak import ESKEMAK

MODELOA = "qwen2.5:7b"
# Prompt-a luzea da: testuinguru-leihoa handitu, moztu ez dezan
AUKERAK = {"num_ctx": 8192, "temperature": 0}
MAX_EMAITZAK = 50   # erantzun-eredura pasatzen diren dokumentu kopuru maximoa
MAX_IRUDIAK = 24    # webean erakusten diren Pokémon txartel kopuru maximoa

db = MongoClient("mongodb://localhost:27017/")["pokedex"]

# raw.githubusercontent.com sare batzuetan blokeatuta dago; jsDelivr-ek irudi berberak ematen ditu
GITHUB_RAW = "https://raw.githubusercontent.com/PokeAPI/sprites/master/"
JSDELIVR = "https://cdn.jsdelivr.net/gh/PokeAPI/sprites@master/"


# Beste hitz batzuen hasiera izan daitezkeen erro laburrak (su-ge, ur-te, lur-ralde...)
ERRO_LABURRAK = {"su", "ur", "lur"}


def detektatu_motak(galdera: str) -> list[tuple[int, str]]:
    """
    Galderan aipatzen diren Pokémon motak aurkitu (euskaraz, gaztelaniaz edo ingelesez).
    Adib.: "sua motako pokemonak" -> [(10, "fire")]
    """
    testua = galdera.lower()
    if not any(hitza in testua for hitza in MOTA_TESTUINGURUA):
        return []
    aurkituak = []
    for mota_id, (ingelesez, erroak) in MOTA_HITZAK.items():
        for erroa in erroak:
            if erroa in ERRO_LABURRAK:
                # Erro laburrak: atzizki zehatzekin edo "mota"-ren ondoan bakarrik.
                # "sua", "suzko", "su motako", "ura", "lurra" bai; "suge" edo gaztelaniazko "su" ez.
                eredua = (rf"\b{erroa}(?:a|ak|ra\w*|rezko\w*|zko\w*|ezko\w*)\b"
                          rf"|\b{erroa}\s+mota")
            else:
                # Hitzaren hasieran: "elektriko" -> "elektrikoak", "elektrikoa"...
                eredua = rf"\b{re.escape(erroa)}\w*"
            if re.search(eredua, testua):
                aurkituak.append((mota_id, ingelesez))
                break
    return aurkituak


def sortu_kontsulta(mezuak: list) -> dict:
    """LLMari kontsulta eskatu eta JSONa itzuli."""
    erantzuna = ollama.chat(model=MODELOA, messages=mezuak, format="json", options=AUKERAK)
    return json.loads(erantzuna.message.content)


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
        for eremua in edukia:
            if eremua.startswith("$"):
                continue  # $or, $and, $expr...
            erroa = eremua.split(".")[0]
            if eremua not in baliodunak and erroa not in baliodunak - EREMUAK.get(bilduma, set()):
                zerrenda = ", ".join(sorted(EREMUAK.get(bilduma, set()) - {"_id"}))
                raise ValueError(
                    f'El campo "{eremua}" no existe en la colección "{bilduma}". '
                    f"Campos válidos: {zerrenda}"
                )


def egiaztatu(kontsulta: dict):
    """Kontsulta segurua eta zuzena dela egiaztatu, exekutatu aurretik."""
    if kontsulta.get("bilduma") not in BILDUMAK:
        raise ValueError(f"Bilduma ezezaguna: {kontsulta.get('bilduma')}")
    if not isinstance(kontsulta.get("pipeline"), list):
        raise ValueError("pipeline ez da lista bat")
    testua = json.dumps(kontsulta["pipeline"])
    if "$out" in testua or "$merge" in testua:
        raise ValueError("$out eta $merge ez daude baimenduta")
    egiaztatu_eremuak(kontsulta["bilduma"], kontsulta["pipeline"])


def _bildu_izenak(datua, izenak: list):
    """Emaitzan agertzen diren 'izena' balio guztiak bildu (azpidokumentuetan ere)."""
    if isinstance(datua, dict):
        for gakoa, balioa in datua.items():
            if gakoa == "izena" and isinstance(balioa, str):
                izenak.append(balioa)
            else:
                _bildu_izenak(balioa, izenak)
    elif isinstance(datua, list):
        for elementua in datua:
            _bildu_izenak(elementua, izenak)


def bilatu_pokemonak(emaitza: list) -> list[dict]:
    """Emaitzan aipatzen diren Pokémonen irudiak eta motak (webeko txartelentzat)."""
    izenak = []
    _bildu_izenak(emaitza, izenak)
    izenak = list(dict.fromkeys(izenak))  # bikoiztuak kendu, ordena mantenduz
    if not izenak:
        return []

    motak = {m["mota_id"]: m["izena"] for m in db.motak.find({}, {"_id": 0, "mota_id": 1, "izena": 1})}
    aurkituak = {
        p["izena"]: p
        for p in db.pokemon.find(
            {"izena": {"$in": izenak}},
            {"_id": 0, "pokedex_id": 1, "izena": 1, "irudia": 1, "mota_id": 1},
        )
    }
    txartelak = []
    for izena in izenak:
        p = aurkituak.get(izena)
        if p:
            txartelak.append({
                "pokedex_id": p["pokedex_id"],
                "izena": p["izena"],
                "irudia": p["irudia"].replace(GITHUB_RAW, JSDELIVR),
                "motak": [motak.get(m, "?") for m in p["mota_id"]],
            })
        if len(txartelak) >= MAX_IRUDIAK:
            break
    return txartelak


def galdetu(galdera: str) -> dict:
    """
    Galdera bati erantzun. Itzultzen du:
      erantzuna  -> testua hizkuntza naturalean
      kontsulta  -> LLMak sortutako kontsulta (bilduma + pipeline)
      emaitza    -> MongoDB-k itzulitako datuak
      pokemonak  -> emaitzan aipatutako Pokémonen txartelak (irudia, motak)
      errorea    -> errore-mezua, ezer gaizki joan bada
    """
    # Motak Python-ek detektatzen ditu eta LLMari pista gisa ematen zaizkio
    motak = detektatu_motak(galdera)
    erabiltzaile_mezua = galdera
    if motak:
        pista = ", ".join(f"{ing} = mota_id {mid}" for mid, ing in motak)
        erabiltzaile_mezua += f"\n[TIPOS DETECTADOS: {pista}]"

    mezuak = [
        {"role": "system", "content": KONTSULTA_SISTEMA},
        {"role": "user", "content": erabiltzaile_mezua},
    ]

    # 1. Galdera -> kontsulta. 2. MongoDB-n exekutatu.
    #    Errorea badago, LLMari errorea itzuli eta behin berriz saiatu.
    kontsulta, emaitza, azken_errorea = None, None, None
    for _ in range(2):
        kontsulta = sortu_kontsulta(mezuak)
        try:
            egiaztatu(kontsulta)
            emaitza = list(db[kontsulta["bilduma"]].aggregate(kontsulta["pipeline"]))
            azken_errorea = None
            break
        except Exception as e:
            azken_errorea = str(e)
            mezuak.append({"role": "assistant", "content": json.dumps(kontsulta, ensure_ascii=False)})
            mezuak.append({"role": "user", "content": f"Esa consulta da este error: {e}. Corrígela."})

    if azken_errorea:
        return {
            "erantzuna": "No he podido crear una consulta válida para esa pregunta.",
            "kontsulta": kontsulta,
            "emaitza": [],
            "pokemonak": [],
            "errorea": azken_errorea,
        }

    # _id kendu (ObjectId ez da JSON) eta emaitza mugatu
    for dok in emaitza:
        dok.pop("_id", None)

    # 3. Emaitza -> erantzuna hizkuntza naturalean
    erantzuna = ollama.chat(
        model=MODELOA,
        messages=[
            {"role": "system", "content": ERANTZUN_SISTEMA},
            {"role": "user", "content": f"Pregunta: {kontsulta.get('galdera_es', galdera)}\n"
                                        f"Datos: {emaitza[:MAX_EMAITZAK]}"},
        ],
        options=AUKERAK,
    )

    return {
        "erantzuna": erantzuna.message.content.strip(),
        "kontsulta": kontsulta,
        "emaitza": emaitza[:MAX_EMAITZAK],
        "pokemonak": bilatu_pokemonak(emaitza),
        "errorea": None,
    }
