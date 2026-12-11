# skill_kargatzailea.py
#
# SKILL-en sistema (6. saioa: "Skills: sortu eta erabili"), eredu lokalerako guk inplementatuta:
#   1. Aurkitu:    skills/ karpetan SKILL.md duten azpikarpetak bilatu.
#   2. Analizatu:  goiburuko YAML-a irakurri (name, description) eta gorputza gorde.
#   3. Katalogoa:  izenak eta deskribapenak sistema-mezuan sartu (<available_skills>).
#   4. Aktibatu:   ereduak skill bat behar duenean, aktibatu_skill tool-ari deitzen dio.
#   5. Baliabideak: argibideek fitxategi bat aipatzen badute, irakurri_fitxategia tool-arekin.
#
# Pixkanakako kargatzea (progressive disclosure): hasieran katalogoa bakarrik (izena +
# deskribapena); argibide osoak skill-a aktibatzean; baliabideak eskatzen direnean.

import re
from pathlib import Path

import yaml

SKILL_KARPETA = Path(__file__).parent / "skills"
IZEN_EREDUA = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")  # letra xeheak, zenbakiak eta marratxoak


# =============================================================================
# 1-2. AURKITU ETA ANALIZATU
# =============================================================================

def irakurri_skill(bidea: Path) -> dict:
    """SKILL.md bat irakurri: goiburua (YAML) eta gorputza (Markdown) banandu."""
    testua = bidea.read_text(encoding="utf-8")
    _, goiburua, gorputza = testua.split("---", 2)
    meta = yaml.safe_load(goiburua)
    return {
        "name": meta["name"],
        "description": meta["description"],
        "karpeta": bidea.parent,
        "gorputza": gorputza.strip(),
    }


def aurkitu_skillak(karpeta: Path = SKILL_KARPETA) -> dict:
    """skills/*/SKILL.md guztiak kargatu. Ezin bada bat kargatu, abisua eta jarraitu."""
    skillak = {}
    for bidea in sorted(karpeta.glob("*/SKILL.md")):
        try:
            s = irakurri_skill(bidea)
            skillak[s["name"]] = s
        except Exception as e:
            print(f"Abisua: {bidea} ezin izan da kargatu ({e})")
    return skillak


def balidatu_skill(karpeta: Path) -> list[str]:
    """
    Skill baten formatua egiaztatu (6. saioko 1. ariketa). Akatsen zerrenda itzultzen du.
      - SKILL.md existitzen da eta '---' marrekin hasten da
      - name-k arauak betetzen ditu eta karpetaren izen bera da
      - description ez dago hutsik eta 1024 karaktere baino gutxiago ditu
    """
    akatsak = []
    bidea = Path(karpeta) / "SKILL.md"
    if not bidea.is_file():
        return [f"{bidea} ez da existitzen"]
    if not bidea.read_text(encoding="utf-8").startswith("---"):
        akatsak.append("SKILL.md ez da '---' marrekin hasten")
    try:
        s = irakurri_skill(bidea)
    except Exception as e:
        return akatsak + [f"Goiburua ezin da irakurri: {e}"]
    izena = s["name"]
    if not isinstance(izena, str) or len(izena) > 64 or not IZEN_EREDUA.match(izena):
        akatsak.append(f"name ez da zuzena: {izena!r}")
    if izena != Path(karpeta).name:
        akatsak.append(f"name ({izena}) eta karpetaren izena ({Path(karpeta).name}) ez datoz bat")
    deskribapena = s["description"]
    if not deskribapena or len(deskribapena) >= 1024:
        akatsak.append("description hutsik dago edo 1024 karaktere baino gehiago ditu")
    return akatsak


SKILLAK = aurkitu_skillak()


# =============================================================================
# 3. KATALOGOA (sistema-mezuan)
# =============================================================================

def katalogoa(skillak: dict = SKILLAK) -> str:
    """Skill-en izenak eta deskribapenak, XML etiketekin (ereduak testutik bereizteko)."""
    lerroak = ["<available_skills>"]
    for s in skillak.values():
        lerroak += [
            "  <skill>",
            f"    <name>{s['name']}</name>",
            f"    <description>{s['description']}</description>",
            "  </skill>",
        ]
    lerroak.append("</available_skills>")
    return "\n".join(lerroak)


# =============================================================================
# 4-5. TOOL-AK: aktibatu eta baliabideak irakurri
# =============================================================================

def aktibatu_skill(izena: str) -> str:
    """TOOL: skill baten argibide osoak itzuli, eta bere baliabideen zerrenda (irakurri gabe)."""
    if izena not in SKILLAK:
        raise ValueError(f'La skill "{izena}" no existe. Skills: {", ".join(SKILLAK)}')
    s = SKILLAK[izena]
    baliabideak = sorted(
        str(f.relative_to(s["karpeta"]))
        for f in s["karpeta"].rglob("*")
        if f.is_file() and f.name != "SKILL.md"
    )
    return (f'<skill_content name="{izena}">\n{s["gorputza"]}\n\n'
            f'Recursos: {", ".join(baliabideak) or "(ninguno)"}\n</skill_content>')


