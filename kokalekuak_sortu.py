"""
Kokalekuak bilduma sortzen du PokéAPItik.

Lehen 151 Pokémonak non harrapa daitezkeen deskargatzen du, 1. belaunaldiko
jokoetan bakarrik (red, blue, yellow), eta kokalekuka biltzen ditu.

Erlazioa: kokalekuak.pokemonak[].pokedex_id  ->  pokemon.pokedex_id  (N:M)
"""
import json
import os

from dataset_datuak_sortu import BASE_URL, POKEMON_KOPURUA, atera_id_urltik, lortu_json

IRTEERA_FITXATEGIA = os.path.join("datuak", "kokalekuak.json")
BERTSIOAK = ("red", "blue", "yellow")


def izena_ingelesez(names: list, ordezkoa: str) -> str:
    for n in names:
        if n.get("language", {}).get("name") == "en":
            return n["name"]
    return ordezkoa


def main():
    # kokaleku_id -> {pokedex_id -> agerpenaren datuak}
    kokalekuetako_pokemonak: dict[int, dict[int, dict]] = {}

    print(f"=== 1. URRATSA: {POKEMON_KOPURUA} Pokémonen agerpenak deskargatzen ===")
    for pid in range(1, POKEMON_KOPURUA + 1):
        agerpenak = lortu_json(f"{BASE_URL}/pokemon/{pid}/encounters") or []

        for agerpena in agerpenak:
            bertsio_xehetasunak = [
                v for v in agerpena["version_details"] if v["version"]["name"] in BERTSIOAK
            ]
            if not bertsio_xehetasunak:
                continue

            kid = atera_id_urltik(agerpena["location_area"]["url"])
            mailak = [
                (d["min_level"], d["max_level"])
                for v in bertsio_xehetasunak
                for d in v["encounter_details"]
            ]
            kokalekuetako_pokemonak.setdefault(kid, {})[pid] = {
                "pokedex_id": pid,
                "bertsioak": sorted({v["version"]["name"] for v in bertsio_xehetasunak}),
                "metodoak": sorted({
                    d["method"]["name"]
                    for v in bertsio_xehetasunak
                    for d in v["encounter_details"]
                }),
                "gutxieneko_maila": min(m[0] for m in mailak),
                "gehieneko_maila": max(m[1] for m in mailak),
                "aukera_max": max(v["max_chance"] for v in bertsio_xehetasunak),
            }

        if pid % 25 == 0 or pid == POKEMON_KOPURUA:
            print(f"  Aurrerapena: {pid}/{POKEMON_KOPURUA}")

    print(f"\n=== 2. URRATSA: {len(kokalekuetako_pokemonak)} kokaleku deskargatzen ===")
    lekuen_cachea: dict[str, dict | None] = {}
    bilduma_kokalekuak = []

    for kid in sorted(kokalekuetako_pokemonak):
        eremua = lortu_json(f"{BASE_URL}/location-area/{kid}")
        if not eremua:
            continue

        leku_url = eremua["location"]["url"]
        if leku_url not in lekuen_cachea:
            lekuen_cachea[leku_url] = lortu_json(leku_url)
        lekua = lekuen_cachea[leku_url] or {}

        bilduma_kokalekuak.append({
            "kokaleku_id": eremua["id"],
            "izena": eremua["name"],
            "izen_ofiziala": izena_ingelesez(lekua.get("names", []), eremua["location"]["name"]),
            "lekua": eremua["location"]["name"],
            "eskualdea": lekua["region"]["name"] if lekua.get("region") else None,
            "pokemonak": sorted(
                kokalekuetako_pokemonak[kid].values(), key=lambda p: p["pokedex_id"]
            ),
        })

    os.makedirs(os.path.dirname(IRTEERA_FITXATEGIA), exist_ok=True)
    with open(IRTEERA_FITXATEGIA, "w", encoding="utf-8") as f:
        json.dump(bilduma_kokalekuak, f, ensure_ascii=False, indent=2)
    print(f"\n-> Gordeta '{IRTEERA_FITXATEGIA}' ({len(bilduma_kokalekuak)} dokumentu)")


if __name__ == "__main__":
    main()
