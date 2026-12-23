# Lernpfad: ClosetLens

Vom Kleidungsfoto bis zum Outfit am eigenen 3D-Avatar, in Stufen, die jede für sich vorzeigbar sind.
Vorgänger und Lernarchiv: `VisionLLMmini` (YOLO-Kaskade, Pose, MediaPipe-Hände, VLM per Ollama, Threads).

## So arbeiten wir

**Seit M6 (Nov 2026): schneller vorankommen, trotzdem verstehen.** Claude baut einen Schritt und erklärt danach den Code:
was jedes Teil tut, warum es so gebaut ist und welche Alternative verworfen wurde. Pro Schritt läuft es so ab:
**Vorhersage** (du tippst vorher, was rauskommt) → **Bauen** (Claude) → **Erklärung** (Code-Rundgang, deine Rückfragen) →
**Experiment** (laufen lassen, Ergebnis mit deiner Vorhersage vergleichen).
Selbst geschrieben wird nur noch, wo es sich besonders lohnt: kleine Teilaufgaben zu einem neuen Konzept, als Angebot.

Bis M5 lief jeder Schritt so: Lesen → Vorhersage → Teilaufgabe (du schreibst) → Review → Experiment.

Vor jeder größeren Stufe recherchieren wir kurz den aktuellen Stand, den VRAM-Bedarf und die Lizenzen, weil sich das Feld schnell bewegt.

## Rahmen

- **Hardware:** Der Windows-PC (NVIDIA, 8 GB VRAM) ist der Server im Heimnetz. MacBook (Apple Silicon) und Smartphone sind Clients.
  Entwickelt wird auf beiden.
- **Modelle:** lokal bevorzugt. Cloud-GPUs und Ollama-Cloud nur für Fotos von mir, **nie** für Fotos anderer Personen.
  Biometrische Identifikation nur bei mir selbst.
- **Kein Login**, nur im Heimnetz. Fernzugriff später eventuell über Tailscale.
- **Architektur:** siehe [README.md](README.md). Modelle stecken hinter Schnittstellen; API, Jobs, Speicher und Frontend sind getrennt.
- **Tests** mit pytest ab M2.
- **Sprache:** Code auf Englisch (Namen, Kommentare, Docstrings, Attributwerte), Doku und Lernpfad auf Deutsch.

---

## Übersicht

| Stufe | Meilenstein | Ergebnis |
|---|---|---|
| 1 Kleiderschrank | **M1** Freistellen + Beschreiben | `analyze.py foto.jpg` → PNG + JSON |
| | **M2** Backend + Jobs + Tests | Upload per API, Attribute landen in SQLite |
| | **M3** Mobile Web-Frontend | Am Handy fotografieren → Teil erscheint im Schrank |
| 2 Training + Data Science | **M4** Testdatensatz + VLM messen | Genauigkeit pro Attribut, die Messlatte |
| | **M5** Embeddings | Ähnliche Teile, Textsuche, Zero-Shot |
| | **M6** Eigener Klassifikator | Eigenes Modell vs. VLM auf demselben Testset |
| | **M7** Verkleinern | Genauigkeit vs. Größe vs. Latenz |
| | **M8** Outfits + Auswertungen | Vorschläge, „was ziehe ich nie an“ |
| 3 2D-Anprobe | **M9** Try-on auf meinem Foto | Outfit wählen → Bild von mir darin |
| 4 Avatar | **M10** 3D-Avatar im Browser | drehbarer Avatar *(grob, nach Recherche)* |
| 5 Outfit am Avatar | **M11** Outfit am Avatar | 2D-Anprobe → Avatar *(grob, nach Recherche)* |

Laufend, nach jeder Stufe: README, Architekturdiagramm und Demo-GIF ergänzen.
Die Auswertung aus M4, M6 und M7 wird der Kern des Portfolios.

---

## Stufe 1 – Kleiderschrank

### M1 – Foto freistellen und beschreiben (1–2 Sessions)

**Lernziel:** das erste lauffähige Stück der Pipeline, von Anfang an hinter Schnittstellen.
**Neu:** Segmentierung vs. Matting, Alphakanal, `typing.Protocol`, eine feste Taxonomie im Schema.
**Fertig, wenn:** Aus 5 eigenen Kleidungsfotos werden 5 freigestellte PNGs und 5 JSON-Dateien mit plausiblen Attributen.

