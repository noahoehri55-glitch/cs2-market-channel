"""Holt die Skin-Bilder eines Clips von Steam, jeweils im genannten Zustand (Field-Tested sieht anders aus als Factory New).
Liest clips/<name>/clip.json ("skins": Liste mit Marktnamen) und legt die Bilder in clips/<name>/bilder/<nummer>.png ab.
Aufruf: python market/bilder.py clips/<name>"""
import json
import sys
import time
from pathlib import Path

import requests

SKINS = "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/api/en/skins_not_grouped.json"
clip = Path(sys.argv[1])
namen = [x["name"] for x in json.loads((clip / "clip.json").read_text(encoding="utf-8"))["skins"]]
s = requests.Session()
adresse = {x["market_hash_name"]: x["image"] for x in s.get(SKINS, timeout=120).json() if x.get("market_hash_name")}
(clip / "bilder").mkdir(exist_ok=True)
fehlt = 0
for i, name in enumerate(namen, 1):
    ziel = clip / "bilder" / f"{i}.png"
    if name not in adresse:
        print("unbekannt:", name)
        fehlt += 1
        continue
    beste = b""
    for zusatz in ("", "/2048fx1536f", "/1024fx768f"):   # manche Bilder liegen groesser vor als die normale Ansicht
        for versuch in range(3):
            try:
                r = s.get(adresse[name] + zusatz, timeout=30)
                if r.status_code == 200:
                    breite = int.from_bytes(r.content[16:20], "big") if r.content[:4] == b"\x89PNG" else 0
                    print(name, zusatz or "(normal)", breite, "px breit,", len(r.content), "Bytes")
                    if breite > (int.from_bytes(beste[16:20], "big") if beste else 0):
                        beste = r.content
                    break
            except requests.RequestException as e:
                print("noch einmal:", e)
            time.sleep(2 * versuch + 1)
    if beste:
        ziel.write_bytes(beste)
    else:
        fehlt += 1
sys.exit(1 if fehlt else 0)
