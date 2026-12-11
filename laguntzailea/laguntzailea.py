# laguntzailea.py
#
# Laguntzailearen logika, TOOL-ekin (5. saioa):
#   1. Galdera + tool-zerrenda bidali LLMari.
#   2. LLMak tool-eskaera bat itzultzen du (kontsulta_exekutatu + argumentuak).
#   3. Guk exekutatzen dugu (tresnak.py), argumentuak egiaztatuta.
#   4. Emaitza LLMari itzuli ("role": "tool" mezua).
#   5. LLMak azken erantzuna sortzen du, datu errealekin.
# Begizta bat da: errore bat badago, LLMak berriz saia daiteke (gehienez GEHIENEZKO_URRATSAK).
#
# Terminaletik (proba_ollama.py) eta webetik (app.py) erabiltzen da.

import json
import os
import re
import time

import ollama

from aginteak import (ERANTZUN_SISTEMA, ESTATISTIKA_EREDUAK, HABITAT_EREDUAK, HABITAT_TESTUINGURUA,
                      MOTA_HITZAK, MOTA_TESTUINGURUA, SISTEMA)
from skill_kargatzailea import aktibatu_skill, aukeratu_skillak, prestatu_galdera
from erregistroa import erregistratu, erregistratu_erabakia
from tresnak import (EREMUAK, MAX_EMAITZAK, TRESNAK, baieztatu_aldaketa, db,  # noqa: F401
                     egiaztatu, exekutatu_tresna)

# Eredua aldagai batekin aukera daiteke, kodea aldatu gabe:
#     POKEDEX_MODELOA=qwen2.5:14b python3 probak.py
MODELOA = os.environ.get("POKEDEX_MODELOA", "qwen2.5:7b")

# num_ctx: prompt-a (~6000 token) + tool-emaitzak sartzeko lekua.
# num_predict: erantzun bakoitzaren token kopuru maximoa. Mugarik gabe, eredua batzuetan
#   amaierarik gabe idazten geratzen da eta Ollama blokeatzen du.
AUKERAK = {"num_ctx": 12288, "temperature": 0, "num_predict": 1024}

# Ollama-ren bezeroa denbora-muga batekin: Ollama blokeatzen bada, webak ez du
# betiko itxaroten; errore bat ematen du eta erabiltzaileari esaten zaio.
OLLAMA_DENBORA_MUGA = 90  # segundo
ollama_bezeroa = ollama.Client(timeout=OLLAMA_DENBORA_MUGA)

# Begizta amaigabeak saihesteko (skills saioa, 26. diap.). Ohiko kasua: skill-a aktibatu (1)
# + kontsulta (1) + erantzuna (1); gainerakoak baliabide bat irakurtzeko edo zuzentzeko.
GEHIENEZKO_URRATSAK = 6
MAX_IRUDIAK = 24         # webean erakusten diren Pokémon txartel kopuru maximoa

# raw.githubusercontent.com sare batzuetan blokeatuta dago; jsDelivr-ek irudi berberak ematen ditu
GITHUB_RAW = "https://raw.githubusercontent.com/PokeAPI/sprites/master/"
JSDELIVR = "https://cdn.jsdelivr.net/gh/PokeAPI/sprites@master/"


# =============================================================================
# PYTHON-EN PISTAK: motak eta habitatak (zerrenda itxiak, regex bidez)
# =============================================================================

# Beste hitz batzuen hasiera izan daitezkeen erro laburrak (su-ge, ur-te, lur-ralde...)
ERRO_LABURRAK = {"su", "ur", "lur"}


def detektatu_motak(galdera: str) -> list[tuple[int, str]]:
    """
    Galderan aipatzen diren Pokémon motak aurkitu (euskaraz, gaztelaniaz edo ingelesez).
    Adib.: "sua motako pokemonak" -> [(10, "fire")]
    """
    testua = galdera.lower()
    if not any(hitza in testua for hitza in MOTA_TESTUINGURUA):
        return []
    aurkituak = []
    for mota_id, (ingelesez, erroak) in MOTA_HITZAK.items():
        for erroa in erroak:
            if erroa in ERRO_LABURRAK:
                # Erro laburrak: atzizki zehatzekin edo "mota"-ren ondoan bakarrik.
                # "sua", "suzko", "su motako", "ura", "lurra" bai; "suge" edo gaztelaniazko "su" ez.
                eredua = (rf"\b{erroa}(?:a|ak|ra\w*|rezko\w*|zko\w*|ezko\w*)\b"
                          rf"|\b{erroa}\s+mota")
            else:
                # Hitzaren hasieran: "elektriko" -> "elektrikoak", "elektrikoa"...
                eredua = rf"\b{re.escape(erroa)}\w*"
            if re.search(eredua, testua):
                aurkituak.append((mota_id, ingelesez))
                break
    return aurkituak


