# probak_konplexuak.py
#
# Galdera konplexuen proba-bateria (hainbat iragazki batera).
# Galdera bakoitzak bere "erantzun zuzena" du, guk eskuz idatzitako MongoDB kontsulta
# batekin kalkulatuta. Laguntzailearen emaitza horrekin automatikoki konparatzen da.
#
#     python3 probak_konplexuak.py

import json
import time

from laguntzailea import MODELOA, _bildu_izenak, db, galdetu

# (galdera, bilduma, kontsulta zuzena)
# Kontsulta zuzenak Pokémon izenen zerrenda bat itzultzen du (edo kopuru bat).
PROBAK = [
    ("¿Qué pokémon de tipo agua que viven en el mar tienen más de 50 de ataque?",
     "pokemon", [{"$match": {"mota_id": 11, "espeziea.habitata": "sea",
                             "estatistikak.erasoa": {"$gt": 50}}}]),
    ("ur motako eta itsasoan bizi diren pokemonak, erasoa 50 baino handiagoa dutenak",
     "pokemon", [{"$match": {"mota_id": 11, "espeziea.habitata": "sea",
                             "estatistikak.erasoa": {"$gt": 50}}}]),
    ("¿Qué pokémon de tipo fuego pesan más de 50 kg?",
     "pokemon", [{"$match": {"mota_id": 10, "pisua_kg": {"$gt": 50}}}]),
    ("¿Qué pokémon de tipo veneno tienen más de 80 de velocidad?",
     "pokemon", [{"$match": {"mota_id": 4, "estatistikak.abiadura": {"$gt": 80}}}]),
    ("¿Cuál es el pokémon de tipo eléctrico más rápido?",
     "pokemon", [{"$match": {"mota_id": 13}}, {"$sort": {"estatistikak.abiadura": -1}}, {"$limit": 1}]),
    ("¿Qué pokémon legendarios tienen más de 100 de ataque especial?",
     "pokemon", [{"$match": {"espeziea.kondairazkoa": True,
                             "estatistikak.eraso_berezia": {"$gt": 100}}}]),
    ("¿Qué pokémon de tipo bicho viven en el bosque y pesan menos de 10 kg?",
     "pokemon", [{"$match": {"mota_id": 7, "espeziea.habitata": "forest", "pisua_kg": {"$lt": 10}}}]),
    ("¿Qué pokémon de tipo dragón o hielo hay?",
     "pokemon", [{"$match": {"mota_id": {"$in": [15, 16]}}}]),
    ("¿Qué pokémon son de tipo roca pero no de tipo tierra?",
     "pokemon", [{"$match": {"mota_id": {"$eq": 6, "$ne": 5}}}]),
    ("¿Qué pokémon de tipo lucha tienen más ataque que defensa?",
     "pokemon", [{"$match": {"mota_id": 2, "$expr": {"$gt": ["$estatistikak.erasoa",
                                                             "$estatistikak.defentsa"]}}}]),
    ("¿Qué pokémon de color azul miden más de 1 metro?",
     "pokemon", [{"$match": {"espeziea.kolorea": "blue", "altuera_m": {"$gt": 1}}}]),
    ("¿Cuáles son los 3 pokémon de tipo psíquico con más ataque especial?",
     "pokemon", [{"$match": {"mota_id": 14}}, {"$sort": {"estatistikak.eraso_berezia": -1}}, {"$limit": 3}]),
    ("¿Qué pokémon de tipo agua evolucionan con una piedra?",
     # Objektua "-stone"-z amaitu behar da (slowbro-k galarica-cuff erabiltzen du: ez da harria)
     "pokemon", [{"$match": {"mota_id": 11}},
                 {"$lookup": {"from": "objektuak", "localField": "espeziea.eboluzio_objektu_id",
                              "foreignField": "objektu_id", "as": "o"}},
                 {"$match": {"o.izena": {"$regex": "-stone$"}}}]),
    ("zein pokemon dira su motakoak eta 100 baino abiadura handiagoa dute?",
     "pokemon", [{"$match": {"mota_id": 10, "estatistikak.abiadura": {"$gt": 100}}}]),
    ("¿Qué pokémon de tipo planta se pueden encontrar en Safari Zone?",
     "kokalekuak", [{"$match": {"izen_ofiziala": "Safari Zone"}}, {"$unwind": "$pokemonak"},
                    {"$lookup": {"from": "pokemon", "localField": "pokemonak.pokedex_id",
                                 "foreignField": "pokedex_id", "as": "p"}},
                    {"$unwind": "$p"}, {"$match": {"p.mota_id": 12}},
                    {"$group": {"_id": "$p.izena"}}, {"$project": {"_id": 0, "izena": "$_id"}}]),
    ("¿Qué pokémon de tipo agua se pueden conseguir con la supercaña?",
     "kokalekuak", [{"$unwind": "$pokemonak"}, {"$match": {"pokemonak.metodoak": "super-rod"}},
                    {"$lookup": {"from": "pokemon", "localField": "pokemonak.pokedex_id",
                                 "foreignField": "pokedex_id", "as": "p"}},
                    {"$unwind": "$p"}, {"$match": {"p.mota_id": 11}},
                    {"$group": {"_id": "$p.izena"}}, {"$project": {"_id": 0, "izena": "$_id"}}]),
    ("¿Cuántos pokémon de tipo veneno viven en cuevas?",
     "pokemon", [{"$match": {"mota_id": 4, "espeziea.habitata": "cave"}}, {"$count": "n"}]),
    ("¿Cuál es la media de velocidad de los pokémon de tipo volador?",
     "pokemon", [{"$match": {"mota_id": 3}},
                 {"$group": {"_id": None, "n": {"$avg": "$estatistikak.abiadura"}}}]),
]


