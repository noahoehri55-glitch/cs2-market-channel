"""Nimmt den Sprechtext eines Clips mit ElevenLabs auf, in einem Zug, damit er natuerlich klingt.
Liest clips/<name>/clip.json ("lines", "voice", "speed"), schreibt clips/<name>/stimme.mp3 und stimme.json:
wann jedes Wort gesprochen wird, je Zeile. Aufruf: python market/stimme.py clips/<name>   (braucht ELEVENLABS_API_KEY)"""
import base64
import hashlib
import json
import os
import sys
from pathlib import Path

import requests

clip = Path(sys.argv[1])
d = json.loads((clip / "clip.json").read_text(encoding="utf-8"))
kennung = hashlib.sha256(json.dumps([d["lines"], d["voice"], d.get("speed")]).encode()).hexdigest()[:16]
if (clip / "stimme.mp3").exists() and json.loads((clip / "stimme.json").read_text(encoding="utf-8")).get("text") == kennung:
    print("Dieser Text ist schon aufgenommen.")
    sys.exit(0)
key = os.environ.get("ELEVENLABS_API_KEY")
if not key:
    sys.exit("Das Secret ELEVENLABS_API_KEY fehlt.")
zeilen = [z.split() for z in d["lines"]]
text = "\n\n".join(" ".join(z) for z in zeilen)
r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{d['voice']}/with-timestamps?output_format=mp3_44100_128",
                  headers={"xi-api-key": key}, timeout=180,
                  json={"text": text, "model_id": "eleven_multilingual_v2",
                        "voice_settings": {"stability": 0.42, "similarity_boost": 0.8, "style": 0.25, "speed": d.get("speed", 1.08)}})
if r.status_code != 200:
    sys.exit(f"ElevenLabs antwortet {r.status_code}: {r.text[:300]}")
a = r.json()
t = a["alignment"]
if "".join(t["characters"]) != text:
    sys.exit("Die Zeiten gehoeren nicht zu diesem Text.")
(clip / "stimme.mp3").write_bytes(base64.b64decode(a["audio_base64"]))
zeiten, i = [], 0
for z in zeilen:
    reihe = []
    for w in z:
        reihe.append([w, round(t["character_start_times_seconds"][i], 3), round(t["character_end_times_seconds"][i + len(w) - 1], 3)])
        i += len(w) + 1
    zeiten.append(reihe)
    i += 1                                   # zwischen zwei Zeilen stehen zwei Zeichen, nicht eins
(clip / "stimme.json").write_text(json.dumps({"text": kennung, "lines": zeiten, "end": t["character_end_times_seconds"][-1]}, indent=1), encoding="utf-8")
print(len(text), "Zeichen aufgenommen,", round(t["character_end_times_seconds"][-1], 1), "Sekunden")