def detektatu_habitatak(galdera: str) -> list[str]:
    """
    Galderan aipatzen diren habitatak aurkitu.
    Adib.: "itsasoan bizi diren pokemonak" -> ["sea"]
    """
    testua = galdera.lower()
    if not any(hitza in testua for hitza in HABITAT_TESTUINGURUA):
        return []
    return [
        habitata
        for habitata, ereduak in HABITAT_EREDUAK.items()
        if any(re.search(eredua, testua) for eredua in ereduak)
    ]


def detektatu_estatistikak(galdera: str) -> list[tuple[str, str]]:
    """
    Galderan aipatzen diren estatistikak aurkitu (eremua, izena gaztelaniaz).
    Adib.: "50 eraso berezi baino gehiago" -> [("estatistikak.eraso_berezia", "ataque especial")]
    Aurkitutako zatia testutik kentzen da: "eraso berezi" ez da "eraso" (erasoa) ere izango.
    """
    testua = galdera.lower()
    aurkituak = []
    for eremua, izena, ereduak in ESTATISTIKA_EREDUAK:
        for eredua in ereduak:
            if re.search(eredua, testua):
                aurkituak.append((eremua, izena))
                testua = re.sub(eredua, " ", testua)
                break
    return aurkituak


def detektatu_ordena(galdera: str) -> tuple[int, int] | None:
    """
    "Handienak / txikienak / los N con más / menos" motako galderak: (norabidea, N).
    Adib.: "eraso handiena duten 3 pokemonak" -> (-1, 3); "zein da pokemonik txikiena?" -> (1, 1)
    "50 baino gehiago" edo "más de 50" EZ dira ordenak (iragazkiak dira): None.
    """
    testua = galdera.lower()
    if re.search(r"\bbaino\b|\bm[aá]s de \d|\bmenos de \d|\bm[aá]s \w+( \w+)? que\b", testua):
        return None  # konparazioa / iragazkia, ez ordena
    if re.search(r"\bdif[ií]cil\w*|\bf[aá]cil\w*|\bzail\w*|\berraz\w*", testua):
        # "Zailena harrapatzeko" = harrapaketa_tasa BAXUENA: hitzak eta zenbakiak alderantziz doaz.
        # Hemen ez dugu pistarik ematen; skill-ak azaltzen du (zaila = balio baxua).
        return None
    if re.search(r"\b(handien|altuen|azkarren|astunen|gehien|garesti)\w*", testua) or \
            re.search(r"\b(el|la|los|las)\b.*\bm[aá]s\b", testua):
        norabidea = -1
    elif re.search(r"\b(txikien|baxuen|motelen|arinen|gutxien|merke)\w*", testua) or \
            re.search(r"\b(el|la|los|las)\b.*\bmenos\b", testua):
        norabidea = 1
    else:
        return None
    zenbakia = re.search(r"\b(\d+)\b", testua)
    return norabidea, int(zenbakia.group(1)) if zenbakia else 1


def gehitu_pistak(galdera: str) -> str:
    """Galderari Python-ek detektatutako motak, habitatak, estatistikak eta ordena gehitu."""
    mezua = galdera
    ordena = detektatu_ordena(galdera)
    if ordena:
        norabidea, n = ordena
        hitza = "más alto" if norabidea == -1 else "más bajo"
        mezua += (f"\n[ORDEN DETECTADO: los {n} con el valor {hitza} -> "
                  f'{{"$sort": {{CAMPO: {norabidea}}}}} + {{"$limit": {n}}}, sin $match de valores]')
    estatistikak = detektatu_estatistikak(galdera)
    if estatistikak:
        pista = ", ".join(f"{izena} = {eremua}" for eremua, izena in estatistikak)
        mezua += f"\n[ESTADÍSTICA DETECTADA: {pista}]"
    motak = detektatu_motak(galdera)
    if motak:
        pista = ", ".join(f"{ing} = mota_id {mid}" for mid, ing in motak)
        mezua += f"\n[TIPOS DETECTADOS: {pista}]"
    habitatak = detektatu_habitatak(galdera)
    if habitatak:
        mezua += f"\n[HÁBITAT DETECTADO: {', '.join(habitatak)}]"
    return mezua


