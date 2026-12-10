# proba_ollama.py
#
# Laguntzailea terminaletik probatzeko. Logika laguntzailea.py-n dago.

from laguntzailea import baieztatu, galdetu

if __name__ == "__main__":
    galdera = input("Galdera: ")
    emaitza = galdetu(galdera, iturria="terminala")
    print("Skill-ak:", emaitza["skillak"])
    print("Kontsulta:", emaitza["kontsulta"])
    if emaitza["errorea"]:
        print("Errorea:", emaitza["errorea"])
    print(emaitza["erantzuna"])

    # Aldaketa bat bada: pertsonak baieztatu behar du (bai/ez)
    if emaitza["baieztapena"]:
        erabakia = input("Baieztatu? (bai/ez): ").strip().lower() in ("bai", "b", "si", "s", "yes", "y")
        print(baieztatu(emaitza["baieztapena"]["id"], erabakia, emaitza["erregistro_id"])["mezua"])
