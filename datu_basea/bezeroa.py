from pymongo import MongoClient
import json

from eskemak import ESKEMAK
from indizeak import INDIZEAK, sortu_indizeak

MONGO_URI = "mongodb://localhost:27017/" # URI erreala jarri beharko deu
DB_IZENA = "pokedex"

bezeroa = MongoClient(MONGO_URI)

# Datu-basea hutsetik sortu: aurretik zegoen guztia ezabatzen da
# (adib. beste PC batean geratutako 'espezieak' bilduma zaharra)
bezeroa.drop_database(DB_IZENA)
pokemonDB = bezeroa[DB_IZENA]

bildumen_fitxategiak = {
    "motak" : "datuak/motak.json",
    "mugimenduak" : "datuak/mugimenduak.json",
    "objektuak" : "datuak/objektuak.json",
    "pokemon" : "datuak/pokemon.json",
    "trebetasunak" : "datuak/trebetasunak.json",
    "kokalekuak" : "datuak/kokalekuak.json"
}

for bilduma_izena, fitxategi_bidea in bildumen_fitxategiak.items():
    with open(fitxategi_bidea, "r", encoding="utf-8") as fitxategia:
        datuak = json.load(fitxategia)

    # 1. Bilduma sortu eskema-baliozkotzearekin (datuak sartu AURRETIK)
    eskema = ESKEMAK.get(bilduma_izena)
    if eskema:
        pokemonDB.create_collection(bilduma_izena, validator=eskema)

    # 2. Datuak sartu (eskemarekin bat ez badatoz, errorea ematen du)
    bilduma = pokemonDB[bilduma_izena]
    if isinstance(datuak, list) and len(datuak) > 0:
        bilduma.insert_many(datuak)
    elif isinstance(datuak, dict):
        bilduma.insert_one(datuak)

    # 3. Indizeak sortu (datuak sartu ONDOREN)
    indize_izenak = sortu_indizeak(bilduma, INDIZEAK.get(bilduma_izena, []))

    print(f"{bilduma_izena}: {bilduma.count_documents({})} dokumentu"
          f"{' (eskemarekin)' if eskema else ''}"
          f", {len(indize_izenak)} indize: {', '.join(indize_izenak)}")