# =============================================================================
# WEBEKO TXARTELAK
# =============================================================================

def _bildu_izenak(datua, izenak: list):
    """Emaitzan agertzen diren 'izena' balio guztiak bildu (azpidokumentuetan ere)."""
    if isinstance(datua, dict):
        for gakoa, balioa in datua.items():
            if gakoa == "izena" and isinstance(balioa, str):
                izenak.append(balioa)
            else:
                _bildu_izenak(balioa, izenak)
    elif isinstance(datua, list):
        for elementua in datua:
            _bildu_izenak(elementua, izenak)


def bilatu_pokemonak(emaitza: list) -> list[dict]:
    """Emaitzan aipatzen diren Pokémonen irudiak eta motak (webeko txartelentzat)."""
    izenak = []
    _bildu_izenak(emaitza, izenak)
    izenak = list(dict.fromkeys(izenak))  # bikoiztuak kendu, ordena mantenduz
    if not izenak:
        return []

    motak = {m["mota_id"]: m["izena"] for m in db.motak.find({}, {"_id": 0, "mota_id": 1, "izena": 1})}
    aurkituak = {
        p["izena"]: p
        for p in db.pokemon.find(
            {"izena": {"$in": izenak}},
            {"_id": 0, "pokedex_id": 1, "izena": 1, "irudia": 1, "mota_id": 1},
        )
    }
    txartelak = []
    for izena in izenak:
        p = aurkituak.get(izena)
        if p:
            txartelak.append({
                "pokedex_id": p["pokedex_id"],
                "izena": p["izena"],
                "irudia": p["irudia"].replace(GITHUB_RAW, JSDELIVR),
                "motak": [motak.get(m, "?") for m in p["mota_id"]],
            })
        if len(txartelak) >= MAX_IRUDIAK:
            break
    return txartelak


# =============================================================================
# BEGIZTA NAGUSIA
# =============================================================================

def _tresna_emaitza_testua(ondo: bool, emaitza) -> str:
    """Tool-aren emaitza LLMarentzako testu bihurtu."""
    if not ondo:
        return f"ERROR: {emaitza}\nCorrige la consulta y vuelve a llamar a la tool."
    if not emaitza:
        return "[] (la consulta no ha devuelto ningún documento)"
    testua = json.dumps(emaitza[:MAX_EMAITZAK], ensure_ascii=False, default=str)
    if len(emaitza) > MAX_EMAITZAK:
        testua += f"\n(Se muestran {MAX_EMAITZAK} de {len(emaitza)} documentos.)"
    return testua


LISTA_MUGA = 8  # hainbat emaitza baino gehiago badira, zerrenda Python-ek idazten du


def _zerrendako_izenak(emaitza: list) -> list[str]:
    """Emaitza izen-zerrenda soil bat bada (dokumentu bakoitzak 'izena' du), izenak itzuli."""
    if len(emaitza) <= LISTA_MUGA or not all(isinstance(d.get("izena"), str) for d in emaitza):
        return []
    return [d["izena"] for d in emaitza]


def idatzi_zerrenda_erantzuna(izenak: list[str]) -> str:
    """
    Zerrenda luzeak Python-ek idazten ditu OSORIK, kopuru zuzenarekin.
    7B ereduak ezin zituen zerrenda luzeak osorik idatzi (95 emaitzatik 25 inguru aipatzen
    zituen, gehiago zeudela esan gabe), eta sarrera-esaldia ere euskara txarrean idazten zuen.
    """
    zerrenda = ", ".join(izena[:1].upper() + izena[1:] for izena in izenak)
    return f"Datu-basean {len(izenak)} emaitza daude:\n{zerrenda}."


