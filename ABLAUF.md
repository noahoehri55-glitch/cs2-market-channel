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

## 6. Entwurf anlegen und schicken

1. vidIQ holt Videos nur über einen öffentlichen Link: MP4 in den Branch `uebergabe` pushen (Waisen-Branch, nur diese Datei),
   `vidiq_video_upload` mit `https://raw.githubusercontent.com/noahoehri55-glitch/cs2-market-channel/uebergabe/<name>.mp4`,
   auf `ready` warten und den Branch gleich wieder löschen. Der Link ist damit nur etwa eine Minute offen.
2. `vidiq_social_account_list`: nur die CS2-Konten verwenden, nie die Fussball-Konten (matchdayinnumbers).
3. Ein Entwurf für alle drei Kanäle mit `vidiq_social_post_draft_create`, Einstellungen siehe unten. Ein Entwurf ist noch nicht veröffentlicht.
4. Noah die MP4 schicken, dazu Titel und Text und eine Zeile, was im Clip vorkommt. Kurz, er liest auf dem Handy.
   Dazu schreiben, dass niemand den Ton angehört hat.

Dann warten: «post» heisst veröffentlichen, «skip» heisst Entwurf und Clip verwerfen, alles andere ist ein Änderungswunsch.

## 7. Nach «post»

1. Prüfen, dass die Preise höchstens zwei Tage alt sind. Sonst neu rechnen und noch einmal zeigen.
2. `vidiq_social_post_publish` mit der Revision des gezeigten Entwurfs, danach mit `vidiq_social_post_status` nachsehen,
   ob alles wirklich draussen ist, und die Links schicken. Schlägt etwas fehl: sagen, was, und nicht in Schleife neu versuchen.
3. Branch `clip/<name>` nach `main` übernehmen, damit der Clip in der Liste steht.

## Einstellungen

Kanal: **Full Eco**, Nutzername überall `fullecocs2` (vorgesehen am 27.12.2026; gilt, sobald Noah die Konten angelegt hat).
Der Name steht klein in jedem Clip (`brand` in `clip.json`). Bild und Banner liegen in `marke/`.

Wie beim Fussballkanal, bis Noah etwas anderes sagt; neue Fragen von TikTok oder YouTube beantwortet er, nicht Claude.

- YouTube: öffentlich, Kategorie 20 (Gaming), nicht für Kinder. TikTok und Instagram: KI-Kennzeichnung an, weil die Stimme von einer KI ist.
- **Noch offen:** Konten mit vidIQ verbinden, TikTok-Angaben (wer es sehen darf, Kommentare, Musikbestätigung).
- Bereit für den Start: grünes Loadout für 95 Cent, schwarzes für 4.77 Dollar. Preise vom 27.12.2026, vor dem Posten prüfen.
