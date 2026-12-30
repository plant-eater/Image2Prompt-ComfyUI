# Image2Prompt-ComfyUI

ComfyUI-Nodes, die aus einem Bild einen englischen Prompt für Krea 2 machen.

- **Online:** Google Gemini (Standard `gemini-3.5-flash-lite`) mit deinem eigenen API-Schlüssel.
- **Lokal:** ein Vision-Sprachmodell, das ComfyUI ohnehin geladen hat, z. B. Qwen3-VL 4B aus dem Krea-2-Workflow. Kein Schlüssel, keine Kosten, keine Daten an Google.

## Nodes

### Bild → Krea-Prompt (Kategorie `Image2Prompt`)

| Eingang | Bedeutung |
|---|---|
| `backend` | `online (Gemini)` oder `lokal (CLIP-Eingang)` |
| `length` | `ausführlich` oder `kurz` (höchstens 500 Wörter) |
| `max_words` | Obergrenze in Wörtern, 80–2000, Standard 1000. Für `kurz` gelten höchstens 500, auch wenn hier mehr steht. Die Grenze ist eine Vorgabe an das Modell; der Node schneidet nichts ab. Ab 250 wird der Prompt in acht Abschnitten erzeugt (Pose, Aussehen, Komposition, Licht, Umgebung, Farbe/Stimmung, Stil, Details). Jeder Abschnitt hat eine feste Zuständigkeit, damit nichts doppelt vorkommt. Je nach Bild entstehen etwa 50–100 % der Obergrenze, bei `kurz` also etwa 250–500 Wörter. |
| `user_note` | Eigene Anweisung, Deutsch oder Englisch, z. B. „Mach daraus ein realistisches Foto statt eines Comics“ |
| `model` | Gemini-Modell, nur online. Wird nie automatisch gewechselt. |
| `variation` | Eine neue Zahl erzwingt einen neuen Aufruf; lokal ist sie zugleich der Seed. Das Feld darunter bestimmt, was nach jedem Lauf passiert, siehe [Neuer Prompt bei jedem Lauf](#neuer-prompt-bei-jedem-lauf). |
| `match_size` | An: `width`/`height` folgen dem Seitenverhältnis des Bildes. Aus (Standard): quadratisch mit derselben Pixelzahl. |
| `megapixels` | Pixelzahl für `width`/`height`, Standard 1.0 (z. B. 1024 × 1024), bis 4.2 |
| `image` (optional) | Bild, z. B. von „Load Image“ (dort gehen Datei-Upload, Drag-and-drop und Einfügen). Nur das erste Bild eines Batches wird verwendet. |
| `url` (optional) | Bild-URL, wenn kein Bild angeschlossen ist |
| `clip` (optional) | Nur lokal: das Vision-Sprachmodell, z. B. der CLIPLoader mit `qwen3vl_4b_fp8_scaled.safetensors`, Typ `krea2` |

Ausgänge: `prompt` (Text), `word_count`, `image` (das verwendete Bild, auch wenn es per URL kam), `width` und `height` (auf 16 gerundet). Der Node zeigt den Prompt zusätzlich an und läuft auch, wenn kein Ausgang verbunden ist.

#### Neuer Prompt bei jedem Lauf

ComfyUI führt den Node nur erneut aus, wenn sich ein Eingang ändert. Deshalb bekommt `variation` nach jedem Lauf automatisch eine neue Zahl. Das Feld direkt darunter (`control after generate`) steuert das:

| Wert | Wirkung |
|---|---|
| `randomize` (Standard) | neue Zufallszahl, also bei jedem Lauf ein neuer Prompt |
| `increment` / `decrement` | Zahl plus eins / minus eins |
| `fixed` | Zahl bleibt, der vorhandene Prompt wird wiederverwendet und kostet keinen neuen Aufruf |

- Außer bei `fixed` verbraucht online **jeder Lauf einen Gemini-Aufruf**, auch wenn du nur am Krea-Teil etwas änderst.
- Gefällt dir ein Prompt, stelle auf `fixed`. Die Zahl wurde nach dem Lauf schon gewechselt, der nächste Lauf erzeugt deshalb noch einmal einen neuen Prompt; erst danach bleibt er gleich. Um genau den vorhandenen Prompt zu behalten, kopiere ihn aus der Anzeige.
- Ältere Workflows funktionieren weiter und bekommen beim Öffnen `randomize`. Nach dem Aktualisieren ComfyUI neu starten **und** die Browserseite neu laden.

### Bild aus URL laden

Lädt ein PNG-, JPEG- oder WebP-Bild (max. 20 MB) und gibt es als IMAGE aus. Lokale und private Adressen sind gesperrt, Weiterleitungen werden einzeln geprüft (höchstens 3).

## Einbau in den Krea-2-Workflow

1. Vorlage „Krea 2: Text to Image“ öffnen.
2. **Bild → Krea-Prompt** hinzufügen, ein „Load Image“ an `image` anschließen.
3. Den Ausgang `prompt` an den Prompt-Eingang (`value` bzw. „Text String (User Prompt)“) des Subgraphen „Text to Image (Krea-2 Turbo)“ ziehen.
4. **`prompt_enhance` ausschalten.** Sonst schreibt der Prompt-Enhancer der Vorlage den Prompt auf höchstens 512 Tokens um und hängt einen eigenen Satz an.
5. Bildformat wie im Original: `match_size` einschalten und `width`/`height` an die gleichnamigen Eingänge des Subgraphen ziehen. Ohne diese Verbindung bestimmt der Auflösungs-Node der Vorlage das Format.
6. Für lokal: `backend` auf `lokal (CLIP-Eingang)` und `clip` an einen CLIPLoader mit `qwen3vl_4b_fp8_scaled.safetensors`, Typ `krea2`. Der Loader der Vorlage steckt im Subgraphen; am einfachsten legst du einen zweiten CLIPLoader mit derselben Datei außerhalb an.

Krea selbst empfiehlt lange, detaillierte Prompts. ComfyUI kürzt den Prompt nicht, der Referenzcode von Krea dagegen schneidet nach 512 Tokens ab (etwa 350 bis 400 Wörter). Wie gut Krea 2 in ComfyUI Text jenseits davon umsetzt, ist nicht dokumentiert. Ab 380 Wörtern zeigt der Node deshalb einen Hinweis.

## Installation auf RunPod – Schritt für Schritt

Gilt für die offizielle RunPod-Vorlage „ComfyUI“. Dort liegt ComfyUI unter `/workspace/runpod-slim/ComfyUI`.

### Schritt 1: Warten, bis ComfyUI läuft

Pod starten und warten, bis sich die ComfyUI-Oberfläche im Browser öffnen lässt. Beim **ersten Start eines frischen Pods** kopiert RunPod ComfyUI erst auf das Volume, das kann mehrere Minuten dauern. Vorher fehlen Ordner, und die Befehle unten schlagen fehl.

### Schritt 2: Terminal öffnen

In der RunPod-Konsole beim Pod auf **Connect** klicken und **JupyterLab** (Port 8888) öffnen, dort **File → New → Terminal**. Das Web-Terminal geht genauso.

### Schritt 3: Installieren

Diese drei Zeilen ins Terminal kopieren und mit Enter ausführen:

```bash
cd /workspace/runpod-slim/ComfyUI/custom_nodes
git clone https://github.com/plant-eater/Image2Prompt-ComfyUI.git
/workspace/runpod-slim/ComfyUI/.venv*/bin/python -m pip install -r Image2Prompt-ComfyUI/requirements.txt
```

Die dritte Zeile installiert das Google-Paket `google-genai` in die Python-Umgebung von ComfyUI. Die Umgebung heißt je nach Vorlage z. B. `.venv-cu132`; das `*` findet sie automatisch. Am Ende steht `Successfully installed …` oder `Requirement already satisfied` – beides ist in Ordnung.

### Schritt 4: ComfyUI neu starten

In ComfyUI oben **Manager** öffnen, unten auf **Restart** klicken, warten und die Browserseite neu laden. Den ganzen Pod musst du nicht neu starten.

### Schritt 5: Prüfen

In ComfyUI doppelt auf die leere Arbeitsfläche klicken und nach **Krea-Prompt** suchen. Erscheinen „Bild → Krea-Prompt“ und „Bild aus URL laden“, ist alles fertig.

### Gemini-Schlüssel einrichten (nur für `online (Gemini)`)

Die Umgebungsvariable heißt **`GEMINI_API_KEY`** – genau so, in Großbuchstaben. Andere Namen wie `GOOGLE_API_KEY` liest der Node nicht.

1. RunPod-Konsole → **Secrets** → neues Secret, Name z. B. `gemini_api_key`, Wert: dein Schlüssel.
2. Beim Pod **Edit Pod → Environment Variables** → neue Variable:
   - Key: `GEMINI_API_KEY`
   - Value: `{{ RUNPOD_SECRET_gemini_api_key }}` (hinter `RUNPOD_SECRET_` steht der Name deines Secrets)
3. Speichern. Der Pod startet dabei neu.

Prüfen, ohne den Schlüssel anzuzeigen:

```bash
[ -n "$GEMINI_API_KEY" ] && echo gesetzt || echo fehlt
```

Alternative ohne Secret: im Ordner `custom_nodes/Image2Prompt-ComfyUI/` eine Datei `.env` mit der Zeile `GEMINI_API_KEY=dein-schlüssel` anlegen (Vorlage: `.env.example`). Git ignoriert sie. Die Umgebungsvariable hat Vorrang.

Der Schlüssel ist bewusst kein Eingabefeld am Node: ComfyUI speichert Feldwerte im Workflow und in den Metadaten jedes erzeugten Bildes.

### Häufige Probleme und Fragen

| Was passiert | Bedeutung und Lösung |
|---|---|
| `git clone` meldet `already exists` | Der Node ist schon installiert, z. B. weil das Network Volume ihn vom letzten Pod mitbringt. Stattdessen aktualisieren (siehe unten). |
| Dritte Zeile meldet `No such file or directory` | ComfyUI hat den ersten Start noch nicht beendet. Ein, zwei Minuten warten und die Zeile wiederholen. Den Namen der Umgebung zeigt `ls -d /workspace/runpod-slim/ComfyUI/.venv*`. |
| Ob ComfyUI schon läuft? | `ps -eo pid,args \| grep -i "[m]ain.py"` – leere Ausgabe heißt: startet noch. |
| Node erscheint nicht in der Suche | ComfyUI nicht neu gestartet (Schritt 4) oder Schritt 3 hat einen Fehler gemeldet. Fehlermeldung aus dem Terminal ansehen. |
| Neuer Pod mit **demselben** Network Volume | Nichts zu tun. Node und Google-Paket liegen auf dem Volume. Nur der Schlüssel muss als Umgebungsvariable am neuen Pod eingetragen sein. |
| Neuer Pod **ohne** oder mit neuem Volume | Schritte 1–5 komplett wiederholen. |
| Ganzen Pod neu starten? | Für den Node nicht nötig, Schritt 4 reicht. Wenn doch: im Pod-Menü **Restart Pod**, nicht Stop und Start – nach einem Stop ist die GPU manchmal belegt. |

### Aktualisieren

```bash
cd /workspace/runpod-slim/ComfyUI/custom_nodes/Image2Prompt-ComfyUI && git pull
```

Danach wie in Schritt 4 neu starten und die Browserseite neu laden.

### Selbst an `prompts.py` herumprobieren

- Die Datei liegt unter `custom_nodes/Image2Prompt-ComfyUI/image2prompt/prompts.py` und lässt sich in JupyterLab bearbeiten.
- ComfyUI liest sie nur beim Start: **nach jeder Änderung neu starten** (Schritt 4).
- Vor dem nächsten `git pull` die eigenen Änderungen zurücksetzen, sonst bricht das Update ab:

  ```bash
  cd /workspace/runpod-slim/ComfyUI/custom_nodes/Image2Prompt-ComfyUI && git checkout -- image2prompt/prompts.py
  ```

- Gute Formulierungen am besten notieren und dauerhaft ins Repository übernehmen lassen, sonst gehen sie beim Zurücksetzen verloren.

### Sicherheit auf RunPod

Die ComfyUI-Adresse eines RunPod-Pods ist öffentlich und ohne Passwort. Wer sie kennt, kann den Node ausführen und dein Gemini-Kontingent verbrauchen. Pod-URL nicht weitergeben und den Pod stoppen, wenn du ihn nicht nutzt.

## Datenschutz

- Online gehen Bild und Anweisung an Google, verkleinert auf höchstens 1536 px und neu als JPEG kodiert (EXIF/GPS fallen weg).
- Im kostenlosen Gemini-Tarif darf Google Eingaben und Antworten zur Produktverbesserung nutzen; menschliche Prüfer können sie lesen ([Nutzungsbedingungen](https://aistudio.google.com/docs/terms)).
- Lokal verlässt nichts den Pod.

## Entwicklung

```bash
python3 -m venv .venv
.venv/bin/pip install pytest pillow numpy google-genai
.venv/bin/python -m pytest
```

Die Tests laufen ohne ComfyUI und ohne torch; Gemini und das lokale Modell sind simuliert. `nodes.py` ist die dünne ComfyUI-Schicht und wird nur in echtem ComfyUI geprüft.

Die Regeln in `image2prompt/prompts.py` sind die einzige Quelle der Wahrheit; Hintergrund und Begründung stehen in [docs/design-notes.md](docs/design-notes.md). Der Live-Test gegen die echte Gemini-API (`tests/live/`) läuft nur, wenn `GEMINI_API_KEY` gesetzt ist.

## Bekannte Einschränkungen

- Nur das erste Bild eines Batches; mehrere Bilder und das Speichern der Prompts folgen.
- Lokal gibt es kein erzwungenes JSON-Schema. Die acht Abschnitte entstehen deshalb in acht Aufrufen hintereinander, das dauert länger als online. Ob Qwen3-VL 4B bei expliziten Inhalten antwortet, ist nicht geprüft.
- DNS-Rebinding beim URL-Abruf: Die geprüfte IP wird für die Verbindung nicht festgehalten, ein bewusst akzeptiertes Restrisiko.
