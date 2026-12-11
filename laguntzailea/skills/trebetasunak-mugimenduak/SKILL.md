---
name: trebetasunak-mugimenduak
description: 'Habilidades y movimientos: las habilidades (u oculta) de un Pokémon, qué Pokémon tienen
  una habilidad, qué movimientos aprende un Pokémon, qué Pokémon aprenden un movimiento, y el tipo o la
  POTENCIA de los movimientos (el movimiento más potente). Palabras clave: habilidad, movimiento, aprender,
  potencia, potente / trebetasun, mugimendu, ikasi, potentzia.'
---
# Habilidades y movimientos

## Pasos
1. Habilidades de un Pokémon: empieza en "pokemon" y $lookup a "trebetasunak"
   (localField "trebetasunak.trebetasun_id", foreignField "trebetasun_id").
   Solo la oculta: $unwind "$trebetasunak" y $match {"trebetasunak.ezkutukoa_da": true}.
2. Pokémon con una habilidad: empieza en "trebetasunak" ($match por izena) y $lookup a "pokemon".
3. Movimientos de un Pokémon: $lookup a "mugimenduak" (localField "mugimendu_id").
4. Pokémon que aprenden un movimiento: empieza en "mugimenduak" ($match por izena) y $lookup a
   "pokemon" (localField "mugimendu_id", foreignField "mugimendu_id").
5. Movimientos de un tipo: empieza en "mugimenduak", {"mota_id": N}.

## Reglas
- pokemon.trebetasunak solo tiene trebetasun_id y ezkutukoa_da (sin nombre): para el nombre, $lookup.
- La potencia del movimiento es "potentzia" (NO "potencia").

## Ejemplos

Pregunta: "zein trebetasun ditu bulbasaurrek?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué habilidades tiene bulbasaur?", "bilduma": "pokemon", "pipeline": [{"$match": {"izena": "bulbasaur"}}, {"$lookup": {"from": "trebetasunak", "localField": "trebetasunak.trebetasun_id", "foreignField": "trebetasun_id", "as": "treb"}}, {"$project": {"_id": 0, "izena": 1, "treb.izena": 1, "treb.efektua": 1}}]}}
</tool_call>

Pregunta: "zein mugimendu ikas ditzake meowth-ek?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué movimientos puede aprender meowth?", "bilduma": "pokemon", "pipeline": [{"$match": {"izena": "meowth"}}, {"$lookup": {"from": "mugimenduak", "localField": "mugimendu_id", "foreignField": "mugimendu_id", "as": "mugimenduak"}}, {"$project": {"_id": 0, "izena": 1, "mugimenduak.izena": 1}}]}}
</tool_call>

Pregunta: "¿Cuál es la habilidad oculta de psyduck?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Cuál es la habilidad oculta de psyduck?", "bilduma": "pokemon", "pipeline": [{"$match": {"izena": "psyduck"}}, {"$unwind": "$trebetasunak"}, {"$match": {"trebetasunak.ezkutukoa_da": true}}, {"$lookup": {"from": "trebetasunak", "localField": "trebetasunak.trebetasun_id", "foreignField": "trebetasun_id", "as": "t"}}, {"$project": {"_id": 0, "izena": 1, "t.izena": 1, "t.efektua": 1}}]}}
</tool_call>

Pregunta: "zein mugimendu dira ur motakoak?
[TIPOS DETECTADOS: water = mota_id 11]"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué movimientos son de tipo agua?", "bilduma": "mugimenduak", "pipeline": [{"$match": {"mota_id": 11}}, {"$project": {"_id": 0, "izena": 1}}]}}
</tool_call>

Pregunta: "¿Qué pokémon tienen la habilidad swift-swim?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué pokémon tienen la habilidad swift-swim?", "bilduma": "trebetasunak", "pipeline": [{"$match": {"izena": "swift-swim"}}, {"$lookup": {"from": "pokemon", "localField": "trebetasun_id", "foreignField": "trebetasunak.trebetasun_id", "as": "pokemonak"}}, {"$project": {"_id": 0, "izena": 1, "pokemonak.izena": 1}}]}}
</tool_call>

Pregunta: "¿Qué hace la habilidad overgrow?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué hace la habilidad overgrow?", "bilduma": "trebetasunak", "pipeline": [{"$match": {"izena": "overgrow"}}, {"$project": {"_id": 0, "izena": 1, "efektua": 1}}]}}
</tool_call>