def izenak(emaitza) -> set:
    lista = []
    _bildu_izenak(emaitza, lista)
    return set(lista)


def zenbakiak(emaitza) -> set:
    """Emaitzako zenbakiak (kopuruak, batez bestekoak), biribilduta."""
    balioak = set()
    for dok in emaitza:
        for v in dok.values():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                balioak.add(round(v, 1))
    return balioak


if __name__ == "__main__":
    ondo = 0
    hasiera = time.time()
    for galdera, bilduma, zuzena in PROBAK:
        espero = list(db[bilduma].aggregate(zuzena))
        r = galdetu(galdera)

        if espero and "izena" in espero[0]:
            # Emaitzetan lekuen edo objektuen izenak ere ager daitezke: Pokémonak bakarrik konparatu
            pokemon_izenak = izenak(list(db.pokemon.find({}, {"_id": 0, "izena": 1})))
            espero_m = izenak(espero) & pokemon_izenak
            lortua_m = izenak(r["emaitza"]) & pokemon_izenak
            zuzen = espero_m == lortua_m
            xehetasuna = "" if zuzen else f"falta: {sorted(espero_m - lortua_m)} | sobra: {sorted(lortua_m - espero_m)}"
        else:
            espero_m = zenbakiak(espero)
            zuzen = bool(espero_m) and espero_m <= zenbakiak(r["emaitza"])
            xehetasuna = "" if zuzen else f"espero: {espero_m} | lortua: {r['emaitza'][:3]}"

        ondo += zuzen
        print(f"{'OK ' if zuzen else 'MAL'} {galdera}")
        if not zuzen:
            print(f"     {xehetasuna}")
            print(f"     itzulpena: {(r['kontsulta'] or {}).get('galdera_es')}")
            print(f"     pipeline:  {json.dumps((r['kontsulta'] or {}).get('pipeline'), ensure_ascii=False)[:300]}")
            if r["errorea"]:
                print(f"     ERROREA: {r['errorea'][:150]}")

    print(f"\n[{MODELOA}] {ondo}/{len(PROBAK)} zuzen ({time.time() - hasiera:.0f} s)")
