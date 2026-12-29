# So funktioniert der Code

Ein Rundgang durch ClosetLens, von außen nach innen. Am besten mit dem geöffneten Code daneben lesen. Eine Tabelle aller
Ordner steht in der [README](../README.md).

## Die Idee in einem Satz

Der Webserver nimmt Aufträge nur an und schreibt sie in die Datenbank. Ein einziger Worker arbeitet sie nacheinander ab,
denn die Modelle teilen sich eine Grafikkarte.

```
Browser ──► web/pages, api ──► services ──► storage (SQLite + Dateien)
                                                 ▲
                                    jobs/worker ─┴─► models (Grafikkarte)
```

Jede Schicht hat eine Aufgabe:

| Schicht | Aufgabe |
|---|---|
| `api/`, `web/pages/` | Anfragen lesen und Antworten bauen, keine Regeln |
| `services/` | die Regeln: Was ist ein Outfit, wann ist ein Teil fertig, was darf man anprobieren? |
| `jobs/worker.py` | entscheidet, welcher Auftrag als Nächstes dran ist |
| `models/` | je eine Klasse pro Modell, hinter einer kleinen Schnittstelle |
| `storage/` | Tabellen und Dateipfade |

## Start der App

[`api/main.py`](../wardrobe/api/main.py), Funktion `lifespan`:

1. Datenbank öffnen und fehlende Spalten ergänzen (`create_db`).
2. Aufträge, die beim letzten Beenden mitten in der Arbeit waren, wieder auf „wartet“ setzen (`reset_stuck_garments`).
3. Drei Modelle laden: Freistellen, Embeddings, Attribute.
4. Den Worker in einem eigenen Thread starten.

Auf dem Mac entfallen die Schritte 2 bis 4 (`models_enabled`). Die Seiten funktionieren trotzdem, nur neue Fotos warten.

## Weg 1: Ein Foto wird zum Kleidungsstück

1. **Upload:** `upload` in [`gallery.py`](../wardrobe/web/pages/gallery.py) ruft `create_garment` auf. Das Foto landet in
   `data/originals`, in der Tabelle `garment` entsteht eine Zeile mit `status = pending`. Die Antwort kommt sofort.
2. **Warten:** Das neue Symbol fragt über htmx alle zwei Sekunden nach seinem Stand (`_icon.html`). Sobald es fertig ist,
   fehlt in der Antwort das `hx-get`, und das Nachfragen hört von selbst auf.
3. **Verarbeiten:** `process_garment` in [`services/garments.py`](../wardrobe/services/garments.py):
   - Hintergrund entfernen (BiRefNet über `rembg`)
   - Attribute erkennen: Kategorie, Farbe und Stil vom eigenen feingetunten Modell, Muster und Material per Zero-Shot
   - Embedding berechnen: 768 Zahlen, die das Aussehen beschreiben
4. **Speichern:** Attribute, Embedding und der Pfad zum Ausschnitt kommen in die Zeile, der Status wird `done`.

Wichtig ist der Fall, dass du ein Teil von Hand korrigierst, während das Modell noch rechnet. Das `UPDATE` für die Attribute
gilt nur, solange der Status `processing` ist. Deine Korrektur setzt ihn auf `done` und gewinnt dadurch immer.

## Weg 2: Suchen und ähnliche Teile

Marqo-FashionSigLIP legt Bilder und Texte in denselben Raum. „red shirt“ wird auch zu 768 Zahlen. Alle Vektoren haben die
Länge 1, deshalb ist die Ähnlichkeit ein einfaches Skalarprodukt: `vectors @ query` in `best_matches`. Ähnliche Teile
funktionieren genauso, nur mit dem Vektor eines Bildes statt eines Textes.

Zero-Shot ist derselbe Trick: Zu jedem erlaubten Wert gibt es einen Text wie „a photo of a red colored garment“, und der
ähnlichste gewinnt ([`zero_shot.py`](../wardrobe/models/zero_shot.py)). Ohne Modelle vergleicht die Suche nur Wörter
(`matches_word`).

## Weg 3: Outfits

