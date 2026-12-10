# probak_berriak.py
#
# Proba-multzo "garbia": galdera hauek EZ dira erabili aginteak.py doitzeko.
# Laguntzaileak galdera berriekin zenbat orokortzen duen neurtzeko balio du.
# Arau garrantzitsua: galdera hauetako bat huts egiten badu, EZ gehitu aginteak.py-ra
# adibide gisa (bestela proba hau ez litzateke garbia izango).
#
#     python3 probak_berriak.py

import json
import time

from laguntzailea import MODELOA, db, detektatu_motak, galdetu

# (galdera, bilduma, erantzun zuzena kalkulatzen duen kontsulta)
PROBAK = [
    ("¿Qué pokémon de tipo eléctrico pesan menos de 20 kg?",
     "pokemon", [{"$match": {"mota_id": 13, "pisua_kg": {"$lt": 20}}}]),
    ("zein dira defentsa handiena duten 4 pokemonak?",
     "pokemon", [{"$sort": {"estatistikak.defentsa": -1}}, {"$limit": 4}]),
    ("¿De qué tipo es lapras?",
     "pokemon", [{"$match": {"izena": "lapras"}},
                 {"$lookup": {"from": "motak", "localField": "mota_id", "foreignField": "mota_id", "as": "m"}},
                 {"$unwind": "$m"}, {"$replaceRoot": {"newRoot": "$m"}}]),
    ("zein pokemon dira mitikoak edo kondairazkoak?",
     "pokemon", [{"$match": {"$or": [{"espeziea.mitikoa": True}, {"espeziea.kondairazkoa": True}]}}]),
    ("¿Qué pokémon viven en la ciudad?",
     "pokemon", [{"$match": {"espeziea.habitata": "urban"}}]),
    ("¿Qué habilidades tiene machamp?",
     "pokemon", [{"$match": {"izena": "machamp"}},
                 {"$lookup": {"from": "trebetasunak", "localField": "trebetasunak.trebetasun_id",
                              "foreignField": "trebetasun_id", "as": "t"}},
                 {"$unwind": "$t"}, {"$replaceRoot": {"newRoot": "$t"}}]),
    ("¿Qué pokémon pueden aprender el movimiento body-slam?",
     "mugimenduak", [{"$match": {"izena": "body-slam"}},
                     {"$lookup": {"from": "pokemon", "localField": "mugimendu_id",
                                  "foreignField": "mugimendu_id", "as": "p"}},
                     {"$unwind": "$p"}, {"$replaceRoot": {"newRoot": "$p"}}]),
    ("zertan eboluzionatzen du poliwag-ek?",
     "pokemon", [{"$match": {"izena": {"$in": ["poliwhirl", "poliwrath"]}}}]),
    ("¿De qué pokémon evoluciona golem?",
     "pokemon", [{"$match": {"izena": {"$in": ["geodude", "graveler"]}}}]),
    ("zein pokemon daude Rock Tunnel-en?",
     "kokalekuak", [{"$match": {"izen_ofiziala": "Rock Tunnel"}}, {"$unwind": "$pokemonak"},
                    {"$lookup": {"from": "pokemon", "localField": "pokemonak.pokedex_id",
                                 "foreignField": "pokedex_id", "as": "p"}},
                    {"$unwind": "$p"}, {"$replaceRoot": {"newRoot": "$p"}}]),
    ("¿Dónde se puede capturar a zubat?",
     "kokalekuak", [{"$match": {"pokemonak.pokedex_id": 41}}]),
    ("¿Cuántos pokémon de tipo psíquico hay?",
     "pokemon", [{"$match": {"mota_id": 14}}, {"$count": "n"}]),
    ("¿Qué pokémon de tipo agua tienen más defensa especial que ataque especial?",
     "pokemon", [{"$match": {"mota_id": 11, "$expr": {"$gt": ["$estatistikak.defentsa_berezia",
                                                              "$estatistikak.eraso_berezia"]}}}]),
    ("¿Cuál es el pokémon de tipo normal más rápido?",
     "pokemon", [{"$match": {"mota_id": 1}}, {"$sort": {"estatistikak.abiadura": -1}}, {"$limit": 1}]),
    ("¿Contra qué tipos es fuerte el tipo eléctrico?",
     "motak", [{"$match": {"mota_id": 13}},
               {"$lookup": {"from": "motak", "localField": "kalte_erlazioak.kalte_bikoitza_id",
                            "foreignField": "mota_id", "as": "m"}},
               {"$unwind": "$m"}, {"$replaceRoot": {"newRoot": "$m"}}]),
    ("¿Qué pokémon de tipo tierra viven en la montaña?",
     "pokemon", [{"$match": {"mota_id": 5, "espeziea.habitata": "mountain"}}]),
    ("¿Qué movimientos de tipo normal tienen más de 80 de potencia?",
     "mugimenduak", [{"$match": {"mota_id": 1, "potentzia": {"$gt": 80}}}]),
    ("¿Cuál es la media de peso de los pokémon de tipo roca?",
     "pokemon", [{"$match": {"mota_id": 6}}, {"$group": {"_id": None, "n": {"$avg": "$pisua_kg"}}}]),
    ("¿Qué pokémon de color verde pesan más de 50 kg?",
     "pokemon", [{"$match": {"espeziea.kolorea": "green", "pisua_kg": {"$gt": 50}}}]),
    ("zenbat pokemon bizi dira basoan?",
     "pokemon", [{"$match": {"espeziea.habitata": "forest"}}, {"$count": "n"}]),
]