def irakurri_fitxategia(izena: str, bidea: str) -> str:
    """
    TOOL: skill baten baliabide-fitxategi bat irakurri (adib. references/lekuak.md).
    SEGURTASUNA: bidea ereduak idazten du. "../../.env" bezalako bideekin proiektuko edozein
    fitxategi irakur lezake (path traversal). .resolve()-k ".." desegiten ditu eta
    is_relative_to()-k skill-aren karpetaren barruan dagoela egiaztatzen du.
    """
    if izena not in SKILLAK:
        raise ValueError(f'La skill "{izena}" no existe. Skills: {", ".join(SKILLAK)}')
    karpeta = SKILLAK[izena]["karpeta"].resolve()
    fitxategia = (karpeta / bidea).resolve()
    if not fitxategia.is_relative_to(karpeta):
        raise ValueError("No se pueden leer archivos fuera de la carpeta de la skill.")
    if not fitxategia.is_file():
        raise ValueError(f'El archivo "{bidea}" no existe en la skill "{izena}".')
    return fitxategia.read_text(encoding="utf-8")


SKILL_IZENAK = list(SKILLAK)  # enum-ak ereduari existitzen ez den skill bat asmatzea galarazten dio

SKILL_TRESNAK = [
    {
        "type": "function",
        "function": {
            "name": "aktibatu_skill",
            "description": "Carga las instrucciones completas y los ejemplos de una skill del catálogo.",
            "parameters": {
                "type": "object",
                "properties": {"izena": {"type": "string", "enum": SKILL_IZENAK}},
                "required": ["izena"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "irakurri_fitxategia",
            "description": ("Lee un archivo de recursos de una skill "
                            "(por ejemplo references/lekuak.md)."),
            "parameters": {
                "type": "object",
                "properties": {
                    "izena": {"type": "string", "enum": SKILL_IZENAK},
                    "bidea": {"type": "string"},
                },
                "required": ["izena", "bidea"],
            },
        },
    },
]


# =============================================================================
# ERABILTZAILEAK AKTIBATUTA: /izena
# =============================================================================

def prestatu_galdera(testua: str) -> tuple[str, str | None]:
    """
    Erabiltzaileak "/kokalekuak non dago snorlax?" idazten badu, skill-a zuzenean kargatu
    (ereduaren erabakiaren zain egon gabe). Eredu txikiekin oso erabilgarria (6. saioa, 27. diap.).
    Itzultzen du: (LLMari bidaltzeko testua, aktibatutako skill-a edo None).
    """
    if testua.startswith("/"):
        izena, _, galdera = testua[1:].partition(" ")
        if izena in SKILLAK:
            return aktibatu_skill(izena) + "\n\n" + galdera, izena
    return testua, None


# =============================================================================
# /izena AUTOMATIKOA: hitz-gakoen bidez
# =============================================================================
# 7B ereduak askotan ez du skill-ik aktibatzen edo okerra aukeratzen du (aktibazio-probak:
# 13/24). Horregatik, galderak skill baten hitz-gakoak baditu, Python-ek aktibatzen du
# zuzenean (/izena idatzi balitz bezala). Hitz-gakoak description-eko "Palabras clave:"
# zatitik ateratzen dira: iturri bakarra, ereduarentzat eta Python-entzat.

def _normalizatu(testua: str) -> str:
    """Minuskulaz eta azentu gabe: "Evolución" -> "evolucion"."""
    import unicodedata
    testua = unicodedata.normalize("NFD", testua.lower())
    return "".join(k for k in testua if unicodedata.category(k) != "Mn")


def hitz_gakoak(skill: dict) -> list[str]:
    """description-eko "Palabras clave: a, b / c, d." zatitik hitz-gakoak atera."""
    deskribapena = skill["description"]
    if "Palabras clave:" not in deskribapena:
        return []
    zatia = deskribapena.split("Palabras clave:", 1)[1].rstrip(". ")
    return [_normalizatu(h.strip()) for h in re.split(r"[,/]", zatia) if h.strip()]


LEHENTASUNA = "datuak-aldatu"  # aldaketa-eskaerak beti skill honekin
MAX_SKILL_AUTOMATIKOAK = 2  # galdera mistoak: "tipo planta en Safari Zone" -> pokemon-datuak + kokalekuak


def aukeratu_skillak(galdera: str) -> list[str]:
    """
    Galderarako skill egokienak hitz-gakoen bidez (gehienez 2, puntuazioaren arabera).
    Hitz-gakoak HITZAREN HASIERAN bilatzen dira ("contra" ez da "encontrar"-en barruan aurkitzen),
    eta luzeagoek pisu handiagoa dute (zehatzagoak dira: "de cada tipo" > "cuantos").
    Ezer ez bada aurkitzen: [] (orduan ereduak erabakitzen du aktibatu_skill tool-arekin).
    """
    testua = _normalizatu(galdera)
    puntuazioak = {}
    for izena, s in SKILLAK.items():
        puntuak = sum(len(h) for h in hitz_gakoak(s) if re.search(r"\b" + re.escape(h), testua))
        if puntuak:
            puntuazioak[izena] = puntuak
    ordenatuak = sorted(puntuazioak, key=puntuazioak.get, reverse=True)
    if LEHENTASUNA in ordenatuak:
        # Aldatzeko/ezabatzeko eskaera bat da: skill hori beti lehenengo kargatu
        ordenatuak.remove(LEHENTASUNA)
        ordenatuak.insert(0, LEHENTASUNA)
    return ordenatuak[:MAX_SKILL_AUTOMATIKOAK]


def aukeratu_skill(galdera: str) -> str | None:
    """Skill nagusia (puntuazio handienekoa), edo None."""
    skillak = aukeratu_skillak(galdera)
    return skillak[0] if skillak else None
