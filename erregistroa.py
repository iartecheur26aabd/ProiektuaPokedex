# erregistroa.py
#
# Eskaeren erregistroa (enuntziatua: "eskaera bakoitza erregistratzen du, baita sortu duen
# agregazioa ere, haren eraginkortasuna eskuz egiaztatzeko").
#
# Datu-base BEREIZI batean gordetzen da ("pokedex_log"): bezeroa.py-k "pokedex" osoa
# ezabatzen du datuak birkargatzean, eta erregistroa galduko litzateke.
#
# Eskaera bakoitzeko gordetzen da: galdera, skill-ak, tool-dei guztiak (agregazioak barne),
# azken kontsulta, dokumentu kopurua, erantzuna, iraupena eta eraginkortasuna (explain).

from datetime import datetime, timezone

from bson import ObjectId
from pymongo import DESCENDING, MongoClient

bezeroa = MongoClient("mongodb://localhost:27017/")
datu_basea = bezeroa["pokedex"]
eskaerak = bezeroa["pokedex_log"]["eskaerak"]
eskaerak.create_index([("data", DESCENDING)])  # azkenak lehenengo erakusteko


def _bildu(datua, gakoa: str, bildumak: list):
    """explain-en emaitzan gako baten balio guztiak bildu (edozein sakoneratan)."""
    if isinstance(datua, dict):
        for k, v in datua.items():
            if k == gakoa:
                bildumak.append(v)
            _bildu(v, gakoa, bildumak)
    elif isinstance(datua, list):
        for elementua in datua:
            _bildu(elementua, gakoa, bildumak)
    return bildumak


def eraginkortasuna(bilduma: str, pipeline: list) -> dict:
    """
    Agregazioaren explain("executionStats") laburtu, eskuz egiaztatzeko:
      - indizeak: erabilitako indizeak (IXSCAN) / COLLSCAN bilduma osoa irakurri badu
      - aztertutako dokumentuak eta gakoak, itzulitakoak
    Dokumentu askoz gehiago aztertzen badira itzultzen direnak baino, kontsulta ez da eraginkorra.
    """
    try:
        explain = datu_basea.command(
            "explain", {"aggregate": bilduma, "pipeline": pipeline, "cursor": {}},
            verbosity="executionStats",
        )
    except Exception as e:
        return {"errorea": str(e)}
    etapak = set(_bildu(explain, "stage", []))
    indizeak = set(_bildu(explain, "indexName", []))
    for erabiliak in _bildu(explain, "indexesUsed", []):  # $lookup-en indizeak
        indizeak |= set(erabiliak)
    return {
        "collscan": "COLLSCAN" in etapak,
        "indizeak": sorted(indizeak),
        "etapak": sorted(etapak),
        "aztertutako_dokumentuak": sum(_bildu(explain, "totalDocsExamined", [])),
        "aztertutako_gakoak": sum(_bildu(explain, "totalKeysExamined", [])),
        "itzulitakoak": sum(_bildu(explain, "nReturned", [])[:1]),
    }


def erregistratu(galdera: str, emaitza: dict, iraupena_s: float, eredua: str,
                 iturria: str) -> str:
    """Eskaera bat gorde. Erregistroaren id-a itzultzen du (baieztapenak lotzeko)."""
    kontsulta = emaitza.get("kontsulta")
    sarrera = {
        "data": datetime.now(timezone.utc),
        "iturria": iturria,  # web / terminala / proba
        "eredua": eredua,
        "galdera": galdera,
        "skillak": emaitza.get("skillak", []),
        "tresna_deiak": emaitza.get("tresna_deiak", []),
        "kontsulta": kontsulta,
        "dokumentu_kopurua": len(emaitza.get("emaitza") or []),
        "erantzuna": emaitza.get("erantzuna"),
        "errorea": emaitza.get("errorea"),
        "iraupena_ms": round(iraupena_s * 1000),
        "eraginkortasuna": (eraginkortasuna(kontsulta["bilduma"], kontsulta["pipeline"])
                            if kontsulta else None),
        "baieztapena": emaitza.get("baieztapena"),
    }
    return str(eskaerak.insert_one(sarrera).inserted_id)


def erregistratu_erabakia(erregistro_id: str | None, erabakia: dict):
    """Aldaketa baten baieztapena (onartua / ezeztatua / baztertua) dagokion eskaeran gorde."""
    if not erregistro_id:
        return
    eskaerak.update_one(
        {"_id": ObjectId(erregistro_id)},
        {"$set": {"baieztapena.egoera": erabakia.get("egoera"),
                  "baieztapena.mezua": erabakia.get("mezua"),
                  "baieztapena.data": datetime.now(timezone.utc)}},
    )


def azkenak(kopurua: int = 50) -> list[dict]:
    """Azken eskaerak (webeko erregistro-orrirako)."""
    zerrenda = []
    for d in eskaerak.find().sort("data", DESCENDING).limit(kopurua):
        d["_id"] = str(d["_id"])
        d["data"] = d["data"].isoformat()
        if d.get("baieztapena") and d["baieztapena"].get("data"):
            d["baieztapena"]["data"] = d["baieztapena"]["data"].isoformat()
        zerrenda.append(d)
    return zerrenda
