---
name: motak
description: 'SOLO para la EFICACIA entre tipos (contra qué tipos es fuerte o débil un tipo) y para contar
  cuántos Pokémon o movimientos hay DE CADA tipo. NO sirve para buscar los Pokémon de un tipo concreto
  ni el tipo de un Pokémon (eso es pokemon-datuak). Palabras clave: contra, es fuerte, eficaz, débil,
  de cada tipo / eraginkorra, aurka, indartsua, ahula, mota bakoitzeko.'
---
# Tipos

## Pasos
1. Eficacia: empieza en "motak", $match {"mota_id": N} y $lookup a "motak"
   (localField "kalte_erlazioak.kalte_bikoitza_id", foreignField "mota_id").
   - kalte_bikoitza_id = FUERTE contra; kalte_erdia_id = poco eficaz; kalterik_ez_id = no afecta.
2. "Cuántos X de cada tipo": $group "_id": "$mota_id" ($sum: 1) y luego $lookup a "motak" para
   el nombre. En "pokemon", mota_id es un array: haz antes $unwind "$mota_id".

## Reglas
- kalte_erlazioak es un campo dentro de "motak", NO una colección.

## Ejemplos

Pregunta: "belarra zeren aurka da eraginkorra?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Contra qué tipos es fuerte el tipo planta?", "bilduma": "motak", "pipeline": [{"$match": {"mota_id": 12}}, {"$lookup": {"from": "motak", "localField": "kalte_erlazioak.kalte_bikoitza_id", "foreignField": "mota_id", "as": "ahulak"}}, {"$project": {"_id": 0, "izena": 1, "ahulak.izena": 1}}]}}
</tool_call>

Pregunta: "zenbat mugimendu daude mota bakoitzeko?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Cuántos movimientos hay de cada tipo?", "bilduma": "mugimenduak", "pipeline": [{"$group": {"_id": "$mota_id", "kopurua": {"$sum": 1}}}, {"$lookup": {"from": "motak", "localField": "_id", "foreignField": "mota_id", "as": "mota"}}, {"$unwind": "$mota"}, {"$project": {"_id": 0, "mota": "$mota.izena", "kopurua": 1}}, {"$sort": {"kopurua": -1}}]}}
</tool_call>
