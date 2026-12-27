"""Einmalig (und wenn neue Skins dazukommen): Hauptfarben aller Skins aus ihren Bildern bestimmen, damit passende
Farb-Kombinationen gefunden werden. Schreibt farben.json (Name -> bis zu vier Farben mit Anteil) und kleine Vorschaubilder.
Aufruf: python market/farben.py ZIELORDNER"""
import concurrent.futures as cf
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import requests

ZIEL = Path(sys.argv[1])
(ZIEL / "klein").mkdir(parents=True, exist_ok=True)
LISTE = "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/api/en/"
s = requests.Session()
skins = [x for x in s.get(LISTE + "skins.json", timeout=60).json() if x.get("image")]
# Gekauft wird meist Field-Tested, und das sieht oft anders aus als neu: also dieses Bild nehmen, wo es eines gibt
gebraucht = {x["skin_id"]: x["image"] for x in s.get(LISTE + "skins_not_grouped.json", timeout=180).json()
             if x.get("image") and (x.get("wear") or {}).get("name") == "Field-Tested" and not x.get("stattrak") and not x.get("souvenir")}
print(len(gebraucht), "Skins mit eigenem Bild fuer Field-Tested")
for x in skins:
    x["image"] = gebraucht.get(x["id"], x["image"])


def eins(x):
    for versuch in range(3):
        try:
            r = s.get(x["image"], timeout=30)
            if r.status_code == 200:
                break
        except requests.RequestException:
            pass
        time.sleep(2 * versuch + 1)
    else:
        return x["id"], None
    b = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_UNCHANGED)
    if b is None or b.ndim != 3 or b.shape[2] != 4:
        return x["id"], None
    klein = cv2.resize(b, (160, round(160 * b.shape[0] / b.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(ZIEL / "klein" / f"{x['id']}.webp"), klein, [cv2.IMWRITE_WEBP_QUALITY, 80])
    px = klein[klein[:, :, 3] > 200][:, :3]
    if len(px) < 50:
        return x["id"], None
    lab = cv2.cvtColor(px.reshape(-1, 1, 3), cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    k = min(5, len(np.unique(lab, axis=0)))
    cv2.setRNGSeed(1)
    _, label, mitte = cv2.kmeans(lab, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
    anteil = np.bincount(label.ravel(), minlength=k) / len(lab)
    rgb = cv2.cvtColor(np.clip(mitte, 0, 255).astype(np.uint8).reshape(-1, 1, 3), cv2.COLOR_LAB2RGB).reshape(-1, 3)
    return x["id"], [[*map(int, rgb[i]), round(float(anteil[i]), 3)] for i in np.argsort(-anteil)]


farben, fehlt = {}, 0
with cf.ThreadPoolExecutor(16) as ex:
    for (ident, f), x in zip(ex.map(eins, skins), skins):
        if f is None:
            fehlt += 1
        else:
            farben[ident] = f
(ZIEL / "farben.json").write_text(json.dumps(farben, separators=(",", ":")), encoding="utf-8")
print(len(farben), "Skins mit Farben,", fehlt, "ohne Bild")
sys.exit(0 if len(farben) > 1500 else 1)
