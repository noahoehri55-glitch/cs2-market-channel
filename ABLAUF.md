# Täglicher CS2-Clip: Ablauf

Für die tägliche Sitzung mit Claude. Ergebnis: ein fertiger Clip (1080×1920, 60 Bilder je Sekunde, etwa 19 Sekunden, Englisch)
mit Titel und Text, geschickt an Noah. **Veröffentlicht wird nur nach seinem «post».** «skip» heisst: Clip fällt weg.

## Feste Regeln

- Nichts geht ohne Noahs «post» in diesem Chat raus. Eine Freigabe gilt für genau einen Clip.
- Kein Glücksspiel: keine Kistenöffnungen, keine Wettseiten, keine Werbung dafür. Keine Geldversprechen, keine Kauftipps.
- Jede Zahl kommt aus den Marktdaten des Tages (`market-data`), nie aus dem Kopf. Datum und Quelle stehen im Bild.
- Höchstens ein Clip am Tag. Musik nur aus der eigenen Bibliothek, keine fremden Lieder.
- Wird später ein Partnerlink (z. B. Skinport) eingesetzt, muss der Beitrag als Werbung gekennzeichnet sein.

## 1. Daten holen

GitHub holt die Preise jede Nacht (Workflow `market`, Branch `market-data`). Steam und Skinport sind aus der Sitzung nicht erreichbar.

```bash
git fetch -q origin "+refs/heads/*:refs/remotes/origin/*"
mkdir -p /tmp/daten /tmp/farben && git archive origin/market-data | tar x -C /tmp/daten && git archive origin/skin-colours | tar x -C /tmp/farben
cat /tmp/daten/bericht.json      # "zeit" höchstens 36 Stunden alt, alle Quellen status 200; sonst `gh workflow run market.yml` und warten
```

## 2. Idee wählen

```bash
python3 studio/ideen.py /tmp/daten /tmp/farben /tmp/ideen      # Loadouts: Farbe × Budget; die Bögen /tmp/ideen/<farbe>.jpg ansehen
ls clips                                                       # was es schon gab
```

- Das Auge entscheidet: Alle sechs Waffen müssen auf den ersten Blick zur Farbe passen. Eine darf aus der Reihe tanzen, wenn der Text darüber einen Witz macht (Safari Mesh: «Don't judge»).
- In den letzten zehn Clips nicht dieselbe Farbe mit ähnlichem Budget und nicht mehr als zwei gleiche Waffen-Skins.
- Haben Zuschauer unter dem letzten Clip eine Farbe gewünscht, geht sie vor.
- Einzelne Skins darf man tauschen (Preis = `ab` in `markt.json.gz`, mindestens 15 Angebote).

## 3. Text schreiben

```bash
python3 studio/clip.py entwurf /tmp/ideen/ideen.json black 5 clips/JJJJ-MM-TT-black-loadout-five-dollars /tmp/daten
```

Danach `clip.json` von Hand bearbeiten: höchstens ein Witz (`joke`: Zeile, Stichwort, Text auf dem Schildchen), `title`, `caption`
(Preise, Quelle, Datum, Frage, drei Hashtags). Die AWP heisst in der Aufnahme «op», so sprechen Spieler sie aus. Namen, die die Stimme
falsch lesen könnte, im Text lautgetreu schreiben («PC Green», «Led Conduit») und `name_word` anpassen; im Bild steht der richtige Name.

```bash
python3 studio/clip.py pruefen clips/<name> /tmp/daten         # muss «In Ordnung» sagen, sonst nicht weiter
```

## 4. Bilder und Stimme

`clips/<name>/clip.json` auf dem eigenen Branch `clip/<name>` einchecken, pushen und den Workflow starten:

```bash
gh workflow run clip-files.yml --ref clip/<name> -f clip=<name>     # Bilder im richtigen Zustand, vergrössert, als Aufkleber; Stimme (ElevenLabs)
git fetch -q origin "+refs/heads/clip-files:refs/remotes/origin/clip-files" && git archive origin/clip-files | tar x -C /tmp/fertig
```

Dauert fünf bis zehn Minuten. Eine Aufnahme, die noch zum Text passt, wird nicht neu bezahlt.

## 5. Film und Ton

```bash
node studio/film.cjs bilder /tmp/fertig/<name> 0,1.0,1.7,3.3,5.7,7.6,9.6,12.4,14.9,16.2,17.9      # Standbilder in bild/, alle ansehen
node studio/film.cjs film   /tmp/fertig/<name> /tmp/fertig/<name>/bild.mp4                       # etwa zwei bis drei Minuten
python3 studio/ton.py /tmp/fertig/<name> MUSIK.mp3 20                                            # Musik: render/sound im privaten Projekt football-stats-shorts
ffmpeg -i bild.mp4 -i ton.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -movflags +faststart -shortest clip.mp4
```

Vor dem Schicken prüfen: Nichts überdeckt Preis oder Namen, nichts ragt aus dem Bild, die Summe stimmt mit dem gesprochenen Text überein,
`ton.py` meldet mindestens 9 dB Abstand zwischen Stimme und allem anderen.

## 6. Schicken und warten

MP4 schicken, dazu Titel und Text zum Kopieren und eine Zeile, was im Clip vorkommt. Dann auf «post», «skip» oder eine Änderung warten.

## 7. Nach «post»

1. MP4 in den Branch `fertig` legen (öffentlicher Link nötig, vidIQ holt die Datei dort ab), `vidiq_video_upload` mit dem raw-Link.
2. `vidiq_social_account_list`: nur die CS2-Konten verwenden, nie die Fussball-Konten.
3. `vidiq_social_post_draft_create` für YouTube, Instagram und TikTok. Sichtbarkeit, Kommentare, Musikbestätigung und KI-Kennzeichnung so, wie Noah es festgelegt hat (siehe unten); steht dort nichts, fragen.
4. Entwurf zeigen, `vidiq_social_post_publish`, danach mit `vidiq_social_post_status` prüfen, ob alles wirklich draussen ist, und die Links schicken.
5. Branch `clip/<name>` nach `main` übernehmen, damit der Clip in der Liste steht.

## Von Noah festgelegt

- Konten: noch offen
- Sichtbarkeit, Kommentare, Musikbestätigung bei TikTok, KI-Kennzeichnung der Stimme: noch offen
