"""Aus einem freigestellten Skin-Bild einen Aufkleber machen: Bild, glatter weisser Rand, weicher Schatten.
Aufruf: python3 sticker.py QUELLORDNER ZIELORDNER   (Bilder 1.png, 2.png ...). Schreibt <n>.webp, <n>_rand.webp, <n>_schatten.webp
und masse.json (Breite, Hoehe des Aufklebers samt Rand, alle drei Bilder gleich gross)."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

BREITE = 1240          # so breit ist die Waffe ohne Rand
RAND = 15              # Randstaerke
PLATZ = 90             # Luft fuer Rand und Schatten


def kreis(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def machen(f, ziel):
    b = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
    a = b[:, :, 3]
    ys, xs = np.where(a > 40)
    b = b[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    m = BREITE / b.shape[1]
    # nach Flaeche ausgleichen: kurze Pistolen sollen nicht viel wuchtiger wirken als lange Gewehre
    b = cv2.resize(b, None, fx=m, fy=m, interpolation=cv2.INTER_AREA if m < 1 else cv2.INTER_CUBIC)
    b = cv2.copyMakeBorder(b, PLATZ, PLATZ, PLATZ, PLATZ, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
    a = b[:, :, 3]
    voll = (a > 110).astype(np.uint8) * 255
    zu = cv2.morphologyEx(voll, cv2.MORPH_CLOSE, kreis(RAND + 4))          # enge Luecken schliessen, sonst wird der Rand unruhig
    dick = cv2.dilate(zu, kreis(RAND))
    # kleine Loecher fuellen, grosse (Abzugsbuegel) bleiben offen
    n, lab, st, _ = cv2.connectedComponentsWithStats(255 - dick)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 2600:
            dick[lab == i] = 255
    weich = cv2.GaussianBlur(dick, (0, 0), 7)
    rand = np.clip((weich.astype(np.float32) - 127.5) * 8 + 127.5, 0, 255).astype(np.uint8)   # glatte Kante, etwa 2 px weich
    rand = cv2.max(rand, a)
    h, w = a.shape
    cv2.imwrite(str(ziel / f"{f.stem}.webp"), b, [cv2.IMWRITE_WEBP_QUALITY, 92])
    cv2.imwrite(str(ziel / f"{f.stem}_rand.webp"), cv2.merge([np.full((h, w), 255, np.uint8)] * 3 + [rand]), [cv2.IMWRITE_WEBP_QUALITY, 92])
    klein = cv2.resize(rand, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    s = cv2.resize(cv2.GaussianBlur(klein, (0, 0), 5.5), (w, h), interpolation=cv2.INTER_LINEAR)
    cv2.imwrite(str(ziel / f"{f.stem}_schatten.webp"), cv2.merge([np.zeros((h, w), np.uint8)] * 3 + [s]), [cv2.IMWRITE_WEBP_QUALITY, 80])
    return [w, h]


if __name__ == "__main__":
    q, z = Path(sys.argv[1]), Path(sys.argv[2])
    z.mkdir(parents=True, exist_ok=True)
    masse = {f.stem: machen(f, z) for f in sorted(q.glob("*.png"))}
    (z / "masse.json").write_text(json.dumps(masse))
    print(masse)
