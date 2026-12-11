---
name: eboluzioak
description: 'Consultar las evoluciones de los Pokémon: en qué evoluciona, de quién evoluciona, la cadena
  evolutiva y con qué piedra evolucionan. Palabras clave: evoluciona, evolución, piedra / eboluzionatu,
  zertan, nondik, harria.'
---
# Evoluciones

## Pasos
1. Empieza en "pokemon" y haz $match por el nombre del Pokémon.
2. Usa $graphLookup sobre la colección "pokemon":
   - "¿En qué evoluciona?" / "zertan" (SIGUIENTES): startWith "$pokedex_id",
     connectFromField "pokedex_id", connectToField "espeziea.aurreko_eboluzio_id".
   - "¿De quién evoluciona?" / "nondik" (ANTERIORES): startWith "$espeziea.aurreko_eboluzio_id",
     connectFromField "espeziea.aurreko_eboluzio_id", connectToField "pokedex_id".
3. Piedras: empieza en "objektuak" ("thunder-stone", "fire-stone", "water-stone", "leaf-stone",
   "moon-stone") y haz $lookup a "pokemon" (foreignField "espeziea.eboluzio_objektu_id").

## Reglas
- "en qué / zertan" = SIGUIENTES. "de quién / nondik" = ANTERIORES. No los confundas.

## Ejemplos

Pregunta: "¿Qué pokémon evolucionan con la piedra hoja?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué pokémon evolucionan con la piedra hoja?", "bilduma": "objektuak", "pipeline": [{"$match": {"izena": "leaf-stone"}}, {"$lookup": {"from": "pokemon", "localField": "objektu_id", "foreignField": "espeziea.eboluzio_objektu_id", "as": "pokemonak"}}, {"$project": {"_id": 0, "izena": 1, "pokemonak.izena": 1}}]}}
</tool_call>

Pregunta: "¿De quién evoluciona venusaur?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿De quién evoluciona venusaur?", "bilduma": "pokemon", "pipeline": [{"$match": {"izena": "venusaur"}}, {"$graphLookup": {"from": "pokemon", "startWith": "$espeziea.aurreko_eboluzio_id", "connectFromField": "espeziea.aurreko_eboluzio_id", "connectToField": "pokedex_id", "as": "aurrekoak"}}, {"$project": {"_id": 0, "izena": 1, "aurrekoak.izena": 1}}]}}
</tool_call>

Pregunta: "zertan eboluzionatzen du bulbasaurrek?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿En qué evoluciona bulbasaur? (zertan = en qué: los SIGUIENTES)", "bilduma": "pokemon", "pipeline": [{"$match": {"izena": "bulbasaur"}}, {"$graphLookup": {"from": "pokemon", "startWith": "$pokedex_id", "connectFromField": "pokedex_id", "connectToField": "espeziea.aurreko_eboluzio_id", "as": "hurrengoak"}}, {"$project": {"_id": 0, "izena": 1, "hurrengoak.izena": 1}}]}}
</tool_call>