def idatzi_erantzuna(galdera: str, kontsulta: dict, emaitza: list) -> str:
    """
    Azken erantzuna, dei BEREIZI batean: galdera + datuak + erantzuteko argibideak bakarrik.
    Elkarrizketa luzearen amaieran (eskema, skill-a, tool-emaitzak...) ereduak okerrago idazten
    zuen (adib. "ez dago informaziorik" datuak egon arren); testuinguru garbi batekin hobeto.
    """
    galdera_es = kontsulta.get("galdera_es") or galdera
    izenak = _zerrendako_izenak(emaitza)
    if izenak:
        return idatzi_zerrenda_erantzuna(izenak)
    erantzuna = ollama_bezeroa.chat(
        model=MODELOA,
        messages=[
            {"role": "system", "content": ERANTZUN_SISTEMA},
            {"role": "user", "content": f"Pregunta: {galdera}\n"
                                        f"Pregunta en español: {galdera_es}\n"
                                        f"Datos: {_tresna_emaitza_testua(True, emaitza)}"},
        ],
        options=AUKERAK,
    )
    return (erantzuna.message.content or "").strip()


def _galdetu_barrua(galdera: str) -> dict:
    """
    Galdera bati erantzun, tool-ak eta skill-ak erabiliz. Itzultzen du:
      erantzuna    -> testua hizkuntza naturalean
      kontsulta    -> ondo exekutatutako azken kontsulta (galdera_es, bilduma, pipeline)
      emaitza      -> MongoDB-k itzulitako datuak
      pokemonak    -> emaitzan aipatutako Pokémonen txartelak (irudia, motak)
      tresna_deiak -> LLMak egindako tool-dei guztiak (izena, argumentuak, ondo/errorea)
      skillak      -> aktibatutako skill-ak (ereduak edo erabiltzaileak /izena bidez)
      errorea      -> errore-mezua, ezer gaizki joan bada
    """
    # Skill-ak aktibatzeko hiru bide (6. saioa):
    #   1. Erabiltzaileak: "/izena galdera" (prestatu_galdera).
    #   2. Python-ek, hitz-gakoen bidez: /izena automatikoa (aukeratu_skillak).
    #   3. Ereduak, aktibatu_skill tool-arekin (beste biek ezer aktibatu ez badute).
    erabiltzaile_mezua, eskuz_aktibatua = prestatu_galdera(gehitu_pistak(galdera))
    galdera_garbia = galdera.split(" ", 1)[1] if eskuz_aktibatua else galdera
    automatikoak = [] if eskuz_aktibatua else aukeratu_skillak(galdera)
    if automatikoak:
        erabiltzaile_mezua = ("\n\n".join(aktibatu_skill(izena) for izena in automatikoak)
                              + "\n\n" + erabiltzaile_mezua)
    mezuak = [
        {"role": "system", "content": SISTEMA},
        {"role": "user", "content": erabiltzaile_mezua},
    ]
    kontsulta, emaitza, tresna_deiak = None, [], []
    skillak = [eskuz_aktibatua] if eskuz_aktibatua else list(automatikoak)
    azken_errorea = None
    oroigarria_bidalita = False

    def emaitza_hiztegia(erantzun_testua: str, errorea=None, baieztapena=None) -> dict:
        return {
            "baieztapena": baieztapena,
            "erantzuna": erantzun_testua,
            "kontsulta": kontsulta,
            "emaitza": emaitza[:MAX_EMAITZAK],
            "pokemonak": bilatu_pokemonak(emaitza),
            "tresna_deiak": tresna_deiak,
            "skillak": skillak,
            "errorea": errorea,
        }

    for _ in range(GEHIENEZKO_URRATSAK):
        erantzuna = ollama_bezeroa.chat(
            model=MODELOA, messages=mezuak, tools=TRESNAK, options=AUKERAK
        )
        mezua = erantzuna.message

        # --- Tool-eskaerarik ez: datu-basea kontsultatu gabe erantzun nahi du
        if not mezua.tool_calls:
            if skillak and not oroigarria_bidalita:
                # Pokémon-galdera da (skill bat aktibo dago) baina kontsultatu gabe erantzun nahi du:
                # memoriatik asmatuko luke. Behin gogoratu kontsulta egin behar duela.
                oroigarria_bidalita = True
                mezuak.append({"role": "assistant", "content": mezua.content or ""})
                mezuak.append({"role": "user", "content":
                               "Ahora llama a kontsulta_exekutatu siguiendo los pasos y ejemplos de "
                               "la skill. No respondas de memoria."})
                continue
            # Galdera ez da Pokémonei buruzkoa (adib. agurra): ereduaren erantzuna bera
            return emaitza_hiztegia((mezua.content or "").strip(), azken_errorea)

        # --- Tool-eskaera(k): guk exekutatu eta emaitza itzuli
        mezuak.append(mezua)
        for deia in mezua.tool_calls:
            izena = deia.function.name
            argumentuak = deia.function.arguments
            if izena == "aktibatu_skill" and argumentuak.get("izena") in skillak:
                # Dagoeneko aktibo: ez errepikatu argibideak, kontsultara bideratu
                ondo, tresna_emaitza = True, (f'La skill {argumentuak.get("izena")} ya está activa '
                                              "(sus instrucciones están arriba). Ahora llama a "
                                              "kontsulta_exekutatu.")
            elif izena == "kontsulta_exekutatu" and not skillak:
                # Prozesua: lehenengo skill-a (adibideak eta urratsak), gero kontsulta
                ondo, tresna_emaitza = False, ("Antes de consultar, activa la skill del tema "
                                               "con aktibatu_skill (mira el catálogo).")
            else:
                ondo, tresna_emaitza = exekutatu_tresna(izena, argumentuak)
            tresna_deiak.append({
                "izena": izena,
                "argumentuak": argumentuak,
                "ondo": ondo,
                "errorea": None if ondo else tresna_emaitza,
            })
            if ondo and isinstance(tresna_emaitza, dict) and tresna_emaitza.get("baieztapena_behar"):
                # Aldaketa prestatuta, EZ exekutatuta: pertsonari baieztapena eskatu
                return emaitza_hiztegia(baieztapen_testua(tresna_emaitza),
                                        baieztapena=tresna_emaitza)
            if ondo and izena == "kontsulta_exekutatu":
                kontsulta, emaitza = argumentuak, tresna_emaitza
            elif ondo and izena == "aktibatu_skill" and argumentuak.get("izena") not in skillak:
                skillak.append(argumentuak.get("izena"))
            elif not ondo:
                azken_errorea = tresna_emaitza
            mezuak.append({
                "role": "tool",
                "tool_name": izena,
                "content": _tresna_emaitza_testua(ondo, tresna_emaitza),
            })

        # Kontsulta ondo joan bada: azken erantzuna dei bereizian idatzi
        if kontsulta is not None:
            return emaitza_hiztegia(idatzi_erantzuna(galdera_garbia, kontsulta, emaitza))

    # Urrats gehiegi: ez da kontsulta zuzen batera iritsi
    return emaitza_hiztegia("No he podido responder a esa pregunta (demasiados pasos).",
                            azken_errorea or "Urrats gehiegi")


