"""Holt einmal am Tag die CS2-Marktdaten und legt sie klein und lesbar ab. Laeuft auf GitHub, braucht keinen Schluessel.

Quellen: Skinport (Preise und Verkaeufe der letzten 24 Stunden, 7, 30 und 90 Tage), Steam (Ankuendigungen von Valve zu CS2),
ByMykel/CSGO-API (Name, Seltenheit, Bild). Aufruf: python market/fetch.py ZIELORDNER"""
import datetime as dt
import gzip
import json
import sys
import time
from pathlib import Path

import requests

ZIEL = Path(sys.argv[1] if len(sys.argv) > 1 else "out")
ZIEL.mkdir(parents=True, exist_ok=True)
KOPF = {"Accept-Encoding": "br, gzip", "User-Agent": "cs2-market-channel (+https://github.com/noahoehri55-glitch/cs2-market-channel)"}
bericht = {"zeit": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "quellen": {}}


def hole(name, url, **params):
    for versuch in range(3):
        try:
            r = requests.get(url, params=params, headers=KOPF, timeout=90)
            bericht["quellen"][name] = {"status": r.status_code, "bytes": len(r.content), "typ": r.headers.get("content-type", "")}
            if r.status_code == 200:
                return r.json()
            bericht["quellen"][name]["antwort"] = r.text[:200]
            if r.status_code not in (500, 502, 503, 504):
                return None
        except (requests.RequestException, ValueError) as e:
            bericht["quellen"][name] = {"fehler": f"{type(e).__name__}: {str(e)[:200]}"}
        time.sleep(10 * (versuch + 1))
    return None


SP = "https://api.skinport.com/v1"
items = hole("skinport_items", f"{SP}/items", app_id=730, currency="USD")
verlauf = hole("skinport_sales", f"{SP}/sales/history", app_id=730, currency="USD")
news = hole("steam_news", "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/", appid=730, count=15, maxlength=0,
            feeds="steam_community_announcements")

markt = {}
for i in items or []:
    if i.get("min_price") is not None:
        markt[i["market_hash_name"]] = {"ab": i["min_price"], "median": i.get("median_price"), "stueck": i.get("quantity"),
                                        "empfohlen": i.get("suggested_price")}
for v in verlauf or []:
    e = markt.setdefault(v["market_hash_name"], {})
    for lang, kurz in (("last_24_hours", "t1"), ("last_7_days", "t7"), ("last_30_days", "t30"), ("last_90_days", "t90")):
        z = v.get(lang) or {}
        if z.get("volume"):
            e[kurz] = [z.get("median"), z.get("avg"), z.get("min"), z.get("max"), z["volume"]]
bericht["gegenstaende"] = len(markt)
bericht["mit_verkaeufen_7_tage"] = sum(1 for e in markt.values() if "t7" in e)
if markt:
    with gzip.open(ZIEL / "markt.json.gz", "wt", encoding="utf-8") as f:
        json.dump(markt, f, ensure_ascii=False, separators=(",", ":"))
if news:
    (ZIEL / "news.json").write_text(json.dumps(news, ensure_ascii=False, indent=1), encoding="utf-8")
(ZIEL / "bericht.json").write_text(json.dumps(bericht, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(bericht, ensure_ascii=False, indent=1))
sys.exit(0 if markt else 1)
