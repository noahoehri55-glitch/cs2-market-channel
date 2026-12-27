"""Clip vorbereiten und pruefen.

    python3 studio/clip.py entwurf IDEEN.json FARBE BUDGET clips/<name> DATEN    clip.json mit Standardtext anlegen
    python3 studio/clip.py pruefen clips/<name> DATEN                          Zahlen, Text und Regeln pruefen (vor der Aufnahme)

DATEN ist der Ordner mit bericht.json und markt.json.gz (Branch market-data).
Der Standardtext ist nur ein Anfang: Hoechstens ein Witz, kurze Saetze, Preise genau so gesprochen, wie sie dastehen."""
import datetime as dt
import gzip
import json
import re
import sys
from pathlib import Path

EINER = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
ZEHNER = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
WAFFE = {"Desert Eagle": "Deagle", "USP-S": "USP", "Glock-18": "Glock", "M4A4": "M4", "M4A1-S": "M4", "AWP": "op", "AK-47": "AK"}
REIHE = ["Desert Eagle", "USP-S", "M4A4", "M4A1-S", "AWP", "Glock-18", "AK-47"]
BUDGET = {1: "One dollar", 2: "Two dollars", 5: "Five dollars", 10: "Ten dollars", 20: "Twenty dollars", 50: "Fifty dollars", 100: "One hundred dollars", 200: "Two hundred dollars"}
STIMME = "7QN34D2r3hCNwbOYIeK0"            # Warren (ElevenLabs, laeuft nicht ab)
FARBEN = {"red", "blue", "purple", "gold", "green", "pink", "orange", "black", "white"}
VERBOTEN = re.compile(r"\b(case opening|open(ing)? cases|gambl\w*|casino|bet(ting|s)?|jackpot|coinflip|crash game|roulette|invest\w*|guaranteed|will go up|profit|get rich)\b", re.I)


