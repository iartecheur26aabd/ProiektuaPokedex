import json
import os
import time
import requests

POKEMON_KOPURUA = 151
IRTEERA_KARPETA = "datu_basea_pokedex_151"
BASE_URL = "https://pokeapi.co/api/v2"

saioa = requests.Session()


def lortu_json(url: str) -> dict | None:
    """GET eskaera egiten du erroreak kudeatuz eta pausatxo bat utziz."""
    try:
        erantzuna = saioa.get(url, timeout=15)
        time.sleep(0.05)
        if erantzuna.status_code == 200:
            return erantzuna.json()
        print(f"  [Oharra] HTTP {erantzuna.status_code} hemen: {url}")
    except requests.RequestException as e:
        print(f"  [Errorea] Sareko akatsa hemen {url}: {e}")
    return None


def atera_id_urltik(url: str | None) -> int | None:
    """PokéAPI-ko URL baten amaierako zenbakizko IDa ateratzen du."""
    if not url:
        return None
    return int(url.rstrip("/").split("/")[-1])


def lortu_testua_hizkuntzan(sarrerak: list, testu_gakoa: str, hizkuntzak=("eu", "es", "en")) -> str:
    """Deskribapena bilatzen du lehenetsitako hizkuntza ordenan."""
    for hizk in hizkuntzak:
        for sarrera in sarrerak:
            if sarrera.get("language", {}).get("name") == hizk:
                testua = sarrera.get(testu_gakoa, "")
                return " ".join(testua.split())
    return "Ez dago deskribapenik eskuragarri."


def gorde_json(fitxategi_izena: str, datuak: list):
    bidea = os.path.join(IRTEERA_KARPETA, fitxategi_izena)
    with open(bidea, "w", encoding="utf-8") as f:
        json.dump(datuak, f, ensure_ascii=False, indent=2)
    print(f"-> Gordeta '{bidea}' ({len(datuak)} dokumentu)")


