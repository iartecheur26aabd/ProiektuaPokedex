---
name: datuak-aldatu
description: 'MODIFICAR o BORRAR datos de la base de datos: cambiar el valor de un campo de un Pokémon,
  objeto, movimiento... o eliminar documentos. Nunca se modifica nada directamente: la persona tiene que
  confirmarlo. Palabras clave: cambia, modifica, actualiza, borra, elimina / aldatu, aldaketa, eguneratu,
  jarri, ezabatu, kendu.'
---
# Modificar o borrar datos

## Pasos
1. Identifica la colección y el documento: filtra SIEMPRE por un campo concreto, normalmente
   {"izena": "..."} (nombre en inglés, en minúscula y con guiones).
2. Para cambiar valores llama a datuak_aldatu con "aldaketak": {campo: nuevo_valor}.
   Para borrar llama a datuak_ezabatu.
3. La tool NO cambia nada todavía: prepara la operación y la persona la confirmará.
   No digas que ya está hecho.

## Reglas
- Campos de subdocumentos con punto: {"estatistikak.hp": 50}, {"espeziea.kolorea": "red"}.
- "aldaketak" lleva solo campos y valores (sin $set): Python añade el $set.
- Los números van como números (7.5), no como texto ("7.5").
- No se pueden cambiar los identificadores (pokedex_id, mota_id...).
- El filtro nunca puede estar vacío y no puede afectar a más de 10 documentos.

## Ejemplos

Pregunta: "Aldatu ditto-ren pisua 5 kg-ra"
<tool_call>
{"name": "datuak_aldatu", "arguments": {"galdera_es": "Cambia el peso de ditto a 5 kg", "bilduma": "pokemon", "iragazkia": {"izena": "ditto"}, "aldaketak": {"pisua_kg": 5}}}
</tool_call>

Pregunta: "Pon a 80 los puntos de salud de eevee"
<tool_call>
{"name": "datuak_aldatu", "arguments": {"galdera_es": "Pon a 80 los puntos de salud de eevee", "bilduma": "pokemon", "iragazkia": {"izena": "eevee"}, "aldaketak": {"estatistikak.hp": 80}}}
</tool_call>

Pregunta: "Ezabatu lapras pokemona"
<tool_call>
{"name": "datuak_ezabatu", "arguments": {"galdera_es": "Borra el pokémon lapras", "bilduma": "pokemon", "iragazkia": {"izena": "lapras"}}}
</tool_call>
