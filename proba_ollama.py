# proba_ollama.py
#
# Laguntzailea terminaletik probatzeko. Logika laguntzailea.py-n dago.

from laguntzailea import galdetu

if __name__ == "__main__":
    galdera = input("Galdera: ")
    emaitza = galdetu(galdera)
    print("Kontsulta:", emaitza["kontsulta"])
    print("Emaitza:", emaitza["emaitza"])
    if emaitza["errorea"]:
        print("Errorea:", emaitza["errorea"])
    print(emaitza["erantzuna"])
