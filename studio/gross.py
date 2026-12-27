"""Steam liefert Skin-Bilder nur etwa 500 Punkte breit. Hier werden sie vierfach vergroessert (Real-ESRGAN ueber ncnn, ohne
Grafikkarte, etwa 40 bis 70 Sekunden je Bild), damit sie im Hochformat-Video scharf sind.
Aufruf: python3 studio/gross.py QUELLORDNER ZIELORDNER MODELLORDNER"""
import os
import sys
import time
from pathlib import Path

import cv2
import ncnn
import numpy as np


def netz(ordner):
    n = ncnn.Net()
    n.opt.num_threads = os.cpu_count() or 2
    n.opt.use_vulkan_compute = False
    if n.load_param(str(ordner / "realesrgan-x4plus.param")) or n.load_model(str(ordner / "realesrgan-x4plus.bin")):
        sys.exit("Das Modell zum Vergroessern fehlt.")
    return n


def vier(n, bgr, kachel=160, rand=12):
    """BGR vierfach vergroessern, in Kacheln mit Rand, damit der Speicher reicht."""
    h, w = bgr.shape[:2]
    aus = np.zeros((h * 4, w * 4, 3), np.uint8)
    p = cv2.copyMakeBorder(bgr, rand, rand, rand, rand, cv2.BORDER_REFLECT_101)
    for y in range(0, h, kachel):
        for x in range(0, w, kachel):
            hh, ww = min(kachel, h - y), min(kachel, w - x)
            k = np.ascontiguousarray(p[y:y + hh + 2 * rand, x:x + ww + 2 * rand])
            ein = ncnn.Mat.from_pixels(k, ncnn.Mat.PixelType.PIXEL_BGR2RGB, k.shape[1], k.shape[0])
            ein.substract_mean_normalize([], [1 / 255.0] * 3)
            ex = n.create_extractor()
            ex.input("data", ein)
            _, out = ex.extract("output")
            o = np.clip(np.array(out).transpose(1, 2, 0) * 255 + .5, 0, 255).astype(np.uint8)[:, :, ::-1]
            aus[y * 4:(y + hh) * 4, x * 4:(x + ww) * 4] = o[rand * 4:(rand + hh) * 4, rand * 4:(rand + ww) * 4]
    return aus


def bild(n, b):
    ys, xs = np.where(b[:, :, 3] > 4)
    b = b[max(0, ys.min() - 6):ys.max() + 7, max(0, xs.min() - 6):xs.max() + 7]
    a = b[:, :, 3]
    # durchsichtige Punkte bekommen die Farbe des naechsten deckenden Punkts, sonst entsteht ein dunkler Saum
    voll = (a > 200).astype(np.uint8)
    _, idx = cv2.distanceTransformWithLabels(1 - voll, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    yy, xx = np.where(voll)
    nr = np.zeros(idx.max() + 1, int)
    nr[idx[yy, xx]] = np.arange(len(yy))
    farbe = b[:, :, :3][yy[nr[idx]], xx[nr[idx]]]
    deck = vier(n, cv2.merge([a, a, a]))[:, :, 1].astype(np.float32)
    return cv2.merge([vier(n, farbe), np.clip((deck - 14) * 255 / 227, 0, 255).astype(np.uint8)])


if __name__ == "__main__":
    quelle, ziel, modell = map(Path, sys.argv[1:4])
    ziel.mkdir(parents=True, exist_ok=True)
    n = netz(modell)
    for f in sorted(quelle.glob("*.png")):
        t = time.time()
        g = bild(n, cv2.imread(str(f), cv2.IMREAD_UNCHANGED))
        cv2.imwrite(str(ziel / f.name), g)
        print(f.name, "->", g.shape[1], "x", g.shape[0], f"in {time.time() - t:.0f} s", flush=True)
