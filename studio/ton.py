"""Tonspur eines Clips: Stimme, Musik (tritt zurueck, wenn gesprochen wird) und gerechnete Geraeusche auf den Ereignissen,
die die Seite meldet (toene.json). Aufruf: python3 ton.py CLIPORDNER [MUSIK.mp3 START_SEKUNDE]   ->  ton.wav (48 kHz, -14 LUFS)"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
VERSATZ = 0.10                      # so viel spaeter als im Bildtakt 0 beginnt die Aufnahme (wie in der Seite)
rng = np.random.default_rng(7)
C = Path(sys.argv[1])
info = json.loads((C / "toene.json").read_text())
N = int(SR * info["total"])


def lade(f, start=0.0, dauer=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", str(f)] + (["-t", str(dauer)] if dauer else []) + ["-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)


def zeit(d):
    return np.arange(int(d * SR)) / SR


def band(x, a, b):
    return signal.sosfilt(signal.butter(2, [a, min(b, SR / 2 - 100)], "bandpass", fs=SR, output="sos"), x)


def hoch(x, f):
    return signal.sosfilt(signal.butter(2, f, "highpass", fs=SR, output="sos"), x)


def gleiten(f0, f1, t, tau):
    f = f1 + (f0 - f1) * np.exp(-t / tau)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def kleben():                       # Aufkleber wird aufgeklatscht
    t = zeit(.16)
    return .9 * band(rng.standard_normal(len(t)), 1100, 5200) * np.exp(-t / .016) + .8 * gleiten(190, 85, t, .03) * np.exp(-t / .045)


def schlag():                       # Preis schlaegt ein
    t = zeit(.5)
    k = np.tanh(1.8 * gleiten(170, 46, t, .045) * np.exp(-t / .17))
    return k + .35 * hoch(rng.standard_normal(len(t)), 2500) * np.exp(-t / .010)


def wisch(d=.30, a=500, b=3600):
    t = zeit(d)
    x = rng.standard_normal(len(t))
    out = np.zeros(len(t))
    for i in range(0, len(t), 480):                             # Filter wandert, in Stuecken von 10 ms
        p = i / len(t)
        f = a + (b - a) * np.sin(np.pi * p) ** 1.5
        s = x[max(0, i - 480):i + 960]
        y = band(s, f * .7, f * 1.5)[i - max(0, i - 480):][:960]
        out[i:i + len(y)] += y * np.hanning(960)[:len(y)]
    return out * np.sin(np.pi * np.linspace(0, 1, len(t))) ** 1.4


def flut():
    w = wisch(.55, 250, 5200)
    t = zeit(.9)
    out = np.zeros(int(.9 * SR))
    out[:len(w)] += w
    return out + .9 * np.sin(2 * np.pi * 52 * t) * np.exp(-t / .22) * np.minimum(1, t / .02)


def tick(h=1.0):
    t = zeit(.03)
    return (np.sin(2 * np.pi * 4300 * h * t) + .6 * np.sin(2 * np.pi * 7100 * h * t)) * np.exp(-t / .0035)


def fach():                         # rastet ein wie ein Magazin
    out = np.zeros(int(.20 * SR))
    for wann, v in ((0, .7), (.045, 1.0)):
        t = zeit(.13)
        x = sum(a * np.sin(2 * np.pi * f * t + f) * np.exp(-t / d) for f, a, d in ((1830, .5, .018), (3120, .4, .012), (4710, .3, .008), (240, .8, .025)))
        x += .5 * band(rng.standard_normal(len(t)), 1500, 7000) * np.exp(-t / .006)
        i = int(wann * SR)
        out[i:i + len(x)] += v * x[:len(out) - i]
    return out


def witz():
    t = zeit(.30)
    f = 560 * 2 ** (-t / .22) * (1 + .05 * np.sin(2 * np.pi * 13 * t))
    p = np.cumsum(f) / SR
    return (2 * np.abs(2 * (p % 1) - 1) - 1) * np.minimum(1, t / .008) * np.exp(-t / .13)


def muenze():
    out = np.zeros(int(1.1 * SR))
    for wann, v in ((0, 1.0), (.085, .7)):
        t = zeit(.95)
        x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((2637, .5, .30), (3951, .45, .24), (5320, .3, .16), (7040, .2, .09)))
        i = int(wann * SR)
        out[i:i + len(x)] += v * x[:len(out) - i]
    return out


def norm(x):
    return x / max(1e-9, np.abs(x).max())


spur = np.zeros((N + 2 * SR, 2))
seite = 0


def setzen(x, t, v, p=0.0, vor=0.0):
    i = max(0, int((t - vor) * SR))
    w = (p + 1) * np.pi / 4
    spur[i:i + len(x), 0] += x * v * np.cos(w) * 1.41
    spur[i:i + len(x), 1] += x * v * np.sin(w) * 1.41


for e in info["toene"]:
    k, t, v = e["k"], e["t"], e.get("v", 1)
    seite = -seite if seite else .35
    if k == "kleben":
        setzen(norm(kleben()), t, .15 * v, seite, .02)
    elif k == "schlag":
        setzen(norm(schlag()), t, .38 * v, 0, .03)            # tief und etwas frueher, damit das Preiswort frei bleibt
    elif k == "wisch":
        setzen(norm(wisch()), t, .12 * v, .3, .12)
    elif k == "flut":
        setzen(norm(flut()), t, .34 * v, 0, .10)
    elif k == "zaehlen":
        n = min(e["n"], 26)
        for i in range(n):
            q = i / max(1, n - 1)
            setzen(tick(1 + .25 * q), t + e["d"] * q, .04, .5 - q)
    elif k == "fach":
        setzen(norm(fach()), t, .085 * v, -.2)
    elif k == "witz":
        setzen(norm(witz()), t, .15, .15)
    elif k == "muenze":
        setzen(norm(muenze()), t, .13, .2)

# Stimme: Tiefen weg, etwas Praesenz, leichte Verdichtung
roh = subprocess.run(["ffmpeg", "-v", "error", "-i", str(C / "stimme.mp3"), "-af", "highpass=f=85,equalizer=f=3200:t=q:w=1.1:g=2.5,equalizer=f=240:t=q:w=1:g=-1.5,"
                      "acompressor=threshold=-24dB:ratio=3:attack=6:release=90:makeup=2,loudnorm=I=-16:TP=-2:LRA=6", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
s = np.frombuffer(roh, np.float32).astype(np.float64)
stimme = np.zeros(len(spur))
i = int(VERSATZ * SR)
stimme[i:i + len(s)] = s[:len(stimme) - i]

if len(sys.argv) > 2:
    m = lade(sys.argv[2], float(sys.argv[3]), info["total"] + .5)
    m = m[:len(spur)] / np.sqrt((m ** 2).mean()) * 10 ** (-20 / 20)
    # tritt zurueck, solange gesprochen wird: Huellkurve der Stimme, schnell zu, langsam auf
    h = np.sqrt(signal.sosfiltfilt(signal.butter(2, 12, fs=SR, output="sos"), stimme ** 2).clip(0))
    zu = (h > .02).astype(np.float64)
    zu = signal.lfilter([1 - np.exp(-1 / (.09 * SR))], [1, -np.exp(-1 / (.09 * SR))], zu)
    g = 10 ** (-(10 * np.clip(zu * 1.3, 0, 1)) / 20)
    m = m * g[:len(m), None]
    ende = int(.35 * SR)
    letzte = N
    m[letzte - ende:letzte] *= np.linspace(1, 0, ende)[:, None] ** 1.5
    m[letzte:] = 0
    spur[:len(m)] += m

an = np.abs(stimme[:N]) > .01
mono = spur[:N].mean(axis=1)
print("Stimme liegt", round(20 * np.log10(np.sqrt((stimme[:N][an] ** 2).mean()) / np.sqrt((mono[an] ** 2).mean())), 1), "dB ueber allem anderen")
misch = (spur + stimme[:, None])[:N]
misch[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))[:, None]
misch = np.tanh(misch * .9) / .9
wavfile.write(C / "ton_roh.wav", SR, misch.astype(np.float32))
mess = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(C / "ton_roh.wav"), "-af", "loudnorm=I=-14:TP=-1.2:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(mess[mess.rindex("{"):])
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(C / "ton_roh.wav"), "-af",
                f"loudnorm=I=-14:TP=-1.2:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,"
                "alimiter=limit=0.87:level=false:attack=3:release=60", "-ar", str(SR), "-c:a", "pcm_s16le", str(C / "ton.wav")], check=True)
print("Ton:", round(info["total"], 2), "s, vorher", j["input_i"], "LUFS")
