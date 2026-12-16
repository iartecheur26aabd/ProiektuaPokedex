---
name: pokemon-datuak
description: 'Datos de los Pokémon: qué Pokémon son DE UN TIPO (de tipo fuego, su motakoak), de qué tipo
  es un Pokémon, estadísticas (hp, ataque, defensa, velocidad), peso, altura, alto, miden, color, número,
  pokédex, difícil de capturar, color, hábitat (dónde VIVEN), legendarios. Filtros combinados, ordenar
  (el más alto, el más rápido, los N mejores), contar y medias. Palabras clave: tipo, de tipo, qué tipo,
  estadísticas, legendario, ataque, defensa, velocidad, peso, altura, alto, miden, color, número, pokédex,
  difícil de capturar, cuánto pesa, más rápido, cuántos, viven en / motako, estatistikak, pisatzen, handiena,
  txikiena, zenbat, bizi dira, kondairazko, eraso, abiadura, defentsa.'
---
# Datos de los Pokémon

## Pasos
1. Empieza en la colección "pokemon".
2. Pon todos los filtros en un único $match.
3. "El mayor / el menor / los N primeros" -> $sort + $limit.
4. "Cuántos" -> $count. "Media" -> $group + $avg.
5. Termina con un $project ("_id": 0) que incluya los campos por los que filtras u ordenas.

## Reglas
- Tipos: siempre {"mota_id": N} (nunca motak.izena). Dos tipos: {"mota_id": {"$all": [3, 10]}}.
  Número de tipos: {"mota_id": {"$size": 2}}.
- Si hay [HÁBITAT DETECTADO: X] -> {"espeziea.habitata": "X"} ("vivir / bizi" = hábitat, NO un lugar).
- $expr SOLO para comparar dos campos: {"$expr": {"$gt": ["$estatistikak.abiadura", "$estatistikak.erasoa"]}}.
- altuera_m y pisua_kg están en la raíz, NO dentro de estatistikak.
- "ataque especial" = estatistikak.eraso_berezia; "ataque" = estatistikak.erasoa.

## Ejemplos

Pregunta: "¿Qué pokémon son de tipo agua?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué pokémon son de tipo agua?", "bilduma": "pokemon", "pipeline": [{"$match": {"mota_id": 11}}, {"$project": {"_id": 0, "izena": 1}}]}}
</tool_call>

Pregunta: "izotz motako pokemonak zeintzuk dira?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué pokémon son de tipo hielo?", "bilduma": "pokemon", "pipeline": [{"$match": {"mota_id": 15}}, {"$project": {"_id": 0, "izena": 1}}]}}
</tool_call>

Pregunta: "zein dira abiadura handiena duten 3 pokemonak?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Cuáles son los 3 pokémon más rápidos?", "bilduma": "pokemon", "pipeline": [{"$sort": {"estatistikak.abiadura": -1}}, {"$limit": 3}, {"$project": {"_id": 0, "izena": 1, "estatistikak.abiadura": 1}}]}}
</tool_call>

Pregunta: "¿De qué tipo es gengar?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿De qué tipo es gengar?", "bilduma": "pokemon", "pipeline": [{"$match": {"izena": "gengar"}}, {"$lookup": {"from": "motak", "localField": "mota_id", "foreignField": "mota_id", "as": "motak"}}, {"$project": {"_id": 0, "izena": 1, "motak.izena": 1}}]}}
</tool_call>

Pregunta: "zein pokemonek dute mota bakarra?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué pokémon tienen un solo tipo?", "bilduma": "pokemon", "pipeline": [{"$match": {"mota_id": {"$size": 1}}}, {"$project": {"_id": 0, "izena": 1}}]}}
</tool_call>

Pregunta: "zein da pokemonik altuena?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Cuál es el pokémon más alto?", "bilduma": "pokemon", "pipeline": [{"$sort": {"altuera_m": -1}}, {"$limit": 1}, {"$project": {"_id": 0, "izena": 1, "altuera_m": 1}}]}}
</tool_call>

Pregunta: "zein da pokemonik astunena?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Cuál es el pokémon más pesado?", "bilduma": "pokemon", "pipeline": [{"$sort": {"pisua_kg": -1}}, {"$limit": 1}, {"$project": {"_id": 0, "izena": 1, "pisua_kg": 1}}]}}
</tool_call>

Pregunta: "zenbat pokemon kondairazko daude?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Cuántos pokémon legendarios hay?", "bilduma": "pokemon", "pipeline": [{"$match": {"espeziea.kondairazkoa": true}}, {"$count": "kopurua"}]}}
</tool_call>

Pregunta: "¿Qué pokémon de tipo fuego tienen más de 90 de ataque especial?
[TIPOS DETECTADOS: fire = mota_id 10]"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué pokémon de tipo fuego tienen más de 90 de ataque especial?", "bilduma": "pokemon", "pipeline": [{"$match": {"mota_id": 10, "estatistikak.eraso_berezia": {"$gt": 90}}}, {"$project": {"_id": 0, "izena": 1, "estatistikak.eraso_berezia": 1}}]}}
</tool_call>

Pregunta: "zein pokemonek dute abiadura erasoa baino handiagoa?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué pokémon tienen más velocidad que ataque?", "bilduma": "pokemon", "pipeline": [{"$match": {"$expr": {"$gt": ["$estatistikak.abiadura", "$estatistikak.erasoa"]}}}, {"$project": {"_id": 0, "izena": 1, "estatistikak.abiadura": 1, "estatistikak.erasoa": 1}}]}}
</tool_call>

Pregunta: "mendian bizi diren pokemonak zeintzuk dira?
[HÁBITAT DETECTADO: mountain]"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué pokémon viven en la montaña?", "bilduma": "pokemon", "pipeline": [{"$match": {"espeziea.habitata": "mountain"}}, {"$project": {"_id": 0, "izena": 1}}]}}
</tool_call>
