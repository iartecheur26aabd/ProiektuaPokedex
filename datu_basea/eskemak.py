# eskemak.py
#
# Bilduma bakoitzaren eskema-baliozkotzea ($jsonSchema).
# bezeroa.py-k bilduma sortzean erabiltzen ditu: create_collection(izena, validator=ESKEMAK[izena])
#
# Oharrak:
#  - "additionalProperties": False -> eskeman ez dagoen eremurik ez da onartzen.
#    Horregatik "_id" ere deklaratu behar da (MongoDB-k automatikoki gehitzen du).
#  - MongoDB-k ez du kanpo-gakorik egiaztatzen: eskemak IDa "int" dela egiaztatzen du,
#    baina ez beste bilduman existitzen dela.

# Errepikatzen diren zatiak
OBJECT_ID = {"bsonType": "objectId"}
ID_POSITIBOA = {"bsonType": "int", "minimum": 1}
TESTUA = {"bsonType": "string", "minLength": 1}
ID_ZERRENDA = {
    "bsonType": "array",
    "uniqueItems": True,
    "items": ID_POSITIBOA,
}


ESKEMAK = {
    # ------------------------------------------------------------------ motak
    "motak": {
        "$jsonSchema": {
            "bsonType": "object",
            "title": "Pokémon motak",
            "required": ["mota_id", "izena", "kalte_erlazioak"],
            "additionalProperties": False,
            "properties": {
                "_id": OBJECT_ID,
                "mota_id": {
                    **ID_POSITIBOA,
                    "description": "Motaren IDa (PokéAPI). Derrigorrezkoa eta positiboa."
                },
                "izena": {
                    **TESTUA,
                    "description": "Motaren izena (fire, water...). Derrigorrezkoa."
                },
                "kalte_erlazioak": {
                    "bsonType": "object",
                    "description": "Mota honek beste motei egiten dien kaltea.",
                    "required": ["kalte_bikoitza_id", "kalte_erdia_id", "kalterik_ez_id"],
                    "additionalProperties": False,
                    "properties": {
                        "kalte_bikoitza_id": {
                            **ID_ZERRENDA,
                            "description": "Kalte bikoitza egiten dien moten IDak -> motak.mota_id"
                        },
                        "kalte_erdia_id": {
                            **ID_ZERRENDA,
                            "description": "Kalte erdia egiten dien moten IDak -> motak.mota_id"
                        },
                        "kalterik_ez_id": {
                            **ID_ZERRENDA,
                            "description": "Kalterik egiten ez dien moten IDak -> motak.mota_id"
                        }
                    }
                }
            }
        }
    },

    # ------------------------------------------------------------ mugimenduak
    "mugimenduak": {
        "$jsonSchema": {
            "bsonType": "object",
            "title": "Mugimenduak",
            "required": ["mugimendu_id", "izena", "mota_id", "kalte_mota", "pp"],
            "additionalProperties": False,
            "properties": {
                "_id": OBJECT_ID,
                "mugimendu_id": {**ID_POSITIBOA, "description": "Mugimenduaren IDa (PokéAPI)."},
                "izena": {**TESTUA, "description": "Mugimenduaren izena."},
                "mota_id": {**ID_POSITIBOA, "description": "Mugimenduaren mota -> motak.mota_id"},
                "kalte_mota": {
                    "enum": ["physical", "special", "status"],
                    "description": "Kalte mota: fisikoa, berezia edo egoerakoa."
                },
                "potentzia": {
                    "bsonType": ["int", "null"],
                    "minimum": 0,
                    "description": "Potentzia. null egoera-mugimenduetan (adib. growl)."
                },
                "zehaztasuna": {
                    "bsonType": ["int", "null"],
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Zehaztasuna ehunekotan (0-100). null beti asmatzen badu."
                },
                "pp": {
                    "bsonType": "int",
                    "minimum": 0,
                    "description": "Erabilera kopurua (Power Points)."
                }
            }
        }
    },

    # -------------------------------------------------------------- objektuak
    "objektuak": {
        "$jsonSchema": {
            "bsonType": "object",
            "title": "Objektuak",
            "required": ["objektu_id", "izena", "kategoria", "kostua", "efektua"],
            "additionalProperties": False,
            "properties": {
                "_id": OBJECT_ID,
                "objektu_id": {**ID_POSITIBOA, "description": "Objektuaren IDa (PokéAPI)."},
                "izena": {**TESTUA, "description": "Objektuaren izena."},
                "kategoria": {
                    "bsonType": ["string", "null"],
                    "description": "Kategoria (standard-balls, healing, evolution...)."
                },
                "kostua": {
                    "bsonType": "int",
                    "minimum": 0,
                    "description": "Prezioa dendan. Ezin da negatiboa izan."
                },
                "efektua": {"bsonType": "string", "description": "Objektuaren deskribapena."}
            }
        }
    },

    # ----------------------------------------------------------- trebetasunak
    "trebetasunak": {
        "$jsonSchema": {
            "bsonType": "object",
            "title": "Trebetasunak",
            "required": ["trebetasun_id", "izena", "jatorrizko_belaunaldia", "efektua"],
            "additionalProperties": False,
            "properties": {
                "_id": OBJECT_ID,
                "trebetasun_id": {**ID_POSITIBOA, "description": "Trebetasunaren IDa (PokéAPI)."},
                "izena": {**TESTUA, "description": "Trebetasunaren izena."},
                "jatorrizko_belaunaldia": {
                    "bsonType": "string",
                    "pattern": "^generation-[ivx]+$",
                    "description": "Agertu zen belaunaldia (generation-iii, generation-iv...)."
                },
                "efektua": {"bsonType": "string", "description": "Trebetasunaren deskribapena."}
            }
        }
    },

    # ---------------------------------------------------------------- pokemon
    "pokemon": {
        "$jsonSchema": {
            "bsonType": "object",
            "title": "Pokémonak (lehen 151ak)",
            "required": [
                "pokedex_id", "izena", "altuera_m", "pisua_kg", "oinarrizko_esperientzia",
                "estatistikak", "mota_id", "trebetasunak", "mugimendu_id", "espeziea", "irudia"
            ],
            "additionalProperties": False,
            "properties": {
                "_id": OBJECT_ID,
                "pokedex_id": {
                    "bsonType": "int",
                    "minimum": 1,
                    "maximum": 151,
                    "description": "Pokédex zenbakia (1-151)."
                },
                "izena": {**TESTUA, "description": "Pokémonaren izena."},
                "altuera_m": {
                    "bsonType": ["double", "int"],
                    "minimum": 0,
                    "description": "Altuera metrotan."
                },
                "pisua_kg": {
                    "bsonType": ["double", "int"],
                    "minimum": 0,
                    "description": "Pisua kilotan."
                },
                "oinarrizko_esperientzia": {
                    "bsonType": "int",
                    "minimum": 0,
                    "description": "Garaitzean ematen duen oinarrizko esperientzia."
                },

                # Azpidokumentua
                "estatistikak": {
                    "bsonType": "object",
                    "description": "Oinarrizko estatistikak.",
                    "required": [
                        "hp", "erasoa", "defentsa", "eraso_berezia", "defentsa_berezia", "abiadura"
                    ],
                    "additionalProperties": False,
                    "properties": {
                        "hp": {"bsonType": "int", "minimum": 1, "maximum": 255},
                        "erasoa": {"bsonType": "int", "minimum": 1, "maximum": 255},
                        "defentsa": {"bsonType": "int", "minimum": 1, "maximum": 255},
                        "eraso_berezia": {"bsonType": "int", "minimum": 1, "maximum": 255},
                        "defentsa_berezia": {"bsonType": "int", "minimum": 1, "maximum": 255},
                        "abiadura": {"bsonType": "int", "minimum": 1, "maximum": 255}
                    }
                },

                # Array sinplea (1 edo 2 mota)
                "mota_id": {
                    **ID_ZERRENDA,
                    "minItems": 1,
                    "maxItems": 2,
                    "description": "Pokémonaren motak (1 edo 2) -> motak.mota_id"
                },

                # Azpidokumentuen arraya
                "trebetasunak": {
                    "bsonType": "array",
                    "minItems": 1,
                    "description": "Trebetasunak -> trebetasunak.trebetasun_id",
                    "items": {
                        "bsonType": "object",
                        "required": ["trebetasun_id", "ezkutukoa_da"],
                        "additionalProperties": False,
                        "properties": {
                            "trebetasun_id": ID_POSITIBOA,
                            "ezkutukoa_da": {
                                "bsonType": "bool",
                                "description": "true bada, trebetasun ezkutua da."
                            }
                        }
                    }
                },

                "mugimendu_id": {
                    **ID_ZERRENDA,
                    "description": "Ikas ditzakeen mugimenduak -> mugimenduak.mugimendu_id"
                },

                # Azpidokumentua (lehen 'espezieak' bilduma zena, 1:1 erlazioa)
                "espeziea": {
                    "bsonType": "object",
                    "description": "Espeziearen datuak.",
                    "required": [
                        "habitata", "kolorea", "harrapaketa_tasa", "kondairazkoa", "mitikoa",
                        "aurreko_eboluzio_id", "eboluzio_objektu_id"
                    ],
                    "additionalProperties": False,
                    "properties": {
                        "habitata": {
                            "bsonType": ["string", "null"],
                            "description": "Non bizi den (forest, cave, sea...)."
                        },
                        "kolorea": {"bsonType": ["string", "null"]},
                        "harrapaketa_tasa": {
                            "bsonType": "int",
                            "minimum": 0,
                            "maximum": 255,
                            "description": "Harrapatzeko erraztasuna (0-255; altuagoa = errazagoa)."
                        },
                        "kondairazkoa": {"bsonType": "bool"},
                        "mitikoa": {"bsonType": "bool"},
                        "aurreko_eboluzio_id": {
                            "bsonType": ["int", "null"],
                            "minimum": 1,
                            "description": "Nondik eboluzionatzen duen -> pokemon.pokedex_id (null: lehena)"
                        },
                        "eboluzio_objektu_id": {
                            "bsonType": ["int", "null"],
                            "minimum": 1,
                            "description": "Eboluzionatzeko objektua -> objektuak.objektu_id"
                        }
                    }
                },

                "irudia": {
                    "bsonType": "string",
                    "pattern": "^https?://",
                    "description": "Irudiaren URLa."
                }
            }
        }
    },

    # ------------------------------------------------------------- kokalekuak
    "kokalekuak": {
        "$jsonSchema": {
            "bsonType": "object",
            "title": "Kokalekuak (1. belaunaldiko jokoak)",
            "required": ["kokaleku_id", "izena", "izen_ofiziala", "lekua", "eskualdea", "pokemonak"],
            "additionalProperties": False,
            "properties": {
                "_id": OBJECT_ID,
                "kokaleku_id": {**ID_POSITIBOA, "description": "Eremuaren IDa (PokéAPI location-area)."},
                "izena": {**TESTUA, "description": "Eremuaren izen teknikoa (viridian-forest-area)."},
                "izen_ofiziala": {**TESTUA, "description": "Izen ofiziala (Viridian Forest)."},
                "lekua": {**TESTUA, "description": "Eremua dagoen lekua."},
                "eskualdea": {
                    "bsonType": ["string", "null"],
                    "description": "Eskualdea (kanto)."
                },

                # Azpidokumentuen arraya, barruan beste arrayak dituena
                "pokemonak": {
                    "bsonType": "array",
                    "minItems": 1,
                    "description": "Hemen ager daitezkeen Pokémonak -> pokemon.pokedex_id",
                    "items": {
                        "bsonType": "object",
                        "required": [
                            "pokedex_id", "bertsioak", "metodoak",
                            "gutxieneko_maila", "gehieneko_maila", "aukera_max"
                        ],
                        "additionalProperties": False,
                        "properties": {
                            "pokedex_id": {"bsonType": "int", "minimum": 1, "maximum": 151},
                            "bertsioak": {
                                "bsonType": "array",
                                "minItems": 1,
                                "uniqueItems": True,
                                "items": {"enum": ["red", "blue", "yellow"]},
                                "description": "Zein jokotan agertzen den."
                            },
                            "metodoak": {
                                "bsonType": "array",
                                "minItems": 1,
                                "uniqueItems": True,
                                "items": {"bsonType": "string"},
                                "description": "Nola lortzen den (walk, surf, old-rod, gift...)."
                            },
                            "gutxieneko_maila": {"bsonType": "int", "minimum": 1, "maximum": 100},
                            "gehieneko_maila": {"bsonType": "int", "minimum": 1, "maximum": 100},
                            "aukera_max": {
                                "bsonType": "int",
                                "minimum": 0,
                                "description": (
                                    "PokéAPI-ko max_chance: metodo guztietako probabilitateen "
                                    "batura. Ez da ehunekoa: 100 baino handiagoa izan daiteke "
                                    "(adib. old-rod 100 + good-rod 25 = 125)."
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
