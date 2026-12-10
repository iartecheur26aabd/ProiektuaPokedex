---
name: kokalekuak
description: 'DÓNDE se encuentra o se captura un Pokémon (en qué lugares aparece), qué Pokémon hay en
  un lugar y cómo se consiguen (caña vieja, supercaña, surf, regalo). Úsala SIEMPRE que la pregunta diga
  dónde o nombre un lugar. Palabras clave: dónde, pescar, caña, supercaña, conseguir, Route, Forest, Cave,
  Tunnel, City, Island, Zone, Town, Road, Mt. Moon, Power Plant, Tower / non dago, non aurki, non harrapa,
  kanabera, leku, daude.'
---
# Lugares y captura

## Pasos
1. "¿Dónde está X?" / "non dago X?" -> empieza en "pokemon", $match por izena y $lookup a
   "kokalekuak" (localField "pokedex_id", foreignField "pokemonak.pokedex_id").
2. "¿Qué Pokémon hay en el lugar X?" -> empieza en "kokalekuak", $match por izen_ofiziala
   (con $regex y "$options": "i"), $unwind "$pokemonak" y $lookup a "pokemon".
3. Para filtrar por otro dato (tipo...), pon el $match DESPUÉS del $lookup + $unwind.

## Reglas
- "aurki" = encontrar (NO aprender).
- El nombre del lugar es izen_ofiziala, con mayúsculas: "Viridian Forest", "Route 12".
  Si no sabes el nombre exacto, lee references/lekuak.md (lista de todos los lugares).
- Valores de pokemonak.metodoak: walk, surf, old-rod (caña vieja), good-rod (caña buena),
  super-rod (supercaña), gift, npc-trade, static. Usa {"pokemonak.metodoak": "surf"} (NO $expr).

## Ejemplos

Pregunta: "non dago charmander?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Dónde está charmander?", "bilduma": "pokemon", "pipeline": [{"$match": {"izena": "charmander"}}, {"$lookup": {"from": "kokalekuak", "localField": "pokedex_id", "foreignField": "pokemonak.pokedex_id", "as": "lekuak"}}, {"$project": {"_id": 0, "izena": 1, "lekuak.izen_ofiziala": 1}}]}}
</tool_call>

Pregunta: "non aurki dezaket psyduck?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Dónde puedo encontrar a psyduck?", "bilduma": "pokemon", "pipeline": [{"$match": {"izena": "psyduck"}}, {"$lookup": {"from": "kokalekuak", "localField": "pokedex_id", "foreignField": "pokemonak.pokedex_id", "as": "lekuak"}}, {"$project": {"_id": 0, "izena": 1, "lekuak.izen_ofiziala": 1}}]}}
</tool_call>

Pregunta: "zein pokemon daude Mt. Moon-en?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué pokémon hay en Mt. Moon?", "bilduma": "kokalekuak", "pipeline": [{"$match": {"izen_ofiziala": {"$regex": "^mt. moon$", "$options": "i"}}}, {"$unwind": "$pokemonak"}, {"$lookup": {"from": "pokemon", "localField": "pokemonak.pokedex_id", "foreignField": "pokedex_id", "as": "p"}}, {"$unwind": "$p"}, {"$group": {"_id": "$p.izena"}}, {"$project": {"_id": 0, "izena": "$_id"}}]}}
</tool_call>

Pregunta: "¿Qué pokémon se pueden conseguir haciendo surf?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué pokémon se pueden conseguir haciendo surf?", "bilduma": "kokalekuak", "pipeline": [{"$unwind": "$pokemonak"}, {"$match": {"pokemonak.metodoak": "surf"}}, {"$group": {"_id": "$pokemonak.pokedex_id"}}, {"$lookup": {"from": "pokemon", "localField": "_id", "foreignField": "pokedex_id", "as": "p"}}, {"$unwind": "$p"}, {"$project": {"_id": 0, "izena": "$p.izena"}}]}}
</tool_call>

Pregunta: "¿Qué pokémon de tipo agua hay en Seafoam Islands?
[TIPOS DETECTADOS: water = mota_id 11]"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué pokémon de tipo agua hay en Seafoam Islands?", "bilduma": "kokalekuak", "pipeline": [{"$match": {"izen_ofiziala": {"$regex": "^seafoam islands$", "$options": "i"}}}, {"$unwind": "$pokemonak"}, {"$lookup": {"from": "pokemon", "localField": "pokemonak.pokedex_id", "foreignField": "pokedex_id", "as": "p"}}, {"$unwind": "$p"}, {"$match": {"p.mota_id": 11}}, {"$group": {"_id": "$p.izena"}}, {"$project": {"_id": 0, "izena": "$_id"}}]}}
</tool_call>