[`services/outfits.py`](../wardrobe/services/outfits.py) kommt ohne Modell aus. Jede Kombination bekommt Punkte: plus für die
Saison, minus für mehrere kräftige Farben und für die Mischung aus lässig und formell. Bei Gleichstand entscheidet, wie
ähnlich sich Ober- und Unterteil sehen.

## Weg 4: Anprobe auf dem Foto

1. `start_try_on` in [`web/pages/try_on.py`](../wardrobe/web/pages/try_on.py) prüft die Eingaben.
2. `queue_try_on` in [`services/try_on.py`](../wardrobe/services/try_on.py) legt unter `data/try_on/<id>` das Personenfoto und
   `layers.json` ab, also die Liste der Teile, und trägt den Auftrag ein.
3. Der Worker startet [`render_try_on.py`](../scripts/app/render_try_on.py) als **eigenen Prozess**. FASHN hat eine eigene
   Python-Umgebung, und nach dem Ende ist der Grafikspeicher sicher wieder frei.
4. Das Programm zieht die Teile nacheinander an. Das Ergebnis des einen ist das Personenfoto für das nächste.
5. Danach werden die Fotokopien gelöscht, nur `result.png` bleibt.

**Platz auf der Karte:** App-Modelle und FASHN passen nicht zusammen in 8 GB.
[`graphics_card.py`](../wardrobe/models/graphics_card.py) räumt die Karte deshalb mit `with freed_card(...)` und holt die
Modelle danach zurück. Die Textsuche rechnet so lange auf der CPU. Ein `Lock` im Embedder verhindert, dass das Modell mitten in
einer Suche umzieht.

## Weg 5: Mein Twin

Zwei Schritte, beide im Browser ([`static/twin/body.js`](../wardrobe/web/static/twin/body.js)):

1. **Maße schätzen:** Aus Größe und Gewicht folgen Brust, Taille und so weiter, gelernt aus 2.018 vermessenen Menschen. Ein
   echtes Maßband-Maß verschiebt auch die anderen Werte, weil Maße zusammenhängen.
2. **Körper formen:** Für jedes Maß ist gespeichert, wohin sich jeder Punkt des Körpers bewegt, wenn es um 1 cm wächst.

Die Modelldatei baut [`build_twin.py`](../scripts/app/build_twin.py) einmal vorab. Dieselben Formeln stehen in Python unter
`wardrobe/twin/`, und ein Test vergleicht beide Fassungen.

## Drei Muster, die überall vorkommen

- **`Protocol` statt Vererbung:** `Embedder` beschreibt nur, welche Methoden es geben muss. Die Tests setzen Attrappen ein und
  brauchen deshalb keine Grafikkarte.
- **`Depends` von FastAPI:** Eine Seite sagt, was sie braucht (`session`, `storage`), und bekommt es. Die Tests tauschen
  es gegen eine leere Datenbank ([`conftest.py`](../tests/conftest.py)).
- **Beanspruchen per `UPDATE … WHERE status = pending`:** Wer die Zeile ändert, hat den Auftrag. So wird keiner doppelt gerechnet.

## Was nicht zur laufenden App gehört

- `evaluation/`, `training/`, `compression/` und `scripts/recognition/`: Testdatensatz, Messungen, Training und Verkleinern
  (M4 bis M7). Die App nutzt davon nur das Ergebnis, `data/models/finetune_marqo-last2-ls.pt`, und die Klassen, um es zu laden.
- `scripts/body3d/`: einzelne Werkzeuge für die 3D-Anprobe (M10 bis M16). Die App zeigt nur deren fertige Dateien unter `/fitting`.
- `extension/`: die Chrome-Erweiterung für Vinted. Sie läuft ohne den Server.

## Vorschlag für die Lesereihenfolge

1. `storage/database.py`: Welche Daten gibt es?
2. `services/garments.py`: Was passiert mit einem Foto?
3. `jobs/worker.py`: Wer ruft das auf, und in welcher Reihenfolge?
4. `api/main.py`: Wie hängt alles zusammen?
5. `tests/test_garments.py`: Welche Sonderfälle gibt es?
