# probak.py
#
# Laguntzailearen proba-bateria. aginteak.py edo laguntzailea.py aldatu ondoren
# exekutatu, ezer hautsi ez dela egiaztatzeko (erregresioak):
#
#     python3 probak.py
#
# Galdera bakoitzeko erakusten du: LLMaren itzulpena, dokumentu kopurua eta erantzuna.

import time

from laguntzailea import MODELOA, galdetu

GALDERAK = [
    # Non aurkitu
    "non aurki dezaket pikachu?",
    "non aurki dezaket tentacruel?",
    "¿Dónde puedo encontrar a pikachu?",
    "¿Dónde encuentro a Charizard?",
    "non dago snorlax?",
    "non harrapa dezaket magikarp?",
    # Motak (euskaraz)
    "sua motako pokemonak zeintzuk dira?",
    "zein pokemon dira belar motakoak?",
    "pozoi motako pokemonak?",
    # Estatistikak eta datuak
    "¿Cuáles son las estadísticas de mewtwo?",
    "zein dira charizarden estatistikak?",
    "¿Qué pokémon tienen más de 100 de velocidad?",
    "abiadura 100 baino handiagoa duten pokemonak",
    "¿Cuál es el pokémon más alto?",
    "zein da pokemonik txikiena?",
    "¿Cuánto pesa snorlax?",
    "zenbat pisatzen du pikachuk?",
    "¿Qué número de pokédex tiene gengar?",
    # Eboluzioak
    "¿En qué evoluciona charmander?",
    "zertan eboluzionatzen du eevee-k?",
    # Lekuak eta harrapatzea
    "¿Qué pokémon hay en Viridian Forest?",
    "zein pokemon daude Safari Zone-n?",
    "¿Qué pokémon se pueden pescar con la caña vieja?",
    "¿Cuál es el pokémon más difícil de capturar?",
    # Motak
    "¿Cuántos pokémon hay de cada tipo?",
    "¿Contra qué tipos es fuerte el tipo fuego?",
    "ura zeren aurka da eraginkorra?",
    "¿Qué pokémon son de tipo fuego y volador?",
    "¿Qué pokémon tienen 2 tipos?",
    "¿Cuál es la media de ataque de los pokémon de tipo dragón?",
    # Espeziea
    "¿Qué pokémon viven en cuevas?",
    "¿Qué pokémon son de color rosa?",
    "¿Qué pokémon son legendarios?",
    # Mugimenduak, trebetasunak, objektuak
    "¿Cuál es el movimiento más potente?",
    "zein mugimendu dira su motakoak?",
    "¿Qué pokémon tienen la habilidad levitate?",
    "¿Qué habilidad oculta tiene snorlax?",
    "¿Qué objetos son de curación?",
    "¿Cuál es el objeto más caro?",
]


if __name__ == "__main__":
    hasiera = time.time()
    for galdera in GALDERAK:
        r = galdetu(galdera)
        k = r["kontsulta"] or {}
        print(f"### {galdera}")
        print(f"    itzulpena: {k.get('galdera_es')}")
        print(f"    docs: {len(r['emaitza'])}" + (f"  | ERROREA: {r['errorea']}" if r["errorea"] else ""))
        print(f"    -> {r['erantzuna'][:150]}".replace("\n", " "))
    print(f"\n[{MODELOA}] {len(GALDERAK)} galdera, {time.time() - hasiera:.0f} segundo")
