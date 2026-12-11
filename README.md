# Pokédex IA — Hizkuntza naturaleko laguntzailea MongoDBrako

Lehen 151 Pokémonen MongoDB datu-base bat, eta hura euskaraz edo gaztelaniaz
kontsultatzeko eta aldatzeko laguntzaile bat (Ollama + `qwen2.5:7b`), web interfazearekin.

Big Data Sistemak eta Adimen Artifizialaren Programazioa irakasgaien proiektu bateratua
(enuntziatua: [`docs/enunciado.pdf`](docs/enunciado.pdf)).

## Egitura

```
app.py                      Web interfazea (Flask) — abiapuntua
templates/, static/         HTML, CSS eta JavaScript

datu_basea/                 BIG DATA: datu-basea sortu eta kargatu
├── dataset_datuak_sortu.py   PokéAPI-tik datuak deskargatu -> datuak/*.json
├── bezeroa.py                JSONak MongoDB-n kargatu (eskemekin eta indizeekin)
├── eskemak.py                6 bildumen $jsonSchema baliozkotzea
├── indizeak.py               Bilduma bakoitzeko indizeak
└── datuak/                   6 bildumen JSON fitxategiak

laguntzailea/               ADIMEN ARTIFIZIALA: laguntzailea
├── laguntzailea.py           galdetu(): pistak -> skill-ak -> tool-ak -> erantzuna
├── tresnak.py                Tool-ak: kontsultatu, aldatu eta ezabatu (baieztapenarekin)
├── skill_kargatzailea.py     Skill-en sistema (katalogoa, aktibatu_skill, irakurri_fitxategia)
├── erregistroa.py            Eskaeren erregistroa + eraginkortasuna (explain)
├── aginteak.py               Prompt-ak eta hiztegiak (motak, habitatak, estatistikak)
└── skills/                   7 skill (SKILL.md): gai bakoitzeko argibideak eta adibideak

docs/                       Enuntziatua
```

## Datu-basea

6 bilduma erlazionatu: `pokemon`, `motak`, `mugimenduak`, `trebetasunak`, `objektuak`,
`kokalekuak`. Dokumentu habiaratuak (`estatistikak`, `espeziea`, `trebetasunak[]`,
`kokalekuak.pokemonak[]`...), eskema-baliozkotzea (`eskemak.py`) eta indizeak (`indizeak.py`).

## Martxan jartzea

Behar dira: MongoDB (`localhost:27017`), Ollama `qwen2.5:7b` ereduarekin, eta Python liburutegiak:

```bash
pip install pymongo ollama flask pyyaml requests
ollama pull qwen2.5:7b
```

Proiektuaren karpeta nagusitik:

```bash
python3 -m datu_basea.dataset_datuak_sortu   # (aukerakoa) datuak PokéAPI-tik berriz deskargatu
python3 -m datu_basea.bezeroa                # datu-basea sortu: eskemak, datuak eta indizeak
python3 app.py                               # web-a: http://127.0.0.1:5001
```

`bezeroa.py`-k `pokedex` datu-basea hutsetik sortzen du (aurretik zegoena ezabatuta).
Eskaeren erregistroa beste datu-base batean dago (`pokedex_log`) eta ez da ezabatzen.

Beste eredu bat erabiltzeko: `POKEDEX_MODELOA=qwen2.5:14b python3 app.py`.

## Laguntzailea nola dabilen

1. **Python-en pistak**: motak, habitatak, estatistikak eta ordena (zerrenda itxiak) detektatu.
2. **Skill-ak**: gaiari dagokion skill-a kargatu (hitz-gakoekin, `/izena` bidez edo ereduak berak).
3. **Tool-ak**: LLMak `kontsulta_exekutatu` eskatzen du; Python-ek egiaztatu eta exekutatzen du.
4. **Erantzuna**: datu errealekin bakarrik; zerrenda luzeak Python-ek idazten ditu osorik.
5. **Aldaketak**: `datuak_aldatu` / `datuak_ezabatu` tool-ek ez dute ezer aldatzen pertsonak
   baieztatu arte (web-eko "Bai / Ez" botoiak).
6. **Erregistroa**: eskaera bakoitza, bere agregazioarekin eta `explain`-ekin: `/erregistroa`.