IZEN_GAKOAK = {"izena", "izen_ofiziala"}


def bildu_izenak(datua, izenak: set):
    """'izena' eta 'izen_ofiziala' balio guztiak bildu, azpidokumentuetan ere."""
    if isinstance(datua, dict):
        for gakoa, balioa in datua.items():
            if gakoa in IZEN_GAKOAK and isinstance(balioa, str):
                izenak.add(balioa)
            else:
                bildu_izenak(balioa, izenak)
    elif isinstance(datua, list):
        for elementua in datua:
            bildu_izenak(elementua, izenak)
    return izenak


def zenbakiak(emaitza) -> set:
    balioak = set()
    for dok in emaitza:
        for v in dok.values():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                balioak.add(round(v, 1))
    return balioak


# Bilduma bakoitzeko izen guztiak: emaitzan zein "motatako" izenak konparatu behar diren jakiteko
IZEN_MULTZOAK = {
    b: bildu_izenak(list(db[b].find({}, {"_id": 0, "izena": 1})), set())
    for b in ["pokemon", "motak", "mugimenduak", "trebetasunak", "objektuak"]
}
# Lekuetan izen ofiziala bakarrik konparatu (ez "kanto-route-1-area" bezalako izen teknikoak)
IZEN_MULTZOAK["kokalekuak"] = set(db.kokalekuak.distinct("izen_ofiziala"))


def konparatu(espero: list, lortua: list, galdera: str = "") -> tuple[bool, str]:
    espero_izenak = bildu_izenak(espero, set())
    if espero_izenak:
        # Espero diren izenak zein bildumakoak diren aurkitu, eta bakarrik horiek konparatu
        multzoa = next((m for m in IZEN_MULTZOAK.values() if espero_izenak <= m), set())
        e, l = espero_izenak & multzoa, bildu_izenak(lortua, set()) & multzoa
        # Galderako izena bera ("golem", "electric") emaitzan egotea ez da akatsa
        galdera_txikiz = galdera.lower() + " " + " ".join(ing for _, ing in detektatu_motak(galdera))
        l = {izena for izena in l if izena in e or izena.lower() not in galdera_txikiz}
        if e == l:
            return True, ""
        return False, f"falta: {sorted(e - l)} | sobra: {sorted(l - e)}"
    e = zenbakiak(espero)
    if e and e <= zenbakiak(lortua):
        return True, ""
    return False, f"espero: {e} | lortua: {lortua[:3]}"


if __name__ == "__main__":
    ondo = 0
    hasiera = time.time()
    for galdera, bilduma, zuzena in PROBAK:
        espero = list(db[bilduma].aggregate(zuzena))
        r = galdetu(galdera)
        zuzen, xehetasuna = konparatu(espero, r["emaitza"], galdera)
        ondo += zuzen
        print(f"{'OK ' if zuzen else 'MAL'} {galdera}")
        if not zuzen:
            print(f"     {xehetasuna}")
            print(f"     itzulpena: {(r['kontsulta'] or {}).get('galdera_es')}")
            print(f"     pipeline:  {json.dumps((r['kontsulta'] or {}).get('pipeline'), ensure_ascii=False)[:250]}")
            if r["errorea"]:
                print(f"     ERROREA: {r['errorea'][:150]}")
    print(f"\n[{MODELOA}] {ondo}/{len(PROBAK)} zuzen ({time.time() - hasiera:.0f} s)")
