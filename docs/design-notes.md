# Entwurfsnotizen

Dieses Projekt ist eigenständig. Die Notizen unten stammen aus dem Auftrag der früheren Desktop-App (Electron, nicht mehr weiterentwickelt) und halten fest, warum die Regeln und Grenzen so sind, wie sie sind. Sie wurden hierher übernommen, damit dieses Repository ohne ein anderes auskommt.

## Analyseauftrag an das Modell

Die Systemanweisung steht auf Englisch in `image2prompt/prompts.py` (`RULES`). Sie erfasst gezielt, was für die Bildgenerierung zählt:

- Szeneninhalt, Umgebung und relevante Objekte
- Anzahl und Position der Personen
- Kleidung und sichtbare Merkmale
- Körperhaltungen, Gesten, Blickrichtungen und Interaktionen
- Bildausschnitt, Komposition, Perspektive und Tiefenschärfe
- Kamera- und Objektivmerkmale (Brennweitenwirkung, Blende/Bokeh, Kamerahöhe), aber nur wenn sie im Bild sichtbar ableitbar sind. Krea 2 setzt solche Angaben gezielt um.
- Licht, Schatten, Farbpalette und Stimmung
- Sichtbarer Bildstil (Fotografie, Illustration, Comic, Manga, Pixel-Art)
- Linienführung, Schattierung, Oberflächen und Texturen
- Sichtbare Körnung, Rauschen, Unschärfe, Schärfe, niedrige Auflösung, Kompressionsartefakte

Regeln für das Modell, wie sie ursprünglich gedacht waren:

- Sichtbare Merkmale von unsicheren Schlussfolgerungen trennen.
- Kulturelle oder regionale Stilbezeichnungen nur verwenden, wenn konkrete sichtbare Merkmale sie stützen, und dann die Merkmale beschreiben.
- Ein eigenständiger, zusammenhängender englischer Prompt, der Komposition, Pose, Interaktion, Bildausschnitt und relevante Stilmerkmale erhält. Keine wichtigen Elemente erfinden, nie „recreate/copy the reference image“ schreiben.
- Reihenfolge: Das Wichtigste zuerst (Motiv, Personen, Pose, Komposition), danach Licht und Stil, am Ende Feinheiten wie Textur und Artefakte. Die Reihenfolge steht in `DETAILED_SECTIONS` und ist zugleich die Reihenfolge der Abschnitte im JSON-Schema.

### Prompt-Länge

- **Kurz:** etwa 40 bis 80 Wörter (`SHORT_MIN_WORDS`, `SHORT_MAX_WORDS`).
- **Ausführlich:** Obergrenze einstellbar (`max_words`, 80 bis 2000). Ab 250 Wörtern wird abschnittsweise erzeugt (`SECTIONED_MIN_WORDS`).
- **Hintergrund zu `KREA_TOKEN_HINT_WORDS = 380`:** Der offizielle Krea-2-Text-Encoder verarbeitet standardmäßig nur etwa 512 Tokens und schneidet den Rest ab. Das entspricht etwa 350 bis 400 englischen Wörtern. Deshalb gibt es ab etwa 380 Wörtern einen Hinweis neben der Wortanzahl. Prompts werden nie stillschweigend gekürzt.

## Bildübergabe und Sicherheit

**Bilder** (`image_prep.py`)

- Formate PNG, JPEG, WebP; höchstens 20 MB.
- Der Typ wird an den Magic Bytes erkannt, nicht an Endung oder MIME-Typ.
- Vor dem Upload: längste Kante auf höchstens 1536 px, neu als JPEG kodieren. Dadurch fallen EXIF- und GPS-Daten weg.
- Bilder werden nicht dauerhaft gespeichert.

**URLs** (`url_fetch.py`)

- Nur `http:` und `https:`; keine Zugangsdaten in der URL.
- `localhost` und IP-Literale in privaten oder lokalen Bereichen sind gesperrt.
- Der Hostname wird aufgelöst und **alle** Adressen werden geprüft. Gesperrt: Loopback, private Bereiche, Link-Local (auch 169.254.0.0/16), CGNAT 100.64.0.0/10, Multicast, Unspecified, IPv6-Loopback, ULA fc00::/7, Link-Local fe80::/10 und IPv4-mapped-Adressen.
- Weiterleitungen werden einzeln gefolgt (höchstens 3) und jede Station neu geprüft.
- Zeitlimit 15 s, Größengrenze 20 MB; der Download bricht ab, sobald die Grenze überschritten ist. Keine Cookies.
- Bewusst nicht umgesetzt: Schutz gegen DNS-Rebinding durch IP-Pinning. Für den privaten Einsatz ein akzeptiertes Restrisiko.
- Auf RunPod bedeutet „lokal“ das Netz des Pods, nicht der eigene Rechner.
- URLs und Bildinhalte gelten immer als nicht vertrauenswürdig.

## Schlüssel und Modell

- Der API-Schlüssel kommt nur aus `GEMINI_API_KEY` oder `.env`, nie aus einem Node-Eingang. Er erscheint nie in Meldungen, Logs, Tests, Commits oder Workflows.
- Fehlermeldungen sind feste deutsche Texte aus `errors.py`. Fehlertexte von Google oder Request-Objekte werden nie weitergereicht.
- Das Modell wechselt nie automatisch, auch nicht bei Fehlern.
- Test-Schlüssel in Tests sind erkennbar falsch (`FAKE`).
