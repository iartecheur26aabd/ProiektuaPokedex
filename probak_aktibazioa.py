# probak_aktibazioa.py
#
# Aktibazio-probak (6. saioa, 33. diap.): galdera bakoitzerako, ereduak skill ZUZENA
# aktibatzen al du? Lehen urratsa bakarrik probatzen da (azkarra da).
# Hutsegiteak badaude: hobetu skill-en "description"-a, ez kodea.
#
#     python3 probak_aktibazioa.py

import time

from laguntzailea import AUKERAK, MODELOA, SISTEMA, TRESNAK, gehitu_pistak, ollama_bezeroa

# (galdera, espero den skill-a; None = ez du skill-ik behar)
PROBAK = [
    ("Non dago Snorlax?", "kokalekuak"),
    ("¿Dónde puedo encontrar a pikachu?", "kokalekuak"),
    ("Zein pokemon daude Rock Tunnel-en?", "kokalekuak"),
    ("¿Qué pokémon se pueden pescar con la caña vieja?", "kokalekuak"),
    ("¿Qué pokémon son de tipo fuego?", "pokemon-datuak"),
    ("Zein dira defentsa handiena duten 4 pokemonak?", "pokemon-datuak"),
    ("¿Cuánto pesa snorlax?", "pokemon-datuak"),
    ("Zenbat pokemon bizi dira basoan?", "pokemon-datuak"),
    ("¿De qué tipo es lapras?", "pokemon-datuak"),
    ("¿Qué pokémon legendarios tienen más de 100 de ataque especial?", "pokemon-datuak"),
    ("Zertan eboluzionatzen du eevee-k?", "eboluzioak"),
    ("¿De qué pokémon evoluciona golem?", "eboluzioak"),
    ("¿Qué pokémon evolucionan con la piedra lunar?", "eboluzioak"),
    ("¿Contra qué tipos es fuerte el tipo eléctrico?", "motak"),
    ("Ura zeren aurka da eraginkorra?", "motak"),
    ("¿Cuántos pokémon hay de cada tipo?", "motak"),
    ("¿Qué habilidades tiene machamp?", "trebetasunak-mugimenduak"),
    ("¿Qué pokémon pueden aprender el movimiento body-slam?", "trebetasunak-mugimenduak"),
    ("Zein mugimendu dira su motakoak?", "trebetasunak-mugimenduak"),
    ("¿Cuál es el movimiento más potente?", "trebetasunak-mugimenduak"),
    ("¿Qué objetos son de curación?", "objektuak"),
    ("¿Cuál es el objeto más caro?", "objektuak"),
    ("Kaixo, zer moduz?", None),
    ("Zer da Python?", None),
]


def lehen_skilla(galdera: str):
    """Ereduaren lehen erantzuna: zein skill aktibatzen du (edo zein tool deitzen du)?"""
    erantzuna = ollama_bezeroa.chat(
        model=MODELOA,
        messages=[{"role": "system", "content": SISTEMA},
                  {"role": "user", "content": gehitu_pistak(galdera)}],
        tools=TRESNAK, options=AUKERAK,
    )
    for deia in erantzuna.message.tool_calls or []:
        if deia.function.name == "aktibatu_skill":
            return deia.function.arguments.get("izena")
        return f"({deia.function.name})"  # beste tool bat zuzenean, skill-ik gabe
    return None


if __name__ == "__main__":
    ondo = 0
    hasiera = time.time()
    for galdera, espero in PROBAK:
        lortua = lehen_skilla(galdera)
        zuzen = lortua == espero
        ondo += zuzen
        print(f"{'OK ' if zuzen else 'MAL'} {galdera:62} espero: {str(espero):26} lortua: {lortua}")
    print(f"\n[{MODELOA}] {ondo}/{len(PROBAK)} aktibazio zuzen ({time.time() - hasiera:.0f} s)")
