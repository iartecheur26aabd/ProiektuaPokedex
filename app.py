# app.py
#
# Web interfazea (Flask). Abiarazteko:
#     python3 app.py
# eta nabigatzailean ireki: http://127.0.0.1:5001

import os

import httpx  # ollama liburutegiak erabiltzen du; bere erroreak harrapatzeko
from flask import Flask, jsonify, render_template, request

from laguntzailea.erregistroa import azkenak
from laguntzailea import baieztatu, galdetu

app = Flask(__name__)

# Webeko orri nagusian erakusten diren galdera-adibideak
ADIBIDE_GALDERAK = [
<<<<<<< HEAD
    "Non aurki dezaket pikachu?",
    "¿Qué pokémon son de tipo fuego?",
=======
    "Non aurkitu dezaket pikachu?",
>>>>>>> 2061e5ddbf1c32f2fe2201836632c246592b5fdb
    "Zein dira eraso handiena duten su motako 5 pokemonak?",
    "Zenbat pisatzen du altuera handiena duen pokemon-a?",
    "Fuego Volador motako pokemonetatik zein du pisu handiena?",
    "Aldatu Snorlaxen pisua 1 kg-tara",
    "Ezabatu pikachu datu basetik",
]


@app.get("/")
def hasiera():
    return render_template("index.html", adibideak=ADIBIDE_GALDERAK)


@app.post("/api/galdetu")
def api_galdetu():
    galdera = (request.get_json(silent=True) or {}).get("galdera", "").strip()
    if not galdera:
        return jsonify({"errorea": "Galdera hutsik dago"}), 400
    try:
        return jsonify(galdetu(galdera, iturria="web"))
    except httpx.TimeoutException:
        # Ollama blokeatuta edo oso motel: denbora-muga gainditu da
        return jsonify({"errorea": "El modelo (Ollama) no responde. Prueba a reiniciarlo con: "
                                   "sudo systemctl restart ollama"}), 504
    except httpx.ConnectError:
        return jsonify({"errorea": "No se puede conectar con Ollama. ¿Está en marcha?"}), 503
    except Exception as e:
        # MongoDB martxan ez badago, adibidez
        return jsonify({"errorea": f"Ha ocurrido un error: {e}"}), 500


@app.post("/api/baieztatu")
def api_baieztatu():
    """Pertsonaren erabakia aldaketa baten gainean: {"id": ..., "onartua": true/false}."""
    datuak = request.get_json(silent=True) or {}
    if not datuak.get("id"):
        return jsonify({"ondo": False, "mezua": "id falta da"}), 400
    return jsonify(baieztatu(datuak["id"], bool(datuak.get("onartua")), datuak.get("erregistro_id")))


@app.get("/erregistroa")
def erregistroa_orria():
    """Eskaeren erregistroa: galdera, agregazioa eta eraginkortasuna (eskuz egiaztatzeko)."""
    return render_template("erregistroa.html", eskaerak=azkenak(100))


@app.get("/api/erregistroa")
def api_erregistroa():
    return jsonify(azkenak(int(request.args.get("kopurua", 50))))


if __name__ == "__main__":
    # 5001: 5000 portua beste proiektu batek erabiltzen du
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5001)), debug=True)


#app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5001)), debug=False)