def zahl(n):
    if n < 20:
        return EINER[n]
    if n < 100:
        return ZEHNER[n // 10] + (f"-{EINER[n % 10]}" if n % 10 else "")
    return f"{EINER[n // 100]} hundred" + (f" {zahl(n % 100)}" if n % 100 else "")


def gesprochen(preis):
    """0.11 -> eleven cents, 1.59 -> one fifty-nine, 2.05 -> two oh five, 7.00 -> seven dollars"""
    d, c = divmod(round(preis * 100), 100)
    if d == 0:
        return f"{zahl(c)} cent" + ("" if c == 1 else "s")
    if c == 0:
        return f"{zahl(d)} dollar" + ("" if d == 1 else "s")
    return f"{zahl(d)} {'oh ' if c < 10 else ''}{zahl(c)}"


def gross(s):
    return s[0].upper() + s[1:]


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def zeigen(p):
    return f"{round(p * 100)}¢" if p < 1 else f"${p:.2f}"


def tag(daten):
    z = dt.datetime.fromisoformat(json.loads((daten / "bericht.json").read_text())["zeit"].replace("Z", "+00:00"))
    return z, f"{z:%b} {z.day}"


def entwurf(ideen, farbe, budget, ordner, daten):
    i = next((x for x in json.loads(Path(ideen).read_text()) if x["color"] == farbe and x["budget"] == int(budget)), None)
    if not i:
        sys.exit(f"Keine Idee fuer {farbe} unter ${budget}.")
    skins = sorted(i["skins"], key=lambda s: REIHE.index(s["name"].split(" | ")[0]))
    zeilen, aus = [f"{BUDGET[i['budget']]}. Six guns. All {farbe}."], []
    for s in skins:
        w, rest = s["name"].split(" | ")
        name, zustand = rest[:-1].rsplit(" (", 1)
        p = gesprochen(s["price"])
        zeilen.append(f"The op is {name}. {gross(p)}." if w == "AWP" else f"And the AK, {name}: {p}." if w == "AK-47" else f"{WAFFE[w]}, {name}: {p}.")
        aus.append({"name": s["name"], "price": s["price"], "name_word": name.split()[0], "price_word": p.split()[0]})
    summe = round(sum(s["price"] for s in skins), 2)
    zeilen += [f"{gross(gesprochen(summe))}. You keep the change.", "Which color next?"]
    alle_ft = all("(Field-Tested)" in s["name"] for s in skins)
    clip = {"look": "loadout", "color": farbe, "budget": i["budget"], "headline": [f"FULL {farbe.upper()}", "LOADOUT"], "voice": STIMME, "speed": 1.2, "lines": zeilen,
            "cues": {"guns": "six", "color": farbe, "left": "keep"}, "left_text": "left. Keep the change.", "brand": "FULL ECO", "note": f"Lowest Skinport offers, {tag(daten)[1]} · " + ("all Field-Tested" if alle_ft else "Field-Tested or better"),
            "skins": aus, "next": [f for f in ("red", "blue", "purple", "gold", "green") if f != farbe][:4]}
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "clip.json").write_text(json.dumps(clip, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\n".join(zeilen), f"\nSumme {zeigen(summe)} von ${i['budget']}")


def pruefen(ordner, daten):
    d = json.loads((ordner / "clip.json").read_text(encoding="utf-8"))
    markt = json.load(gzip.open(daten / "markt.json.gz"))
    zeit, heute = tag(daten)
    f = []
    n, z = len(d["skins"]), d["lines"]
    if len(z) != n + 3:
        sys.exit(f"{len(z)} Zeilen statt {n + 3}: Anfang, je Waffe eine, Summe, Frage.")
    if d["color"] not in FARBEN:
        f.append(f"unbekannte Farbe {d['color']}")
    if (dt.datetime.now(dt.timezone.utc) - zeit).total_seconds() > 36 * 3600:
        f.append(f"Die Preise sind vom {heute} und damit zu alt.")
    if heute not in d["note"]:
        f.append(f"In der Quellenzeile fehlt das Datum der Preise ({heute}).")
    if "all Field-Tested" in d["note"] and any("(Field-Tested)" not in s["name"] for s in d["skins"]):
        f.append("Nicht alle sind Field-Tested, die Quellenzeile sagt es aber.")
    summe = round(sum(s["price"] for s in d["skins"]), 2)
    if summe > d["budget"]:
        f.append(f"Summe {summe} liegt ueber dem Budget {d['budget']}.")
    if gesprochen(summe) not in z[n + 1].lower():
        f.append(f"Die Summe muss als «{gesprochen(summe)}» gesprochen werden: {z[n + 1]}")
    for i, s in enumerate(d["skins"], 1):
        e = markt.get(s["name"])
        if not e:
            f.append(f"{s['name']}: nicht in den Marktdaten")
            continue
        if e["ab"] != s["price"]:
            f.append(f"{s['name']}: guenstigstes Angebot ist {e['ab']}, im Clip steht {s['price']}")
        if (e.get("stueck") or 0) < 15:
            f.append(f"{s['name']}: nur {e.get('stueck')} Angebote, der Preis waere sofort weg")
        ueblich = (e.get("t7") or e.get("t30") or [None])[0]
        if ueblich and not .6 * ueblich <= s["price"] <= 1.7 * ueblich + .03:
            f.append(f"{s['name']}: {s['price']} passt nicht zu den letzten Verkaeufen ({ueblich})")
        worte = [norm(w) for w in z[i].split()]
        if gesprochen(s["price"]) not in z[i].lower():
            f.append(f"Zeile {i + 1}: der Preis muss als «{gesprochen(s['price'])}» gesprochen werden: {z[i]}")
        if norm(WAFFE[s["name"].split(" | ")[0]]) not in worte:
            f.append(f"Zeile {i + 1}: die Waffe wird nicht genannt: {z[i]}")
        for k in ("name_word", "price_word"):
            if norm(s[k]) not in worte:
                f.append(f"Zeile {i + 1}: das Stichwort «{s[k]}» kommt nicht vor")
        if norm(s["price_word"]) != norm(gesprochen(s["price"]).split()[0]) or worte.index(norm(s["price_word"])) < worte.index(norm(s["name_word"])):
            f.append(f"Zeile {i + 1}: das Preis-Stichwort zeigt nicht auf den Preis")
    for zeile, wort in ((0, d["cues"]["guns"]), (0, d["cues"]["color"]), (n + 1, d["cues"]["left"])) + (((d["joke"]["line"], d["joke"]["word"]),) if d.get("joke") else ()):
        if norm(wort) not in [norm(w) for w in z[zeile].split()]:
            f.append(f"Stichwort «{wort}» fehlt in Zeile {zeile + 1}")
    text = " ".join(z)
    if len(text) > 360:
        f.append(f"{len(text)} Zeichen sind zu lang (hoechstens 360, das sind etwa 20 Sekunden).")
    if VERBOTEN.search(text + " " + d.get("title", "") + " " + d.get("caption", "")):
        f.append("Gluecksspiel, Kistenoeffnen oder Geldversprechen haben hier nichts verloren.")
    for k in ("title", "caption"):
        if not d.get(k):
            f.append(f"{k} fehlt")
    print("\n".join("- " + x for x in f) if f else f"In Ordnung: {n} Waffen, zusammen {zeigen(summe)} von ${d['budget']}, {len(text)} Zeichen, Preise vom {heute}.")
    return not f


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "entwurf":
        entwurf(a[1], a[2], a[3], Path(a[4]), Path(a[5]))
    elif a and a[0] == "pruefen":
        sys.exit(0 if pruefen(Path(a[1]), Path(a[2])) else 1)
    else:
        sys.exit(__doc__)