# =============================================================================
# BAIEZTAPENA ETA ERREGISTROA
# =============================================================================

def baieztapen_testua(aldaketa: dict) -> str:
    """Baieztapen-galdera, Python-ek idatzita (zehatza izan behar du, ez du LLMak asmatu behar)."""
    izenak = ", ".join(aldaketa["izenak"])
    if aldaketa["mota"] == "aldatu":
        balioak = ", ".join(f"{eremua} = {balioa}" for eremua, balioa in aldaketa["aldaketak"].items())
        return (f"Ziur zaude? {aldaketa['bilduma']} bildumako {aldaketa['kopurua']} dokumentu "
                f"aldatuko dira ({izenak}): {balioak}.")
    return (f"Ziur zaude? {aldaketa['bilduma']} bildumako {aldaketa['kopurua']} dokumentu "
            f"EZABATUKO dira: {izenak}. Ezin da desegin.")


def galdetu(galdera: str, iturria: str = "proba") -> dict:
    """
    Galdera bati erantzun eta eskaera erregistratu (pokedex_log.eskaerak).
    iturria: "web", "terminala" edo "proba" (erregistroan bereizteko).
    """
    hasiera = time.perf_counter()
    emaitza = _galdetu_barrua(galdera)
    emaitza["erregistro_id"] = erregistratu(galdera, emaitza, time.perf_counter() - hasiera,
                                            MODELOA, iturria)
    return emaitza


def baieztatu(aldaketa_id: str, onartua: bool, erregistro_id: str | None = None) -> dict:
    """Pertsonaren erabakia aplikatu (bai/ez) eta erregistroan gorde."""
    erabakia = baieztatu_aldaketa(aldaketa_id, onartua)
    erregistratu_erabakia(erregistro_id, erabakia)
    erabakia.pop("eragiketa", None)
    return erabakia