#### Schritt 0 – Einrichtung
Venv anlegen und `requirements.txt` installieren (siehe README). Fotografier 5 Kleidungsstücke:
eins flach auf dem Boden, eins auf dem Bügel, eins mit Muster, eins dunkel auf dunklem Grund und eins, wie du willst.
Leg die Fotos nach `data/photos/`. Der Ordner ist in der `.gitignore`.

#### Schritt 1 – Freistellen ausprobieren, noch ohne eigenen Code
Lesen: die README von [rembg](https://github.com/danielgatis/rembg), nur die Abschnitte zu CLI, Python-Nutzung und Modellen.
- Leitfragen: Was ist der Unterschied zwischen **Segmentierung** (jedes Pixel bekommt eine Klasse) und **Matting**
  (jedes Pixel bekommt eine Deckkraft von 0–1)? Warum ist das bei Haaren, Fransen oder Strick wichtig?
- Vorhersage: Welches deiner 5 Fotos wird am schlechtesten freigestellt?
- Aufgabe: Stell dasselbe Foto mit der CLI und 3 Modellen frei, z. B. `u2net`, `isnet-general-use` und `birefnet-general`.
  Vergleich Ergebnis und Zeit.
- Experiment: `u2net_cloth_seg` ist auf Kleidung spezialisiert. Was macht es anders?

#### Schritt 2 – Schnittstelle `BackgroundRemover`
Lesen: [typing.Protocol](https://docs.python.org/3/library/typing.html#typing.Protocol), nur die Einleitung und das erste Beispiel.
- Leitfrage: Worin unterscheidet sich ein `Protocol` von einer Basisklasse mit Vererbung? Warum ist das für Fakes in Tests praktisch?
- Aufgabe: In `wardrobe/models/` ein Protocol `BackgroundRemover` mit **einer** Methode (Eingabe: Bild, Ausgabe: Bild mit Alphakanal)
  und eine Implementierung mit rembg. Das Modell wird **einmal** geladen, nicht bei jedem Aufruf.
  Tipp: `new_session` in der rembg-README.

#### Schritt 3 – Taxonomie und Schema
Die wichtigste Design-Entscheidung von M1, denn auf diesem Schema bauen M4 und M6 auf.
- Leitfrage: Warum sind feste Werte (`Literal["t-shirt", "shirt", ...]`) besser als freier Text, sobald du später **messen** und **trainieren** willst?
- Aufgabe: Ein pydantic-Schema `GarmentAttributes` mit `category`, `main_color` und `pattern`, dazu optional
  `material` und `formality`. Leg die Werte bewusst fest. Wenige, klar trennbare Klassen sind besser als viele unscharfe.
- Erinnerung aus VisionLLMmini: Die Reihenfolge der Felder zählt, und Prompt und Schema müssen dieselben Namen verwenden.

#### Schritt 4 – Schnittstelle `AttributeRecognizer` + VLM-Implementierung
Gleiches Muster wie `frage_vlm` aus `vlm_hand.py`, aber jetzt hinter einem Protocol.
- Vorhersage: Was passiert, wenn du ein freigestelltes PNG mit transparentem Hintergrund als **JPEG** ans VLM schickst?
- Aufgabe: Protocol plus Ollama-Implementierung, mit dem Modellnamen als Parameter.
- Experiment: Originalfoto vs. freigestellt auf weißem vs. freigestellt auf grauem Hintergrund. Welche Variante beschreibt das VLM am besten?

#### Schritt 5 – `scripts/analyze.py`
- Lesen: [argparse-Tutorial](https://docs.python.org/3/howto/argparse.html), nur die ersten Abschnitte.
- Aufgabe: `analyze.py foto.jpg [weitere.jpg ...]` stellt frei, beschreibt und schreibt `output/<name>.png` und `output/<name>.json`.
  Das Skript kennt nur die Schnittstellen. Welche Implementierung benutzt wird, entscheidet **eine** Stelle im Skript.
- Fertig-Check: die 5 Fotos aus Schritt 0. Notier dir, wo das VLM danebenliegt. Das ist dein erster Eindruck für M4.

### M2 – Backend mit Hintergrund-Jobs und Tests (2–3 Sessions)
**Neu:** SQLModel/SQLite, Dateiablage, Dependency Injection in FastAPI, Job-Warteschlange mit Status, pytest mit Fakes, `TestClient`.
**Du baust:** Endpunkte zum Hochladen, Auflisten, Abrufen und Korrigieren eines Teils, und einen GPU-Worker, der Jobs nacheinander abarbeitet.
**Fertig, wenn:** `pytest` durchläuft (mit Fake-Modellen, ohne GPU) und ein Upload per curl nach ein paar Sekunden Attribute in der DB hat.

### M3 – Mobile Web-Frontend im Retro-Look (2 Sessions)
**Neu:** mobile-first CSS, Kamera-Upload im Browser (`<input type="file" accept="image/*" capture>`), Status-Polling, Zugriff im Heimnetz.
**Design:** schlicht gebaut (FastAPI-Templates + htmx oder Vanilla JS), aber mit eigenem Charakter, z. B. Retro-OS, Pixel-Schrift
oder Kaufhauskatalog. Die Richtung legen wir zu Beginn von M3 fest.
**Nachtrag (14.11.2026):** Der Retro-OS-Look (98.css) wurde durch einen hellen, minimalistischen Lookbook-Stil ("Atelier") ersetzt.
Nur `app.css` und die Templates haben sich geändert; Routen und htmx-Logik sind gleich geblieben.
**Du baust:** Galerie, Filter, Detailansicht mit **Korrigieren der Attribute**. Die Korrekturen sind später dein Ground Truth.
**Fertig, wenn:** Du am Handy ein Teil fotografierst und es freigestellt und beschrieben im Schrank erscheint.

## Stufe 2 – Eigenes Training und Data Science

### M4 – Testdatensatz und VLM-Auswertung (1–2 Sessions)
**Neu:** train/val/test-Split, Leakage (alle Fotos desselben Teils gehören in denselben Split), Klassen-Ungleichgewicht,
Macro-F1, Konfusionsmatrix.
**Fertig, wenn:** Es eine Tabelle mit der VLM-Genauigkeit pro Attribut gibt. Sie ist die Messlatte für alles Weitere.

**Erledigt (Nov 2026).** Ergebnisse und Methodik im [Auswertung](docs/auswertung.md#auswertung-m4). Was dabei aufgefallen ist:
- T-Shirt → „shirt“ (55 %): zu gut zwei Dritteln Polos (Definitionsfrage), der Rest echte Modellfehler.
- „multicolor“ als Ausweichantwort (Präzision 0,24), Braun mit nur 40 % Recall.
- formality: Das VLM antwortet in 88 % der Fälle `null`.
- Fotos mit mehreren Kleidungsstücken erklären nur wenige Fehler; häufiger sind 3/4-Shorts → „pants“,
  Hoodies/Strickjacken zwischen jacket und sweater und zweifelhafte „Brown“-Labels.

**Offen, als Experiment nach M5:**
1. ~~Validierungsset aus den Trainingsgruppen ziehen.~~ Erledigt in M5 (`scripts/make_validation_set.py`). Prompt-Varianten nur dort testen, nie am Testset.
2. Prompt v2 mit festgelegten Definitionen: Polos zählen als `t-shirt`. `main_color` ist die Grundfarbe des Stoffs,
   Drucke und Akzente gehören in `pattern`, „multicolor“ nur ohne dominierende Farbe.
3. Prompt v2 einfrieren und auf dem Testset vergleichen: 3B gegen ein größeres lokales VLM (Qwen2.5-VL 7B / Qwen3-VL),
   optional ein Cloud-Modell. Vorher klären, ob die Datenschutzregel öffentliche Datensätze ausnimmt.

### M5 – Embeddings: Ähnlichkeit und Textsuche (2 Sessions)
**Neu:** Embedding-Raum, Kosinus-Ähnlichkeit, Normalisierung, Zero-Shot-Klassifikation, Vektorsuche.
**Fertig, wenn:** „Ähnliche Teile“ und eine Suche wie „blaues Leinenhemd“ funktionieren und die Zero-Shot-Zahlen neben den VLM-Zahlen stehen.

**Recherche (Nov 2026):** Drei Modelle, alle Apache-2.0 und unter 1 GB VRAM, werden auf dem M4-Testset verglichen:

| Modell | Rolle |
|---|---|
| SigLIP 2 base (`google/siglip2-base-patch16-384`) | allgemeines Modell, Basislinie; dieselbe Basis wie ZooClaw |
| Marqo-FashionSigLIP (ViT-B/16, 224 px, 768-dim) | Mode-spezifisch |
| ZooClaw-FashionSigLIP2 (SigLIP2-base, 384 px, 768-dim) | Mode-spezifisch, Preprint Juni 2026 |

Leitfrage: Wie viel bringt Mode-spezifisches Training, und wie nah kommt Zero-Shot an das VLM heran?

**Entscheidung:** Verglichen werden SigLIP2 (`hf-hub:timm/ViT-B-16-SigLIP2-384`) und Marqo, beide über open_clip und damit über
denselben `OpenClipEmbedder`. ZooClaw bräuchte einen eigenen Embedder für transformers und bleibt eine Option, falls die
Ergebnisse knapp sind.

- **Testset-Effekt:** Marqo misst auf „KAGL“, und das ist unser Datensatz (Fashion Product Images, Kaggle).
  Die Trainingsdaten sind nicht offengelegt. Gute Marqo-Zahlen auf unserem Testset sind deshalb eher zu optimistisch.
  ZooClaw ist auf einem nicht öffentlichen Katalog trainiert und nicht auf KAGL gemessen.
- **Vergleichszahlen der Hersteller sind selbst gemessen.** Unabhängig (LookBench) zeigt sich nur: Mode-Feintuning schlägt allgemeine Modelle.
- Marqo-FashionSigLIP 2 ist nicht frei verfügbar.
- **Speicherung:** keine Vektordatenbank, ein numpy-Array reicht (30.000 × 768 ≈ 90 MB, Suche = ein Matrixprodukt).

**Teil 1 erledigt (Nov 2026): Zero-Shot.** `OpenClipEmbedder` und `ZeroShotAttributeRecognizer` gebaut, Ergebnisse im
[Auswertung](docs/auswertung.md#zero-shot-mit-embeddings-m5). Was dabei aufgefallen ist:
- Zero-Shot schlägt das VLM bei category (93 % gegen 86 %) und main_color (75 % gegen 67 %), bei etwa 100-facher Geschwindigkeit.
- Marqo und SigLIP2 liegen gleichauf. Marqo ist dreimal schneller und wird deshalb der Standard.
- Die Formulierung der Klassentexte zählt: „a photo of a t-shirt“ und „a photo of a shirt“ liegen im Textraum fast
  aufeinander, das bloße Wort trennt sie. Getunt nur auf dem Validierungsset, danach einmal auf dem Testset gemessen.
- Gewinne auf dem Validierungsset schrumpfen auf dem Testset (Farbe: +3 → +1 Punkt). Genau dafür trennt man die Sets.
- Größter verbleibender Kategoriefehler: Pullover → Jacke (20 %).

**Teil 2 erledigt: App-Integration.** Der Worker speichert das Marqo-Embedding des freigestellten Bildes in SQLite
(`embedding` als float32-Bytes, dazu `embedding_model`, weil Vektoren verschiedener Modelle nicht vergleichbar sind).
Die Detailansicht zeigt „Ähnliche Teile“, die Galerie hat eine Textsuche. Brute Force (ein Matrixprodukt) reicht bei
ein paar hundert Teilen; bei Millionen bräuchte man einen Vektorindex wie pgvector/HNSW.
- Deutsche Suchtexte funktionieren: „rotes kariertes Hemd“ findet dasselbe wie „red checked shirt“.
- Die Suche findet nie „nichts“, nur weniger Ähnliches. Deshalb höchstens 12 Treffer.
- Noch offen: Erkenner in der App von VLM auf Zero-Shot umstellen? Zero-Shot ist genauer und schneller, erkennt aber keine Marke.

### M6 – Eigener Attribut-Klassifikator (3 Sessions)
**Neu:** Transfer Learning, Linear Probe auf Embeddings (zuerst!), Feintuning eines kleinen Backbones, Augmentation, Overfitting.
Lizenzen öffentlicher Mode-Datensätze vorher prüfen.
**Fertig, wenn:** Eigenes Modell und VLM auf demselben Testset verglichen sind: Genauigkeit, Latenz, VRAM.
Dein Modell ist eine weitere Implementierung von `AttributeRecognizer`.
**Reihenfolge:** Linear Probe auf dem besten M5-Modell → nur wenn nötig LoRA-Feintuning (passt auf 8 GB) → volles Feintuning eher nicht
(kontrastives Training braucht große Batches). Trainiert wird nur auf den Trainingsgruppen aus `split.parquet`.
Achtung: Training auf Shopfotos verbessert nicht automatisch die Erkennung auf Handyfotos.

**Lernkurve (Nov 2026):** Linear Probe auf Marqo-Features, Validierungsgenauigkeit bei n Beispielen pro Klasse
(Mittel über 3 Seeds, Bild: `data/evaluation/learning_curve.png`). Zero-Shot auf demselben Validierungsset in Klammern.

| Attribut | 5 | 20 | 50 | 100 | 500 | Zero-Shot |
|---|---|---|---|---|---|---|
| category | 0,81 | 0,92 | 0,95 | 0,97 | 0,98 | (0,96) |
| main_color | 0,37 | 0,55 | 0,67 | 0,73 | 0,79 | (0,80) |
| formality | 0,87 | 0,85 | 0,89 | 0,89 | 0,92 | (0,82) |

- **category:** Ab etwa 100 Beispielen pro Klasse schlägt der Probe Zero-Shot, danach flacht die Kurve ab.
- **main_color:** Selbst mit 500 Beispielen pro Klasse nicht besser als Zero-Shot. Für Farben trägt der Text
  („a photo of a red …“) offenbar mehr Wissen bei als ein paar hundert gelabelte Bilder.
- **formality:** Schon mit 5 Beispielen über Zero-Shot. Die Kurve wackelt, weil das Validierungsset hier klein ist.
- Folge für die App: pro Attribut das jeweils bessere Verfahren nehmen, nicht ein Verfahren für alles.

**Teil 1 erledigt: Probe als Erkenner.** `train_probe.py --save` wählt pro Attribut das beste C auf dem Validierungsset und
speichert den Probe nur, wenn er Zero-Shot schlägt (`data/models/probes_<modell>.joblib`). `ProbeAttributeRecognizer`
bettet das Bild einmal ein, fragt die gespeicherten Probes und für alle anderen Attribute Zero-Shot.
- Mit **allen** Trainingsdaten (statt höchstens 500 pro Klasse wie in der Lernkurve) schlägt der Probe Zero-Shot auch bei
  main_color knapp: 0,83 gegen 0,80. Auf Validierungsbildern: category 0,98, main_color 0,83, formality 0,94, 0,01 s pro Bild.
- formality hat nur 100 Validierungsbeispiele; C=100 gewinnt dort mit 0,94 gegen 0,92, das ist im Rauschen.

**Teil 2 erledigt: Partielles Feintuning** (`scripts/finetune.py`, RTX 2070). Marqo-Bildturm plus je ein Linear-Kopf pro
Attribut; nur die letzten n der 12 ViT-Blöcke lernen. Zwei Lernraten (Köpfe 1e-3, Blöcke 2e-5), Warmup + Kosinus,
Mixed Precision (float16), Augmentation nur Zuschnitt + Spiegeln (keine Farbänderung, main_color ist ein Label).

| Lauf | trainiert | VRAM | Zeit | Val-Loss min → Ende | category | main_color | formality |
|---|---|---|---|---|---|---|---|
| Probe | 0,03 M | – | Sekunden | – | 0,980 | 0,826 | 0,94 |
| 2 Blöcke, 5 Epochen | 21 M | 1,6 GB | 8 min | 1,21 → 1,61 | 0,977 | 0,846 | 0,95 |
| 4 Blöcke, 3 Epochen | 36 M | 2,5 GB | 6,5 min | 1,22 → 1,38 | 0,980 | 0,844 | 0,94 |
| 2 Blöcke + Label Smoothing 0,1 | 21 M | 1,6 GB | 8 min | 1,18 → 1,31 | 0,980 | 0,839 | 0,95 |
| LoRA Rang 8 (qkv + proj, alle 12 Blöcke), 5 Epochen | 0,46 M | 3,8 GB | 13 min | 1,12 → 1,17 | 0,980 | 0,840 | 0,93 |

- Feintuning schlägt den Probe bei main_color um ~2 Punkte, bei category gleichauf. Unterschiede zwischen den Läufen
  liegen im Rauschen (main_color 0,839 vs. 0,846 = 4 von 570 Bildern).
- **Overfitting am Loss ablesen:** Der Val-Loss steigt ab Epoche 2, obwohl die Genauigkeit weiter steigt. Das Modell
  wird bei seinen Fehlern immer selbstsicherer. Label Smoothing bremst das deutlich (1,61 → 1,31), verhindert es aber nicht.
- **Falle:** `nn.CrossEntropyLoss(weight=..., label_smoothing=...)` gewichtet den verschmierten Anteil mit dem Gewicht
  *jeder* Klasse. Mit Rock = 44 kostete eine perfekt richtige T-Shirt-Antwort einen Loss von 32, category fiel auf 0,68.
  Symptom: Train-Loss 5 statt 0,5. Lösung: eigene `SmoothedCrossEntropy`, die nur mit dem Gewicht der echten Klasse gewichtet.
- Mehr freie Blöcke kosten VRAM, bringen hier aber kaum Genauigkeit.
- **LoRA** (selbst geschrieben, `LoRALinear`): W bleibt eingefroren, gelernt wird die Änderung als B·A mit Rang 8.
  50-mal weniger trainierte Gewichte, aber **mehr VRAM und doppelt so langsam** wie 2 freie Blöcke: Der Gradient muss
  durch alle 12 Blöcke zurück, also müssen alle Zwischenergebnisse gespeichert bleiben. LoRA spart Optimizer-Speicher und
  Dateigröße (die Änderung wäre ~2 MB statt 370 MB), nicht Aktivierungsspeicher. Den Nutzen hat es bei großen Modellen,
  wo schon die Gewichte samt Optimizer nicht in den Speicher passen.
- LoRA hat den niedrigsten Val-Loss aller Läufe, ohne Smoothing: die kleine Änderung kann weniger auswendig lernen.
  Die Genauigkeit liegt aber gleichauf mit den anderen.

**Teil 3 erledigt (Nov 2026): Vergleich auf dem Testset** – damit ist M6 laut „Fertig, wenn“ erledigt.
Ergebnis im [Auswertung](docs/auswertung.md#eigener-klassifikator-m6). Kurz: Probe und Feintuning schlagen VLM und Zero-Shot klar bei
category (96 % gegen 86 / 93 %) und formality, bei main_color nur knapp (76–77 % gegen 75 %). Feintuning gegen Probe ist
nur bei formality ein gesicherter Unterschied. Vom Validierungs- zum Testset fallen alle ab, die trainierten bei der
Farbe am stärksten: Was man auf einem Set auswählt, misst man dort zu gut.

**Noch offen, bevor es mit M7 weitergeht:**
1. ~~In die App~~ erledigt: Der Worker nutzt das Feintuning (Fallback Zero-Shot, falls der Checkpoint fehlt).
   Die Marke bleibt vorerst leer und wird von Hand eingetragen.
2. ~~Handyfotos prüfen~~ zurückgestellt (Nov 2026). Offen bleibt damit, ob die Shopfoto-Genauigkeit auf eigenen
   Fotos hält; das zeigt sich spätestens beim Benutzen der App.

**M6 abgeschlossen.**

Später möglich: dieselben Köpfe einmal in **Keras 3** (mit PyTorch als Unterbau, weil TensorFlow unter Windows keine GPU
mehr unterstützt), um zu sehen, was `compile()`/`fit()` einem abnehmen.

### M7 – Verkleinern (1–2 Sessions)
**Neu:** Quantisierung (z. B. int8 mit ONNX Runtime), Distillation (das VLM als Lehrer).
**Fertig, wenn:** Eine Tabelle oder Kurve zeigt, was dich jedes eingesparte MB an Genauigkeit kostet.

**Stand (Nov 2026): fast fertig.** Tabelle und Kurve im [Auswertung](docs/auswertung.md#verkleinern-m7). Was dabei aufgefallen ist:
- **Lehrer ist nicht das VLM**, sondern Marqo + Linear Probe: Seit M6 ist das deutlich besser als das VLM, und seine
  Logits kommen in Sekunden aus den gecachten Features.
- **Größe passt zur Rechnung:** 93 M Parameter × 4 / 2 / 1 Byte = 372 / 186 / ~95 MB.
- **Kleiner ist nicht automatisch schneller:** fp16 auf der CPU 4–10× langsamer, int8 auf der CPU am schnellsten.
  Die Hardware entscheidet, nicht das Format.
- **Distillation:** Schüler (MobileNetV3, 4,2 M) category 0,928 ohne, 0,954 mit Lehrer (Lehrer 0,980). Vorhersage war
  „4-mal so viele Fehler“, gemessen 3,6× ohne und 2,3× mit Lehrer.
- **Fallen beim Quantisieren:** dynamisches int8 auf einem CNN (category 0,13); MinMax-Kalibrierung mit Ausreißern
  (0,63 → mit mehr Bildern 0,14), Percentile behebt es (0,93). Der ONNX-Exporter schreibt Formnotizen (`value_info`),
  die dem Quantisierer widersprechen; sie werden nach dem Export entfernt.
- **Formality bei 2 Klassen:** scikit-learn liefert nur eine Zahl d pro Bild, als Logits wird daraus [0, d].
- Den vollen Benchmark mit Marqo nicht auf dem Mac laufen lassen: mehrere Marqo-Kopien plus ONNX-Sessions füllen den Speicher.

**Noch offen:**
1. Am PC: `python -m scripts.benchmark` für Marqo-int8 (dynamisch und statisch) und das feingetunte Marqo,
   danach `python -m scripts.plot_m7`.
2. Optional: Schüler als `OnnxAttributeRecognizer` in die App (4,7 MB statt 372 MB), Marqo bliebe für Suche und Pattern.

### M8 – Outfits und Auswertungen (2 Sessions)
**Neu:** Recommender-Grundlagen (Regeln + Embedding-Kompatibilität), Cold Start, einfache Statistik.
**Fertig, wenn:** Die App 3 Outfits vorschlägt (passend zu Saison und Farben) und eine Statistikseite hat („Getragen“-Protokoll, „was ziehe ich nie an“).

## Stufe 3 – 2D-Anprobe

### M9 – Anprobe auf meinem Foto (2–3 Sessions)
**Neu:** Diffusion (Rauschen → Bild, Conditioning), Human Parsing, VRAM-Management.
**Kandidat:** FASHN VTON 1.5 (Apache-2.0, laut Model Card ca. 8 GB VRAM, also an der Grenze). Die GPU-Warteschlange muss
Ollama entladen, bevor sie die Anprobe startet. Für Fotos von mir ist auch eine Cloud-GPU erlaubt.
**Fertig, wenn:** Ein in der App gewähltes Outfit ein Bild von mir in diesem Outfit ergibt.

## Stufe 4 und 5 – Avatar (grob, wird nach Recherche ausgearbeitet)

### M10 – 3D-Avatar im Browser
- **Weg A:** SMPL-X (parametrisches Körpermodell: Form β, Pose θ), an meine Fotos angepasst, Viewer mit three.js.
  Lizenz: nur nichtkommerzielle Forschung. Für das Portfolio ist das okay, gehört aber in die README.
- **Weg B:** LHM (Einzelbild → animierbarer Gaussian-Splat-Avatar) auf einer gemieteten Cloud-GPU. VRAM-Bedarf vorher prüfen.
- **Neu:** parametrische Körpermodelle, Gaussian Splatting, glTF/3D im Browser.

### M11 – Outfit am Avatar
Zuerst pragmatisch über die Kette 2D-Anprobe (M9) → LHM. Optional danach der Forschungsweg: Schnittmuster (ChatGarment)
und Stoffsimulation in Blender auf einem SMPL-X-Körper.

---

## Ausblick (nicht eingeplant)
Das eigene Zimmer mit Möbeln und echten Maßen in 3D digitalisieren.

Kleidungsfotos per Bildbearbeitungs-Modell glätten (keine Falten, wie perfekt ausgebreitet). Frühestens nach M9, weil es dieselben
Diffusion-Grundlagen braucht. Nur als zusätzliche Anzeige-Version speichern; Erkennung und Messung laufen weiter auf dem echten Foto,
weil generierte Bilder Logos und Muster verändern können.
