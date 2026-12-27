"""Sucht in den Marktdaten von heute passende Loadouts: sechs Waffen in einer Farbe unter einem Budget.

    python3 studio/ideen.py DATEN FARBEN AUSGABE [farbe ...]

DATEN    Ordner mit markt.json.gz (Branch market-data)
FARBEN   Ordner mit farben.json und klein/ (Branch skin-colours)
AUSGABE  hier landen ideen.json und je Farbe ein Bogen mit den Bildern (zum Ansehen: die Zahlen finden die Farbe, das Auge entscheidet)

Gerechnet wird mit dem guenstigsten Angebot, denn das zahlt man heute. Es zaehlt nur, wenn genug Stuecke da sind und
der Preis zu den Verkaeufen der letzten Tage passt. Skins, deren Preis am Muster haengt (Doppler, Fade, Case Hardened ...), bleiben draussen."""
import colorsys
import gzip
import itertools
import json
import re
import sys
import urllib.request
from pathlib import Path

import cv2
import numpy as np

SKINS = "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/api/en/skins.json"
ZUSTAND = ["Factory New", "Minimal Wear", "Field-Tested"]
MUSTER = re.compile(r"Doppler|Case Hardened|Fade|Crimson Web|Marble|Heat Treated|Vanilla|Souvenir", re.I)
FAECHER = {"Desert Eagle": 0, "USP-S": 1, "Glock-18": 2, "M4A4": 3, "M4A1-S": 3, "AWP": 4, "AK-47": 5}
BUDGETS = [1, 2, 5, 10, 20, 50, 100, 200]
FARBTON = {"red": (346, 14), "orange": (14, 38), "gold": (36, 60), "green": (56, 170), "blue": (180, 250), "purple": (246, 296), "pink": (290, 350)}
MEHR = {"black", "white"}


def anteil(farben, name):
    """Wie viel der Waffe hat diese Farbe? 0 bis 1."""
    s = 0.0
    for r, g, b, w in farben:
        h, sat, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        h *= 360
        if name == "black":
            s += w * (v < .15 or (v < .33 and sat < .22))
        elif name == "white":
            s += w * (v > .62 and sat < .20)
        else:
            a, e = FARBTON[name]
            if ((h >= a or h < e) if a > e else a <= h < e) and sat > .14 and v > .15:
                s += w * min(1.0, 2.1 * sat) * min(1.0, 2.2 * v)      # blasse und dunkle Stellen zaehlen weniger
    return s


def angebot(markt, name):
    """Guenstigstes brauchbares Angebot: (Preis, Zustand, Stueck, Verkaeufe in 30 Tagen)."""
    gut = []
    for z in ZUSTAND:
        e = markt.get(f"{name} ({z})")
        if not e or not e.get("ab") or not e.get("t30") or (e.get("stueck") or 0) < 15 or e["t30"][4] < 8:
            continue
        ueblich = (e.get("t7") or e["t30"])[0]
        if .6 * ueblich <= e["ab"] <= 1.7 * ueblich + .03:
            gut.append((e["ab"], z, e["stueck"], e["t30"][4]))
    return min(gut) if gut else None


def main():
    daten, farbordner, aus = map(Path, sys.argv[1:4])
    wunsch = sys.argv[4:] or [*FARBTON, *sorted(MEHR)]
    aus.mkdir(parents=True, exist_ok=True)
    markt = json.load(gzip.open(daten / "markt.json.gz"))
    farben = json.loads((farbordner / "farben.json").read_text())
    with urllib.request.urlopen(SKINS, timeout=60) as r:
        skins = [x for x in json.load(r) if x["weapon"] and x["weapon"]["name"] in FAECHER and x["id"] in farben and not MUSTER.search(x["name"])]
    preis = {x["id"]: angebot(markt, x["name"]) for x in skins}
    ideen = []
    for farbe in wunsch:
        faecher = [[] for _ in range(6)]
        for x in skins:
            a, p = anteil(farben[x["id"]], farbe), preis[x["id"]]
            if p and a >= .09:
                faecher[FAECHER[x["weapon"]["name"]]].append((round(a, 2), p, x))
        leer = [w for w, f in FAECHER.items() if not faecher[f]]
        if any(not f for f in faecher):
            print(f"{farbe:7s} kein volles Loadout, es fehlt: {', '.join(leer)}")
            continue
        for b in BUDGETS:
            wahl = [sorted((s for s in f if s[1][0] <= b * .8), key=lambda s: -s[0] + .10 * s[1][0] / b)[:7] + sorted(f, key=lambda s: s[1][0])[:2] for f in faecher]
            beste = None
            for k in itertools.product(*wahl):
                summe = sum(s[1][0] for s in k)
                if summe <= b * .97:
                    wert = sum(min(s[0], .7) for s in k) + 1.2 * min(s[0] for s in k)
                    if beste is None or wert > beste[0]:
                        beste = (wert, summe, k)
            if beste:
                ideen.append({"color": farbe, "budget": b, "total": round(beste[1], 2), "score": round(beste[0], 2),
                              "skins": [{"name": f"{s[2]['name']} ({s[1][1]})", "price": s[1][0], "offers": s[1][2], "sales30": s[1][3], "share": s[0], "id": s[2]["id"]} for s in beste[2]]})
        zeilen = []
        for i in [q for q in ideen if q["color"] == farbe]:
            z = [np.full((150, 170, 3), 60, np.uint8)]
            cv2.putText(z[0], f"{farbe} ${i['budget']}", (8, 60), 0, .7, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(z[0], f"= ${i['total']:.2f}  {i['score']}", (8, 95), 0, .55, (160, 255, 160), 1, cv2.LINE_AA)
            for s in i["skins"]:
                g = np.full((150, 200, 3), 238, np.uint8)
                im = cv2.imread(str(farbordner / "klein" / f"{s['id']}.webp"), cv2.IMREAD_UNCHANGED)
                al, (h, w) = im[:, :, 3:4] / 255, im.shape[:2]
                g[2:2 + h, 20:20 + w] = (im[:, :, :3] * al + g[2:2 + h, 20:20 + w] * (1 - al)).astype(np.uint8)
                cv2.putText(g, s["name"].split("|")[1].split("(")[0].strip()[:23], (5, 132), 0, .42, (20, 20, 20), 1, cv2.LINE_AA)
                cv2.putText(g, f"${s['price']:.2f} {''.join(q[0] for q in s['name'].split('(')[-1].replace('-', ' ').split())} {s['share']}", (5, 146), 0, .4, (150, 60, 20), 1, cv2.LINE_AA)
                z.append(g)
            zeilen.append(np.hstack(z))
        if zeilen:
            cv2.imwrite(str(aus / f"{farbe}.jpg"), np.vstack(zeilen), [cv2.IMWRITE_JPEG_QUALITY, 88])
    (aus / "ideen.json").write_text(json.dumps(ideen, indent=1, ensure_ascii=False), encoding="utf-8")
    for i in ideen:
        print(f"{i['color']:7s} unter ${i['budget']:<4d} = ${i['total']:<7.2f} Wert {i['score']:.2f}  " + ", ".join(s["name"].split("|")[1].split("(")[0].strip() for s in i["skins"]))


if __name__ == "__main__":
    main()