def main():
    os.makedirs(IRTEERA_KARPETA, exist_ok=True)

    bilduma_pokemon = []
    bilduma_espezieak = []
    bilduma_motak = []
    bilduma_trebetasunak = []
    bilduma_mugimenduak = []
    bilduma_objektuak = []

    mota_id_multzoa = set()
    trebetasun_id_multzoa = set()
    mugimendu_id_multzoa = set()
    objektu_id_multzoa = set()
    kateen_cachea = {}

    print(f"=== 1. URRATSA: Lehen {POKEMON_KOPURUA} Pokémonak eta Espezieak deskargatzen ===")
    for pid in range(1, POKEMON_KOPURUA + 1):
        p_gordina = lortu_json(f"{BASE_URL}/pokemon/{pid}")
        e_gordina = lortu_json(f"{BASE_URL}/pokemon-species/{pid}")

        if not p_gordina or not e_gordina:
            continue

        # 1. Motak
        p_mota_id_ak = []
        for m in p_gordina["types"]:
            mid = atera_id_urltik(m["type"]["url"])
            p_mota_id_ak.append(mid)
            mota_id_multzoa.add(mid)

        # 2. Trebetasunak (Azpidokumentuen arraya)
        p_trebetasunak = []
        for t in p_gordina["abilities"]:
            tid = atera_id_urltik(t["ability"]["url"])
            p_trebetasunak.append({
                "trebetasun_id": tid,
                "ezkutukoa_da": t["is_hidden"]
            })
            trebetasun_id_multzoa.add(tid)

        # 3. Mugimenduak (Lehenengo 12ak)
        p_mugimendu_id = []
        for mug in p_gordina["moves"][:12]:
            mug_id = atera_id_urltik(mug["move"]["url"])
            p_mugimendu_id.append(mug_id)
            mugimendu_id_multzoa.add(mug_id)

        # 4. Estatistikak (Azpidokumentua)
        stats_mapa = {s["stat"]["name"]: s["base_stat"] for s in p_gordina["stats"]}
        estatistikak = {
            "hp": stats_mapa.get("hp", 0),
            "erasoa": stats_mapa.get("attack", 0),
            "defentsa": stats_mapa.get("defense", 0),
            "eraso_berezia": stats_mapa.get("special-attack", 0),
            "defentsa_berezia": stats_mapa.get("special-defense", 0),
            "abiadura": stats_mapa.get("speed", 0)
        }

        bilduma_pokemon.append({
            "pokedex_id": p_gordina["id"],
            "izena": p_gordina["name"],
            "altuera_m": round(p_gordina["height"] / 10, 2),
            "pisua_kg": round(p_gordina["weight"] / 10, 2),
            "oinarrizko_esperientzia": p_gordina["base_experience"] or 0,
            "estatistikak": estatistikak,
            "mota_id": p_mota_id_ak,
            "trebetasunak": p_trebetasunak,
            "mugimendu_id": p_mugimendu_id,
            "espezie_id": e_gordina["id"],
            "irudia": p_gordina["sprites"]["other"]["official-artwork"]["front_default"]
        })

        # 5. Espezieak (151 barruko erreferentzia-osotasuna mantenduz)
        ebol_id = atera_id_urltik(
            e_gordina["evolves_from_species"]["url"]
        ) if e_gordina.get("evolves_from_species") else None
        aurreko_eboluzio_id = ebol_id if (ebol_id and ebol_id <= POKEMON_KOPURUA) else None

        # Eboluzio-objektua bilatu
        eboluzio_objektu_id = None
        if e_gordina.get("evolution_chain"):
            kate_url = e_gordina["evolution_chain"]["url"]
            if kate_url not in kateen_cachea:
                kateen_cachea[kate_url] = lortu_json(kate_url)
            kate_datuak = kateen_cachea[kate_url]
            if kate_datuak:
                def bilatu_objektua(nodoa):
                    for ebol in nodoa.get("evolves_to", []):
                        if ebol["species"]["name"] == e_gordina["name"]:
                            for zehazt in ebol.get("evolution_details", []):
                                if zehazt.get("item"):
                                    return atera_id_urltik(zehazt["item"]["url"])
                        emaitza = bilatu_objektua(ebol)
                        if emaitza is not None:
                            return emaitza
                    return None
                eboluzio_objektu_id = bilatu_objektua(kate_datuak["chain"])

        if eboluzio_objektu_id:
            objektu_id_multzoa.add(eboluzio_objektu_id)

        bilduma_espezieak.append({
            "espezie_id": e_gordina["id"],
            "izena": e_gordina["name"],
            "habitata": e_gordina["habitat"]["name"] if e_gordina.get("habitat") else None,
            "kolorea": e_gordina["color"]["name"] if e_gordina.get("color") else None,
            "harrapaketa_tasa": e_gordina["capture_rate"],
            "kondairazkoa": e_gordina["is_legendary"],
            "mitikoa": e_gordina["is_mythical"],
            "aurreko_eboluzio_id": aurreko_eboluzio_id,
            "eboluzio_objektu_id": eboluzio_objektu_id
        })

        if pid % 25 == 0 or pid == POKEMON_KOPURUA:
            print(f"  Aurrerapena: {pid}/{POKEMON_KOPURUA} Pokémon prozesatuta")

    # Pokéball eta edabe klasiko batzuk gehitu (1etik 20ra)
    for item_gehigarri_id in range(1, 21):
        objektu_id_multzoa.add(item_gehigarri_id)

    print(f"\n=== 2. URRATSA: {len(mugimendu_id_multzoa)} Mugimendu deskargatzen ===")
    for mug_id in sorted(mugimendu_id_multzoa):
        mug_gordina = lortu_json(f"{BASE_URL}/move/{mug_id}")
        if not mug_gordina:
            continue
        mug_mota_id = atera_id_urltik(mug_gordina["type"]["url"])
        mota_id_multzoa.add(mug_mota_id)

        bilduma_mugimenduak.append({
            "mugimendu_id": mug_gordina["id"],
            "izena": mug_gordina["name"],
            "mota_id": mug_mota_id,
            "kalte_mota": mug_gordina["damage_class"]["name"],
            "potentzia": mug_gordina["power"],
            "zehaztasuna": mug_gordina["accuracy"],
            "pp": mug_gordina["pp"] or 0
        })

    print(f"\n=== 3. URRATSA: {len(mota_id_multzoa)} Mota deskargatzen ===")
    for mota_id in sorted(mota_id_multzoa):
        mota_gordina = lortu_json(f"{BASE_URL}/type/{mota_id}")
        if not mota_gordina:
            continue
        erl = mota_gordina["damage_relations"]
        bilduma_motak.append({
            "mota_id": mota_gordina["id"],
            "izena": mota_gordina["name"],
            "kalte_erlazioak": {
                "kalte_bikoitza_id": [atera_id_urltik(x["url"]) for x in erl["double_damage_to"]],
                "kalte_erdia_id": [atera_id_urltik(x["url"]) for x in erl["half_damage_to"]],
                "kalterik_ez_id": [atera_id_urltik(x["url"]) for x in erl["no_damage_to"]]
            }
        })

    print(f"\n=== 4. URRATSA: {len(trebetasun_id_multzoa)} Trebetasun deskargatzen ===")
    for treb_id in sorted(trebetasun_id_multzoa):
        treb_gordina = lortu_json(f"{BASE_URL}/ability/{treb_id}")
        if not treb_gordina:
            continue
        bilduma_trebetasunak.append({
            "trebetasun_id": treb_gordina["id"],
            "izena": treb_gordina["name"],
            "jatorrizko_belaunaldia": treb_gordina["generation"]["name"],
            "efektua": lortu_testua_hizkuntzan(treb_gordina["flavor_text_entries"], "flavor_text")
        })

    print(f"\n=== 5. URRATSA: {len(objektu_id_multzoa)} Objektu deskargatzen ===")
    for obj_id in sorted(objektu_id_multzoa):
        obj_gordina = lortu_json(f"{BASE_URL}/item/{obj_id}")
        if not obj_gordina:
            continue
        bilduma_objektuak.append({
            "objektu_id": obj_gordina["id"],
            "izena": obj_gordina["name"],
            "kategoria": obj_gordina["category"]["name"] if obj_gordina.get("category") else None,
            "kostua": obj_gordina.get("cost", 0),
            "efektua": lortu_testua_hizkuntzan(obj_gordina.get("flavor_text_entries", []), "text")
        })

    print("\n=== 6. URRATSA: 6 bildumak JSON fitxategietan gordetzen ===")
    gorde_json("pokemon.json", bilduma_pokemon)
    gorde_json("espezieak.json", bilduma_espezieak)
    gorde_json("motak.json", bilduma_motak)
    gorde_json("trebetasunak.json", bilduma_trebetasunak)
    gorde_json("mugimenduak.json", bilduma_mugimenduak)
    gorde_json("objektuak.json", bilduma_objektuak)
    print("\nProzesua behar bezala amaitu da!")


if __name__ == "__main__":
    main()