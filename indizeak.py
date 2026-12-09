# indizeak.py
#
# Bilduma bakoitzaren indizeak.
# bezeroa.py-k datuak sartu ONDOREN sortzen ditu: sortu_indizeak(bilduma, INDIZEAK[izena])
#
# Indize bakoitza hiztegi bat da:
#   "gakoak": [(eremua, norabidea), ...]   1 = goranzkoa, -1 = beheranzkoa
#   "bakarra": True  -> unique: ez du balio errepikaturik onartzen
#   "zergatik": ...  -> dokumentazioa: indize honek zein galderari laguntzen dion
#
# Arrau baten gaineko indizeak (mota_id, pokemonak.pokedex_id...) "multikey" bihurtzen
# dira automatikoki: MongoDB-k arrayeko elementu bakoitza indexatzen du.

GORA = 1
BEHERA = -1


INDIZEAK = {
    "pokemon": [
        {
            "gakoak": [("pokedex_id", GORA)],
            "bakarra": True,
            "zergatik": "IDa. $lookup-en helmuga (kokalekuak, eboluzioak). Bikoizturik ez."
        },
        {
            "gakoak": [("izena", GORA)],
            "bakarra": True,
            "zergatik": "'Pikachuren datuak' -> izenez bilatu."
        },
        {
            "gakoak": [("mota_id", GORA)],
            "bakarra": False,
            "zergatik": "Multikey. 'Su motako Pokémonak' -> motaz iragazi."
        },
        {
            "gakoak": [("espeziea.aurreko_eboluzio_id", GORA)],
            "bakarra": False,
            "zergatik": "Azpidokumentuko eremua. Eboluzio-katea $graphLookup-ekin."
        },
        {
            "gakoak": [("estatistikak.erasoa", BEHERA)],
            "bakarra": False,
            "zergatik": "Azpidokumentuko eremua. 'Eraso handiena duten 5ak' -> ordenatu."
        },
    ],

    "motak": [
        {
            "gakoak": [("mota_id", GORA)],
            "bakarra": True,
            "zergatik": "IDa. pokemon.mota_id eta mugimenduak.mota_id-ren $lookup helmuga."
        },
        {
            "gakoak": [("izena", GORA)],
            "bakarra": True,
            "zergatik": "'fire' bezalako izena bere IDra itzultzeko."
        },
    ],

    "mugimenduak": [
        {
            "gakoak": [("mugimendu_id", GORA)],
            "bakarra": True,
            "zergatik": "IDa. pokemon.mugimendu_id-ren $lookup helmuga."
        },
        {
            "gakoak": [("izena", GORA)],
            "bakarra": True,
            "zergatik": "Mugimendu bat izenez bilatu."
        },
        {
            "gakoak": [("mota_id", GORA)],
            "bakarra": False,
            "zergatik": "'Ur motako mugimenduak' -> motaz iragazi."
        },
    ],

    "trebetasunak": [
        {
            "gakoak": [("trebetasun_id", GORA)],
            "bakarra": True,
            "zergatik": "IDa. pokemon.trebetasunak.trebetasun_id-ren $lookup helmuga."
        },
        {
            "gakoak": [("izena", GORA)],
            "bakarra": True,
            "zergatik": "Trebetasun bat izenez bilatu."
        },
    ],

    "objektuak": [
        {
            "gakoak": [("objektu_id", GORA)],
            "bakarra": True,
            "zergatik": "IDa. pokemon.espeziea.eboluzio_objektu_id-ren $lookup helmuga."
        },
        {
            "gakoak": [("izena", GORA)],
            "bakarra": True,
            "zergatik": "Objektu bat izenez bilatu."
        },
    ],

    "kokalekuak": [
        {
            "gakoak": [("kokaleku_id", GORA)],
            "bakarra": True,
            "zergatik": "IDa. Bikoizturik ez."
        },
        {
            "gakoak": [("izena", GORA)],
            "bakarra": True,
            "zergatik": "Eremu bat izenez bilatu."
        },
        {
            "gakoak": [("pokemonak.pokedex_id", GORA)],
            "bakarra": False,
            "zergatik": "Multikey, azpidokumentuen array baten barruan. "
                        "'Non aurki dezaket Pikachu?' -> $lookup pokemon-etik."
        },
    ],
}


def sortu_indizeak(bilduma, indizeak: list[dict]) -> list[str]:
    """Bildumaren indizeak sortzen ditu eta sortutako izenak itzultzen ditu."""
    izenak = []
    for indizea in indizeak:
        izena = bilduma.create_index(indizea["gakoak"], unique=indizea["bakarra"])
        izenak.append(izena)
    return izenak
