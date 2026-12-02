from pymongo import MongoClient
import json

MONGO_URI = "mongodb://localhost:27017/" # URI erreala jarri beharko deu
bezeroa = MongoClient(MONGO_URI)

pokemonDB = bezeroa["pokedex"]

# bildumak aukeratu
espezieak = pokemonDB["espezieak"]
motak = pokemonDB["motak"]
mugimenduak = pokemonDB["mugimenduak"]
objektuak = pokemonDB["objektuak"]
pokemon = pokemonDB["pokemon"]
trebetasunak = pokemonDB["trebetasunak"]

bildumen_fitxategiak = {
    "espezieak" : "datuak/espezieak.json",
    "motak" : "datuak/motak.json",
    "mugimenduak" : "datuak/mugimenduak.json",
    "objektuak" : "datuak/objektuak.json",
    "pokemon" : "datuak/pokemon.json",
    "trebetasunak" : "datuak/trebetasunak.json"
}

for bilduma_izena, fitxategi_bidea in bildumen_fitxategiak.items():
    with open(fitxategi_bidea, "r", encoding="utf-8") as fitxategia:
        datuak = json.load(fitxategia)

    bilduma = pokemonDB[bilduma_izena]

    if isinstance(datuak, list) and  len(datuak) > 0:
        bilduma.insert_many(datuak)
    elif isinstance(datuak, dict):
        bilduma.insert_one(datuak)