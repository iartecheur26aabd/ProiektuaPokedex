---
name: objektuak
description: 'Objetos: poké balls, objetos de curación, objetos de evolución (piedras), su precio y para
  qué sirven. Úsala SIEMPRE que la pregunta hable de objetos o precios. Palabras clave: objeto, poké ball,
  curación, poción, precio, caro, barato / objektu, sendatzeko, prezioa, garestia, merkea.'
---
# Objetos

## Pasos
1. Empieza en "objektuak".
2. Filtra por categoría (SIEMPRE kategoria, nunca efektua):
   healing (curación / sendatzeko), status-cures (curar estados), standard-balls y
   special-balls (poké balls), evolution (evolución / piedras), collectibles.
   Todas las poké balls: {"kategoria": {"$in": ["standard-balls", "special-balls"]}}.
3. Precio: "kostua" ($sort -1 para el más caro).

## Reglas
- Nombres en inglés y con guiones: "ultra-ball", "thunder-stone".

## Ejemplos

Pregunta: "zein objektu dira eboluziorako?"
<tool_call>
{"name": "kontsulta_exekutatu", "arguments": {"galdera_es": "¿Qué objetos son de evolución?", "bilduma": "objektuak", "pipeline": [{"$match": {"kategoria": "evolution"}}, {"$project": {"_id": 0, "izena": 1, "efektua": 1}}]}}
</tool_call>
