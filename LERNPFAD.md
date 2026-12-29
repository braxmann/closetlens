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

**Ab Stufe 4 (Nov 2026): wieder selbst bauen.** Ich schreibe den Code. Claude erklärt Konzepte, stellt konkrete Aufgaben,
reviewt meinen Code und gibt nur kleine Snippets, wenn ich festhänge. Vor jedem Meilenstein lese ich das Pflicht-Paper
selbst und beantworte drei Verständnisfragen von Claude, bevor wir bauen. Größere Architekturentscheidungen trifft Claude
nicht allein, sondern fragt vorher.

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

Die [Reviews vom 18. Dezember](docs/meilenstein-reviews.md) enthalten den aktuellen Implementierungsstand und die Abnahmen für M7–M16.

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
| | **M8** Outfits + Auswertungen | Drei Outfitvorschläge und Trageprotokoll |
| 3 2D-Anprobe | **M9** Try-on auf meinem Foto | Erstes echtes Bild mit Demo-Foto gerechnet, Lauf mit meinem Foto am PC offen |
| | **M9b** Browser-Erweiterung für Vinted | Größenprüfung vorhanden, Anprobe-Bild offen |
| | **M9c** Bestes Angebot auf Vinted finden | Suche per Foto oder Link vorhanden, Prüfung im Alltag offen |
| | **M9d** Mein Twin | 3D-Körper aus Größe und Gewicht, fremde Teile auf meinem Foto |
| 4 3D-Anprobe | **M10** Schnittmuster aus Maßen | T-Shirt-Schnittmuster aus meinen Maßen (Mac) |
| | **M11** Drapieren | das T-Shirt in 3D simuliert (PC) |
| | **M12** Mein Körper | SMPL-X und Anny an meine Maßband-Werte angepasst und verglichen, T-Shirt darauf |
| | **M13** Mein Schrank in 3D | 3–5 eigene Teile als Schnittmuster, Outfit im Browser-Viewer |
| | **M14** Mein Körper 1:1 | Gaussian-Avatar, der aussieht wie ich und meine Maße hat, Outfit darauf |
| | **M15** Mehrlagig + Bewegung *(optional)* | Jacke über Shirt ohne Durchdringung |
| | **M16** Foto → Schnittmuster *(optional)* | eigenes Modell sagt Schnittmuster-Parameter aus einem Foto vorher |

**Nächste Entscheidungen (Dez 2026)**

| Wann | Was braucht meine Entscheidung? |
|---|---|
| Jetzt, M10 | Die Werkzeugwahl ist gefallen. Für den persönlichen Vergleich fehlen meine Messwerte. Die drei Fragen zum Paper stehen im [Messblatt](docs/m10-masse.md). |
| Nach dem PC-Benchmark, M7 | Ob der kleine ONNX-Schüler in die App soll. Dabei zählen Laufzeit und Genauigkeit auf meinem Server. Marqo wird für die Suche weiterhin gebraucht. |
| Nach dem Körpervergleich, M12 | Welches Körpermodell ich für die Anprobe verwende. Grundlage sind Fehler auf zurückgehaltenen Maßen, Messstreuung und Silhouette. |
| Vor M13 | Welche 3–5 Kleidungsstücke ich nachbauen will. Ein Wechsel zu GarmentCodeRC kommt bei Bedarf an offenen Jacken oder engeren Hosen infrage. |
| Vor M14 | Welchen Cloud-Anbieter und welches Budget ich für einen Trainingslauf freigebe. |
| Nach der ersten 3D-Anprobe | Welche der optionalen Experimente ich nach den offenen Zielhardware-Tests vertiefe. |

**Plan ab Dezember 2026**

Nächstes Ziel: mein gestreiftes T-Shirt (Nr. 4) und meine Jeans (Nr. 1) zusammen auf einem Körper mit meinen Maßen.

| Schritt | Was passiert | Mein Teil | Fertig, wenn |
|---|---|---|---|
| 1. Abschließen (M7, M9) | Benchmark und 2D-Anprobe am PC, danach Pull Request nach `main` | beides am PC starten | ein echtes Anprobebild existiert und `main` aktuell ist |
| 2. Maße (M10) | Schnitt in meiner Größe erzeugen und mit dem Standard vergleichen | 25 Werte messen, die wichtigsten 2–3-mal | mein Schnitt vorliegt |
| 3. Echtes Shirt (M13) | T-Shirt Nr. 4 nachbauen, zuerst auf der Standardfigur, Streifen als Textur | Brustbreite, Länge und Ärmel flach messen | man das Shirt wiedererkennt |
| 4. Mein Körper (M12) | Messpunkte angleichen, Anny und SMPL-X anpassen und vergleichen | für SMPL-X registrieren, Front- und Seitenfoto | die Kontrollmaße nahe an meiner Messstreuung liegen |
| 5. Zusammenführen (M13) | Shirt und Jeans auf meinem Körper simulieren und in die App laden | Jeans ausmessen | ich beides in der App drehen kann |

Schritt 3 kommt vor Schritt 4, weil das Körpermodell das größte Risiko ist und das Shirt auch auf der Standardfigur funktioniert.
Sind beide Körpermodelle zu ungenau, nehme ich das bessere und notiere die Abweichung. Shirt und Jeans werden einzeln
simuliert und können sich am Bund durchdringen (`scripts.body3d.check_layers`). Klein und jederzeit möglich: die deutsche Suche
verbessern („weißes Hemd“ findet schlechter als „white shirt“). M14 folgt erst mit guten Maßen aus Schritt 4.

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

#### Schritt 5 – `scripts/recognition/analyze.py`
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

**Erledigt (Nov 2026).** Ergebnisse und Methodik in der [Auswertung](docs/auswertung.md#auswertung-m4). Was dabei aufgefallen ist:
- T-Shirt → „shirt“ (55 %): zu gut zwei Dritteln Polos (Definitionsfrage), der Rest echte Modellfehler.
- „multicolor“ als Ausweichantwort (Präzision 0,24), Braun mit nur 40 % Recall.
- formality: Das VLM antwortet in 88 % der Fälle `null`.
- Fotos mit mehreren Kleidungsstücken erklären nur wenige Fehler; häufiger sind 3/4-Shorts → „pants“,
  Hoodies/Strickjacken zwischen jacket und sweater und zweifelhafte „Brown“-Labels.

**Offen, als Experiment nach M5:**
1. ~~Validierungsset aus den Trainingsgruppen ziehen.~~ Erledigt in M5 (`scripts/dataset/make_validation_set.py`). Prompt-Varianten nur dort testen, nie am Testset.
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

**Teil 2 erledigt: Partielles Feintuning** (`scripts/recognition/finetune.py`, RTX 2070). Marqo-Bildturm plus je ein Linear-Kopf pro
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
Ergebnis in der [Auswertung](docs/auswertung.md#eigener-klassifikator-m6). Kurz: Probe und Feintuning schlagen VLM und Zero-Shot klar bei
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

**Stand (Nov 2026): fast fertig.** Tabelle und Kurve in der [Auswertung](docs/auswertung.md#verkleinern-m7). Was dabei aufgefallen ist:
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
Dynamisches int8 für die Marqo-Probe wurde am 18. Dezember am vorhandenen Export gemessen (category 0,977).

1. Am PC: `python -m scripts.recognition.benchmark --models marqo-probe marqo-finetuned` für Marqo-int8 (dynamisch und statisch) und das feingetunte Marqo,
   danach `python -m scripts.recognition.plot_m7`.
2. Optional: Schüler als `OnnxAttributeRecognizer` in die App (4,7 MB statt 372 MB), Marqo bliebe für Suche und Pattern.

### M8 – Outfits und Auswertungen (2 Sessions)
**Neu:** Recommender-Grundlagen (Regeln + Embedding-Kompatibilität), Cold Start, einfache Statistik.
**Fertig, wenn:** Die App 3 Outfits vorschlägt (passend zu Saison und Farben) und eine Statistikseite hat („Getragen“-Protokoll, „was ziehe ich nie an“).
**Abgeschlossen (18. Dez 2026).** Im vorhandenen Schrank entstehen drei Kombinationen aus Ober- und Unterteilen. Schuhe ergänzen die Vorschläge, sobald welche vorliegen. Das Trageprotokoll zählt Kalendertage.

## Stufe 3 – 2D-Anprobe

### M9 – Anprobe auf meinem Foto (2–3 Sessions)
**Neu:** Diffusion (Rauschen → Bild, Conditioning), Human Parsing, VRAM-Management.
**Kandidat:** FASHN VTON 1.5 (Apache-2.0, laut Model Card ca. 8 GB VRAM, also an der Grenze). Die GPU-Warteschlange muss
Ollama entladen, bevor sie die Anprobe startet. Für Fotos von mir ist auch eine Cloud-GPU erlaubt.
**Fertig, wenn:** Ein in der App gewähltes Outfit ein Bild von mir in diesem Outfit ergibt.
**Teilweise umgesetzt (18. Dez 2026).** Formulare, Statusseite und lokaler Worker sind vorhanden.
**Erstes echtes Bild (27. Dez 2026)** mit den Demo-Bildern von FASHN, gerechnet auf einer CPU ohne Grafikkarte: 12 Schritte, 32 Minuten,
7,3 GB Arbeitsspeicher, 576 × 864 Pixel. Schnitt, Aufdruck, Haltung und Tattoo stimmen, der Gürtel der Person ist verschwunden. Für die Abnahme fehlt
der Lauf mit meinem Foto.
**Auf dem PC gemessen (27. Dez 2026)**, wieder mit den Demo-Bildern: 20 Schritte in 38 s, mit Laden 57 s, höchstens 7,2 von 8 GB belegt.
Zwei Dinge waren dafür nötig: `float16` statt `bfloat16`, das die RTX 2070 nur emuliert (2 s statt über einer Minute pro Schritt), und die
App-Modelle verlassen während der Anprobe die Karte.

### M9b – Browser-Erweiterung für Vinted
**Neu:** Aufbau einer Chrome-Erweiterung (Manifest V3, Rechte, Code in fremden Seiten), Text mit Regeln auswerten.
**Ziel:** Auf einer Artikelseite per Klick sehen, ob das Teil passt, und später, wie es an mir aussieht.
**Umgesetzt (Dez 2026): die Größe.** [`extension/`](extension) vergleicht den Artikel mit Teilen, die mir passen. Reihenfolge der
Quellen: Maße in cm aus der Beschreibung, gleiche Marke, Etikett.
- **Vergleichsteile statt Körpermaße:** Ein passendes Teil enthält schon, wie weit ich es mag. Körpermaße bräuchten zusätzlich eine
  Annahme, wie viel Luft das Teil haben soll.
- **Auf Vinted gibt es jedes Teil nur einmal.** Die Frage ist deshalb „passt mir dieses?“ und nicht „welche Größe nehme ich?“.
- **Läuft ohne Server:** Der PC muss nicht an sein, und das Profil bleibt im Browser.
- **Das Größenfeld reicht nicht:** Eine echte Jeans stand als „S“ drin, „W30 L36“ nur im Titel. Titel und Beschreibung zählen deshalb mit.
- **Rechte:** `activeTab` erlaubt nur die Seite, auf der ich klicke. Alles Weitere fragt Chrome beim Einschalten ab.

**Ausbau für normale Nutzer (Version 0.3):**
- **Einrichtung in einem Formular:** Nach der Installation fragt eine Seite nur Abteilung, Oberteil, Hose und Schuhe ab. Vergleichsteile
  mit Marke und Maßen sind die Kür.
- **Hinweise direkt auf Vinted:** `overlay.js` läuft nach dem Einschalten in den Seiten, die ich selbst öffne, und lädt nichts nach. Der Kasten
  liegt in einem Shadow DOM, damit sich Vinteds Gestaltung und unsere nicht stören.
- **Rechnen im Service Worker:** Der Code in der Seite kann keine Module laden. Er schickt deshalb nur Texte an `background.js`, das
  dieselben Funktionen nutzt wie Popup und Suche.
- **Unklares wird nicht gezeigt:** Ohne eindeutige Antwort bekommt ein Suchergebnis kein Etikett. Ist nur die Abteilung unbekannt, steht ein „?“ dabei.

**Eine Skala für alle Größen (Version 0.4):**
- **Der Fehler davor:** „FR 40“ und „IT 42“ wurden als 40 und 42 gelesen. Wer 38 trägt, bekam „zu groß“ für Teile, die passen. Zu
  „EU 38“ oder „UK 12“ gab es bei gespeichertem M gar keine Antwort.
- **Die Idee:** Jedes Etikett steht für einen Bereich an Brust oder Taille in cm ([`scale.js`](extension/scale.js)). Darauf lassen sich M, FR 40 und W29
  vergleichen. Gleiche Schreibweisen werden weiter direkt verglichen, das ist genauer.
- **Bereiche statt Zahlen:** Eine Größe Abstand ist die mittlere Breite beider Bereiche. Ungenaue Angaben führen so zu vorsichtigeren Aussagen.
- **Geprüft an 14 Marken, jeweils ohne die geprüfte Marke in der Tabelle:** Die eigene Größe wurde bei Herren-Buchstaben zu 88 %, bei Damen-Buchstaben
  zu 78 % und bei Damen-Zahlen nur zu 53 % als „passt“ erkannt, sonst meist eine Stufe daneben. So verschieden sind Marken.
- **Mehrdeutiges bleibt offen:** Eine bloße „44“ auf einem Herrenhemd kann Kragen 44 (XL) oder Größe 44 (XS) sein. Dann sagt die Erweiterung nichts.
- **Körpermaße:** Brust und Taille lassen sich eintragen oder als Datei von „Mein Twin“ laden. Sie zählen, wenn umgerechnet werden muss oder
  kein passendes Teil gespeichert ist.

**Noch offen:**
1. Im Alltag prüfen. Bisher an zwei echten Artikeln (beides Jeans) und nachgebauten Seiten getestet. „Als Testfall merken“ im Popup
   sammelt echte Größenangaben ohne Titel, Beschreibung und Verkäufer.
2. Die Faustregeln (4 cm flach pro Größe, 2 cm am Bund) an eigenen Käufen prüfen.
3. Anprobe-Bild: Artikelfoto und mein Foto an den PC schicken. Braucht zuerst den echten FASHN-Lauf aus M9.

### M9c – Bestes Angebot auf Vinted finden
**Neu:** Bildsuche im Browser (ONNX Runtime Web), Pseudo-Relevanz-Feedback, Wahrscheinlichkeiten mit Bayes kombinieren.
**Ziel:** Foto oder Link rein, passende Vinted-Angebote raus, sortiert nach Gesamtpaket oder Preis.
**Umgesetzt (Dez 2026)** in [`extension/finder/`](extension/finder):
- **Runden:** Das Modell erkennt Art, Farbe und Muster und sucht damit. Wörter und Marke, die bei den ähnlichsten Bildern häufig und
  bei den anderen selten sind, bilden die nächste Suche. Niemand markiert dafür Treffer als gut, die besten gelten einfach als gut.
- **Fake-Wahrscheinlichkeit statt Urteil:** Startwert (10 % ab 40 € üblichem Preis, sonst 2 %) mal ein Faktor pro Anzeichen. Startwert und
  Faktoren sind von Hand gewählt. Die Rangliste rechnet Wert mal Wahrscheinlichkeit, dass das Teil echt ist.
- **Bildähnlichkeit gemessen statt geraten:** 320 Studiofotos. Verschiedene Teile derselben Art 0,63 bis 0,66 (Median), dasselbe Teil auf
  einem künstlich veränderten Foto 0,92. Das richtige Teil war in 64 von 64 Fällen auf Platz 1, Finetuning lohnt sich hier also noch nicht.
- **int8 im Browser** weicht kaum vom Python-Modell ab (Kosinus 0,98 bis 0,99) und braucht rund 0,6 s pro Bild auf 4 CPU-Kernen.

**Aus dem Code-Review (25 Funde, alle behoben), das Lehrreichste:**
- **Fehlende Daten sind nicht neutral:** Angebote ohne verglichenes Bild wurden nur nach Wörtern bewertet und lagen dadurch vorn. Jetzt
  zählt „noch nicht angesehen“ als schlechter Bildwert.
- **Der Filter verfälscht den Vergleich:** Mit Höchstpreis bestand der übliche Preis nur aus billigen Angeboten, und Fakes wirkten normal.
  Die erste Suche läuft deshalb ohne Höchstpreis.
- **Verneinungen:** „Keine Imitation“ galt als Geständnis. Verneinung und Verdacht nutzen jetzt dieselbe Wortliste.
- **Nur eine Aufgabe zur gleichen Zeit:** Foto laden, Link lesen und Suchen kamen sich in die Quere. `exclusive()` sperrt die Seite solange.

**Grenzen:**
- Vinteds AGB erlauben keine externen Software-Tools, die `robots.txt` verbietet Training und Datensätze. Deshalb: höchstens acht Seiten
  pro Klick, nichts wird gespeichert, und bei der Mensch-Prüfung wartet die Suche auf mich.
- Verkäuferbewertung und Fotozahl sind nur an nachgebauten Seiten getestet.

**Noch offen:** die ganze Suche auf dem echten Vinted (bisher nur Nachbau), Bildähnlichkeit an echten Vinted-Fotos prüfen und die Fake-Faktoren an Fällen, bei denen ich die Wahrheit kenne.

### M9d – Mein Twin
**Neu:** Regression mit Unsicherheit, bedingte Normalverteilung, Hauptrichtungen einer Körperform, dieselbe Rechnung in Python und JavaScript.
**Ziel:** Ein Körper mit meinen Maßen ohne Maßband, und eigene wie fremde Teile auf meinem Foto.
**Umgesetzt (Dez 2026)** auf der Seite „Mein Twin“:
- **Größe und Gewicht reichen für den Anfang.** Gelernt an 2.018 gescannten Menschen ([BodyM](https://registry.opendata.aws/bodym/)), geprüft an
  487 anderen. Mittlerer Fehler je nach Gruppe: Brust 2,8 bis 3,1 cm, Taille 3,2 bis 3,4, Hüfte 1,9 bis 2,3, Innenbein 1,8.
- **Jedes Maß hat eine Spanne.** Sie sagt, wie stark sich Menschen gleicher Größe und gleichen Gewichts unterscheiden. Nachgezählt: 63 bis 79 %
  der echten Werte liegen darin, erwartet wären 68 %.
- **Ein Maß vom Maßband verbessert auch die anderen.** Wer mehr Taille hat als geschätzt, hat meist auch mehr Brust. Genau das rechnet die
  bedingte Normalverteilung aus (`predict` in `wardrobe/twin/statistics.py`).
- **Vom Maß zum Körper:** Aus 1.200 zufälligen Anny-Körpern je Geschlecht lernt `shape.py`, wohin jeder Punkt wandert, wenn ein Maß um 1 cm
  wächst. Ein Maßband auf dem Mesh prüft nach, sechs Korrekturrunden treffen jedes Maß genau.
- **Der Browser rechnet.** Python bereitet nur die Datei vor (`scripts.app.build_twin`, 2,5 MB). So reagiert der Körper sofort, und meine Angaben
  verlassen das Gerät nicht. Ein Test vergleicht beide Rechnungen.
- **Anprobe fremder Teile:** Bild aus dem Internet hochladen, auf Wunsch mit einem Teil aus meinem Schrank. Mein Foto speichere ich einmal.

**Foto statt Maßband? Gemessen und erst einmal weggelassen.** Umrisse von vorn und der Seite senken den mittleren Fehler im Labor von 1,8 auf 1,4 cm,
bei Handyfotos im Alltag nur von 2,0 auf 1,85 cm. Die Taille wird dort gar nicht besser (3,6 cm). Vermutlich liegt
es an der Kamera: Mit künstlich gekippten Umrissen im Training wurde das Ergebnis besser, ganz ausgeglichen war es damit nicht.
Einmal die Taille messen senkt den Fehler stärker, auf 1,5 cm.

**Grenzen:** BodyM darf nur nicht-kommerziell genutzt werden, die Modelldatei liegt deshalb unter `data/`. Der Körper hat meine Maße, aber
nicht mein Gesicht und nicht meine Haltung. Für die Schnittmuster-Simulation bleibt der Körpervergleich aus M12.

**Noch offen:** der Bildlauf mit meinem Foto auf dem PC (M9) und ein Knopf in der Erweiterung, der das Artikelfoto direkt an die Anprobe schickt.

### Zwischenschritt – Code-Review und Aufräumen (Dez 2026)
Zuerst Fehler beheben, danach umbauen, in getrennten Commits. So sieht man, ob der Umbau etwas kaputt gemacht hat.

**Was kaputt war:** Abgebrochene Uploads wurden angenommen. Transparente Shop-Bilder wurden schwarz. Das Bearbeiten-Formular wählte vor der Erkennung
„T-Shirt, Schwarz“ aus. Nach dem Löschen meines Fotos lagen noch Kopien in den Anproben. Die Outfitseite brauchte bei 200 Teilen fast 20 Sekunden.

**Wie der Code jetzt aufgeteilt ist:**
- **Eine Datei pro Seite** in `wardrobe/web/pages/` statt einer mit 390 Zeilen. Die JSON-API steht für sich in `wardrobe/api/garments.py`.
- **Skripte leihen sich nichts mehr voneinander.** Was mehrere brauchen, liegt in `wardrobe/`: Pfade und Trainingsdaten in `evaluation/dataset.py`,
  fortsetzbare Läufe in `evaluation/runs.py`, die Modellwahl in `models/recognizers.py`.
- **Skripte nach Thema:** `dataset`, `recognition`, `app` und `body3d`. Aus `python -m scripts.evaluate` wird `python -m scripts.recognition.evaluate`.
- **Bilder** drehen und auf Weiß setzen passiert nur noch in `wardrobe/images.py`, vorher gab es das viermal.

**Woran man merkt, dass der Umbau nichts verändert hat:** Alte und neue Fassung liefen mit demselben Kunstdatensatz durch die ganze Kette, vom
Testset bis zum Feintuning, und schrieben dieselben Ergebnisse.
**Verworfen:** die Skripte zu einem einzigen Programm mit Unterbefehlen zusammenzulegen. Dann bräuchte jeder Aufruf alle Bibliotheken, und FASHN
und GarmentCode laufen absichtlich in eigenen Umgebungen.

**Zweiter Durchgang:** Ein Maß wie 84,3 cm wurde auf der Twin-Seite still ignoriert, ein Doppelklick beim Speichern des Fotos konnte abstürzen, und
manche Fotos mit kaputten Kameradaten auch. Dazu eine Lücke, die es schon länger gab: **DNS-Rebinding.** Eine fremde Webseite lässt ihren Namen nach
dem Laden auf meinen Server zeigen und kann dann mitlesen, auch mein Foto. Der Browser schickt aber den fremden Namen mit. Deshalb antwortet der Server
nur noch auf IP-Adressen und Heimnetz-Namen (`wardrobe/api/protection.py`). Ein Tailscale-Name muss in `CLOSETLENS_HOSTS` stehen.
**Verworfen:** eine feste Liste erlaubter Adressen. Bekommt der PC eine neue IP-Adresse, wäre das Handy ausgesperrt.

## Stufe 4 – 3D-Anprobe mit Schnittmustern

Ersetzt die frühere grobe Avatar-Planung (LHM, 2D-Anprobe → Avatar). Ausführliche Recherche mit Quellen: Browser-Seite
„ClosetLens 3D-Anprobe“ (Claude-Artifact, Stand 29. Nov 2026).

**Ziel:** Outfits in 3D an meinem eigenen Körper mit echter Passform zusammenstellen. Der Körper soll metrisch meinen Maßen
entsprechen und am Ende auch aussehen wie ich. Realistisch für **5–10 Teile**, nicht für den ganzen Schrank: Jedes Teil wird
von Hand vermessen. Schuhe und Accessoires kann GarmentCode nicht.

**Architektur:** vier Schichten mit je einer Schnittstelle (`typing.Protocol`), wie in Stufe 1, damit jede Umsetzung
austauschbar bleibt:

| Schicht | Schnittstelle | Erste Umsetzung | Später |
|---|---|---|---|
| Körper | `BodyModel` | SMPL-X und Anny, beide an Maßband-Werte angepasst (M12) | Gaussian-Avatar mit fester Form aus M12 (M14) |
| Kleidung | `GarmentSource` | GarmentCode-Schnittmuster aus eigenen Maßen + VLM-Merkmalen (M13) | eigenes Modell Foto → Parameter (M16) |
| Drapieren | `Draper` | Warp-Simulator von GarmentCode (statische Passform) | ContourCraft-CG (mehrlagig, Bewegung, M15) |
| Anzeige | `Viewer` | three.js-Viewer in der App (glTF) | Körper als Gaussians, Kleidung als Mesh (M14) |

**Machbarkeit (Recherche 29. Nov 2026, in den Repos selbst nachgesehen):**

*Lizenzen.* Für ein nichtkommerzielles Lernprojekt reicht alles. Modelldateien und fremder GPL-Code kommen nie ins Repo.

| Teil | Lizenz | Folge für uns |
|---|---|---|
| SMPL / SMPL-X (Modelldateien) | nur nichtkommerziell, Registrierung | unter `data/`, nie ins Repo |
| GarmentCode, GarmentCodeRC, ContourCraft(-CG) | MIT | frei |
| Warp-Fork von GarmentCode | NVIDIA Source Code License, nur nichtkommerziell | reicht für uns |
| ChatGarment | Apache 2.0 | frei |
| Anny (Code) | Apache 2.0, Assets CC0 | frei; die **`smplx`-Topologie** ist ein eigener Download und nur nichtkommerziell |
| clad-body | Apache 2.0 | frei |
| ExAvatar | Code MIT | braucht SMPL-X und FLAME (beide nichtkommerziell) sowie DECA, mmpose, SAM, Depth-Anything-V2 |
| GarmentMeasurements | GPL-3.0 | nur Definitionen nachlesen; Code daraus ins Repo kopieren würde das Repo unter GPL zwingen |
| HRM²Avatar | nur Laufzeit-Code (Metal, iOS/visionOS/macOS), kein Trainingscode | Vorbild für die Aufnahme, nicht zum Trainieren |

*Python-Versionen → getrennte Umgebungen.* Warp-Fork laut GarmentCode-Anleitung **3.9**; clad-body **≥ 3.12**; Anny ≥ 3.10;
ContourCraft und ExAvatar 3.10 (conda). Plan: `garment` (3.9, PC, Simulation), `body` (3.12, Mac, Anny + clad-body + smplx),
später `contourcraft` (3.10, PC) und eine Cloud-Umgebung für ExAvatar. Schnittmuster (pygarment von PyPI, ≥ 3.6) laufen
auch in der `body`-Umgebung am Mac.

*Betriebssysteme.* clad-body ist reines Python mit torch und scipy; Windows wird nirgends erwähnt, ist aber egal, weil M12
am Mac läuft. **ContourCraft(-CG) ist Linux-only** (conda-Spec `linux-64`, eigene CUDA-Erweiterung CCCollisions,
PyTorch3D aus den Quellen) → am PC nur über **WSL2** mit CUDA. ExAvatar ist ebenfalls Linux-only (COLMAP per `apt`),
läuft aber ohnehin in der Cloud.

*VRAM.* ExAvatar braucht laut Autor **17–20 GB** für eine Sequenz (Issue #29), mehr bei mehr Frames, weil die
SMPL-X-Parameter aller Frames auf der GPU mitoptimiert werden → Cloud-GPU mit 24 GB, die 2070 reicht nicht. Warp-Simulation
pro Teil und ContourCraft auf 8 GB: unbekannt, wird in M11 bzw. M15 gemessen.

**Was die Recherche geklärt hat:**
- **Den Körper bekommt der Simulator als Mesh (`.obj`) plus Maßdatei (YAML).** GarmentCode liefert dafür schon
  SMPL-Durchschnittskörper mit (`f_smpl_average_A40.obj/.yaml`, Maße von Hand eingetragen) und einen Schalter `smpl_body`,
  der die Körperteile über eine SMPL-Punkt-Segmentierung findet. Ein SMPL-Körper mit meinen Maßen passt also direkt hinein.
- **ChatGarment näht auf GarmentCodes eigenem Durchschnittskörper**, nicht auf SMPL-X: In `run_garmentcode_sim.py` steht
  `body_name='mean_all'`, `smpl_body=False`. SMPL-X kommt erst in ContourCraft-CG dazu („Simulation from arbitrary body
  mesh“). Die frühere Angabe „neutraler SMPL-X-Körper“ stimmte also nur für den zweiten Schritt.
- **FitVTON (2026) drapiert GarmentCode direkt auf SMPL-X**: Sein Ordner `GarmentCodeV2/` (MIT) treibt Kleidung auf
  SMPL-X-Körpern mit Warp-XPBD und nutzt SMPL zur Ausrichtung. Das ist die Referenz für „mein SMPL-X-Körper im Warp-Simulator“.
- **Die Übersetzung Maßband → ~25 GarmentCode-Maße bleibt Handarbeit**, aber mit Vorlage: GarmentCode hat inzwischen ein
  PDF „Body Measurements GarmentCode“ in `docs/`, und die SMPL-YAMLs zeigen, wie die Maße per Hand eingetragen wurden.

### M10 – Schnittmuster aus meinen Maßen (1 Session, Mac)
**Neu:** parametrische Schnittmuster (Panels, Nähte, Parameter), Design- vs. Körperparameter.
**Lesen (Pflicht):** GarmentCode (SIGGRAPH Asia 2023), dazu das PDF „Body Measurements GarmentCode“ aus dem Repo.
**Abgewogene Alternative:** GarmentCode oder **GarmentCodeRC**? GarmentCodeRC ist ein Fork von GarmentCode v2.0
(Stand Aug 2024) mit einem großen Update im Feb 2025: offene Jacken, engere Hosen, hohe Taille. Es ist nicht auf PyPI
(nur Repo + `PYTHONPATH`) und hat mehr Designparameter. Das Original ist auf PyPI und dokumentiert.
**Entschieden (1. Dez 2026):** Original-GarmentCode (`pygarment` von PyPI) für M10–M12. Wechsel zu GarmentCodeRC erst in M13,
falls offene Jacken oder enge Hosen gebraucht werden (Designparameter-Schema unterscheidet sich, Körperdateien sind gleich).
**Aufgaben:**
1. **Erledigt (18. Dez 2026).** Original-GarmentCode in separater Umgebung am Mac ausgeführt. Das T-Shirt für `mean_all` ergibt acht Schnittteile und 16 Nahtverbindungen. [Referenzlauf und Messanleitung](docs/m10-masse.md).
   Der zweite Referenzlauf mit `f_smpl_average_A40` ist ebenfalls exportiert. Die Panelmaße stehen im [Review](docs/meilenstein-reviews.md).
2. Eine eigene Körpermaß-Datei (YAML) nach dem Vorbild von `f_smpl_average_A40.yaml` anlegen: meine Maßband-Werte eintragen.
   Die Messanleitung liegt vor. Offen sind die eigenen Werte in `data/m10/meine-masse.yaml`.
3. Dasselbe T-Shirt mit der Standard-Figur und mit meinen Maßen erzeugen und die Schnittteile vergleichen.
**Fertig, wenn:** ein T-Shirt-Schnittmuster aus meinen Maßen existiert und eine Tabelle Maßband-Wert ↔ GarmentCode-Maß
mit Messanleitung im Repo liegt.

### M11 – Drapieren (1–2 Sessions, PC)
**Neu:** Stoffsimulation (Masse-Feder-/FEM-Idee, Kollision, Reibung), Warp als GPU-Programmiermodell, Mesh-Formate.
**Lesen (Pflicht):** GarmentCodeData (ECCV 2024), Abschnitt Simulation.
**Aufgaben:** Warp-Fork bauen (Umgebung `garment`, Python 3.9), das T-Shirt aus M10 auf dem Standardkörper simulieren, Ergebnis
als Mesh exportieren und ansehen. Dann dasselbe auf `f_smpl_average_A40` mit `smpl_body=True`: Das ist die Vorstufe für
meinen eigenen SMPL-Körper in M12. Zeit und VRAM pro Simulation messen (wie in M7).
**Fertig, wenn:** ein drapiertes T-Shirt als 3D-Datei vorliegt (Standard- und SMPL-Körper) und Simulationszeit + VRAM notiert sind.
**Teilweise umgesetzt (23. Dez 2026).** Beide Drapes liegen vor, gerechnet auf der Mac-CPU in je rund 4,5 Minuten. Offen sind Zeit und VRAM auf dem PC. [Review](docs/meilenstein-reviews.md)

### M12 – Mein Körper (2–3 Sessions, Mac)
**Neu:** parametrische Körpermodelle (Form, Pose), Optimierung mit Gradienten über einem 3D-Modell, Messen am Mesh,
zwei Körpermodelle hinter einer Schnittstelle vergleichen.
**Lesen:** SMPL-X (CVPR 2019) als Pflicht (Einstieg über SMPL, 2015), dazu „Human Mesh Modeling for Anny Body“
(arXiv 2025, ECCV 2026).
**Aufgaben:**
1. Schnittstelle `BodyModel` (`typing.Protocol`): Parameter rein, Mesh raus, Maße am Mesh messen.
2. **Umsetzung SMPL-X** (`smplx`): Umfänge am Mesh messen (Idee von `SMPL-Anthropometry`: Umfang = Länge eines
   Querschnitts), die Optimierung über β **selbst schreiben** (Loss = Abweichung zu den Maßband-Werten + kleiner Regularisierer).
   Vorher vorhersagen, welche Maße schwer zu treffen sind.
3. **Umsetzung Anny** mit **clad-body**: Anny hat lesbare Parameter (Größe, Gewicht, Alter …), clad-body misst nach
   ISO 8559-1 und ist für einen Teil der Maße differenzierbar (`measure_grad`; die README nennt mal 12, mal 15 Schlüssel →
   selbst nachzählen). Umgebung `body`, Python ≥ 3.12. clad-body misst Anny und MHR, **nicht SMPL-X**.
4. Beide an dieselben Maßband-Werte anpassen und vergleichen.
5. Den Gewinner als Simulationskörper einsetzen (Mesh + Maß-YAML) und das T-Shirt darauf drapieren.
**Vorher klären:**
- *Wie bekommt der Simulator meinen Körper?* Teilweise beantwortet (siehe oben): GarmentCode nimmt `.obj` + YAML und kennt
  SMPL-Topologie über `smpl_body`; FitVTONs `GarmentCodeV2` nimmt SMPL-X direkt. Noch nachzulesen: wie FitVTON die Maß-YAML
  zu einem SMPL-X-Körper erzeugt. SMPL und SMPL-X haben verschiedene Topologien (6.890 vs. 10.475 Punkte).
- *Wie kommt eine Anny-Form in die SMPL-X-Welt?* Anny kann ihr Mesh in `smplx`-Topologie ausgeben (dann gilt die
  SMPL-X-Lizenz). Weil Punkt i dann Punkt i bei SMPL-X entspricht, lässt sich β per Punkt-zu-Punkt-Abstand anpassen; das
  braucht M14 (ExAvatar will SMPL-X-β). Alternative: SOMA-X (NVIDIA, Apache 2.0) vereinheitlicht SMPL-X, Anny, MHR und
  GarmentMeasurements.
**Fertig, wenn:**
1. **Messrauschen:** jedes Maß 2–3-mal genommen, eigene Streuung notiert (Rumpfmaße sind laut Literatur am wenigsten wiederholbar).
2. **Testmaße:** 2–3 Maße nicht zum Anpassen benutzt, nur zum Prüfen (wie Train/Test in M4).
3. **Silhouette:** Umriss des Modells über ein Front- und ein Seitenfoto von mir gelegt.
4. **Tabelle:** Fehler auf den Testmaßen für SMPL-X und Anny nebeneinander, mit meinem Messrauschen als Maßstab.
Dazu: das T-Shirt ist auf meinem Körper drapiert.

### M13 – Mein Schrank in 3D (2–3 Sessions)
**Neu:** strukturierte VLM-Ausgabe für Schnittmuster-Parameter, Texturen auf Meshes, glTF und three.js.
**Lesen (Pflicht):** NGL (2026), dazu ChatGarment (CVPR 2025).
**NGL nachbauen:** Der NGL-Code ist weiter nur angekündigt („will be released“). Wir bauen den Ansatz mit dem lokalen VLM
nach: feste Fragen, Antworten per JSON-Schema über **Ollama Structured Outputs** (statt NGLs Logits-Masking, im Prinzip
dasselbe), Regeln, die die Antworten in GarmentCode-Parameter übersetzen.
**Aufgaben:**
1. Für 3–5 eigene Teile: Typ und Stilmerkmale per lokalem VLM als JSON (wie M1, Fragen und Schema nach Art von NGL),
   Längen und Weiten per Maßband, Farbe aus dem freigestellten Foto.
2. Schnittmuster erzeugen, auf meinem Körper drapieren, als glTF speichern.
3. Ein 3D-Viewer in der App (three.js): Oberteil + Unterteil wählen, am Körper drehen.
**Fertig, wenn:** ich in der App zwei eigene Teile wähle und sie zusammen an meinem Körper in 3D sehe.

### M14 – Mein Körper 1:1 (3 Sessions, Cloud-GPU)
**Ziel:** ein Avatar, der aussieht wie ich und metrisch meinen Maßen entspricht. Gaussians liefern das Aussehen, das Mesh
Form, Kollision und Maße.
**Neu:** differenzierbares Rendern, Optimierung über Hunderttausende Primitive, Gaussians an ein Mesh binden, Photogrammetrie.
**Lesen:** 3D Gaussian Splatting (Kerbl et al., SIGGRAPH 2023) als Pflicht, dazu ExAvatar (ECCV 2024) und HRM²Avatar
(SIGGRAPH Asia 2025).
**Aufgaben:**
1. **Aufnahme** in eng anliegender Sportkleidung bei gleichmäßigem Licht (ExAvatar empfiehlt draußen, wegen weicher Schatten):
   zuerst A-Pose, während das Handy ein bis zwei Runden um mich kreist (oder Stativ, und ich drehe mich langsam), danach eine
   kurze Bewegungssequenz (Arme heben, Ellbogen beugen, Beine heben), angelehnt an das Aufnahmeprotokoll von HRM²Avatar.
2. **Statischer Scan** aus dem A-Pose-Teil (Photogrammetrie oder Gaussian Splatting mit Mesh-Extraktion), das Körpermodell
   aus M12 daran anpassen: die unabhängige Prüfung der Maße aus M12.
3. **ExAvatar in der Cloud trainieren, mit fester Körperform aus M12.** Im Code nachgesehen: ExAvatar optimiert die Form
   standardmäßig mit (`shape_param` und `joint_offset` stehen in `get_optimizable_params`, `avatar/common/nets/module.py`).
   Festhalten heißt: unsere β eintragen (die ersten 10 von 100 Formparametern, Rest 0, laut Autor in Issue #34) und die beiden
   Einträge aus der Liste nehmen. Zusätzlich lernt ExAvatar Punkt-Verschiebungen am Mesh: Maße deshalb am Grundmesh und am
   verschobenen Mesh getrennt prüfen. Falls in M12 Anny gewinnt, die Form vorher nach SMPL-X übertragen.
4. **Zusammensetzen** im Viewer: Gaussian-Körper plus simulierte Kleidungs-Meshes, Körper-Gaussians unter dem Stoff ausblenden
   (Ansatz aus „Interactive Multilayer Gaussian Garments for Low-Cost Try-On“, Graphics Interface 2025).
**Vorher klären:** Cloud-GPU-Anbieter und Kosten pro Trainingslauf (24 GB nötig, siehe Machbarkeit); Laufzeit von ExAvatar
(Konfiguration: 5 Epochen, Frames auf 5 fps ausdünnen spart Zeit und VRAM); Vorverarbeitung braucht DECA, Hand4Whole, mmpose,
SAM und Depth-Anything-V2, also am besten alles in einer Cloud-Sitzung.
**Fertig, wenn:** eine Tabelle die Maße am Avatar-Mesh gegen Maßband und Scan zeigt und ein Outfit aus zwei eigenen Teilen auf
dem Avatar aus drei Blickwinkeln gerendert ist.
**Erwartung:** Ein simuliertes Kleidungs-Mesh mit Fototextur wirkt neben einem fotorealistischen Körper künstlicher.

### M15 – Mehrlagig und Bewegung (optional, 2 Sessions, PC über WSL2)
**Neu:** gelernte Stoffsimulation (Graph-Netze), Durchdringungen zwischen Lagen.
**Lesen:** HOOD (CVPR 2023), ContourCraft (SIGGRAPH 2024), nur überfliegen: Werkzeuge.
**Aufgaben:** **ContourCraft-CG** aus dem ChatGarment-Umfeld statt des originalen ContourCraft prüfen: Es simuliert auf
beliebigen Körper-Meshes ab beliebiger Startpose und kann mit Blender rendern. Linux-only → WSL2; VRAM auf 8 GB messen.
**Fertig, wenn:** Jacke über Shirt ohne sichtbare Durchdringung, optional in einer kurzen Bewegung.

### M16 – Eigenes Modell Foto → Schnittmuster (optional, ganz am Ende)
Bisher M15, unverändert. Ein eigenes Modell sagt GarmentCode-Parameter aus einem Kleidungsfoto vorher (Daten:
GarmentCodeData; Vorbilder: GarmentX, DressWild). Hauptproblem: GarmentCodeData ist gerendert, die Lücke zu echten Handyfotos
ist dieselbe wie Shopfoto → Handyfoto in M6, nur größer.

**Papers lesen:** vor jedem Meilenstein das Pflicht-Paper selbst in zwei Durchgängen: (1) Abstract, Abbildungen,
Limitations: passt es zu meinem Fall? (2) Methodenteil mit dem Code daneben. Danach stellt Claude drei Verständnisfragen,
die ich beantworte, bevor wir bauen. Pflicht: GarmentCode (M10), GarmentCodeData (M11), SMPL-X (M12), NGL (M13),
3DGS (M14). Zusammenfassungen von Claude enthalten Fehler (die erste Recherche hielt DressWild für nicht existent, die zweite
den ChatGarment-Nähkörper für SMPL-X): selbst nachlesen.

---

## Ausblick (nicht eingeplant)
**3D-Anprobe weiter:** Gaussians auch auf der Kleidung (Gaussian Garments, Multiview-Video pro Teil), Körper aus Einzelfotos
(SAM 3D Body → MHR → SMPL-X, eher Cloud-GPU), Stoffeigenschaften aus Fotos (Image2Garment).
- **FitVTON (2026)** zeigt, dass man mit simulierten GarmentCode-Daten ein 2D-Diffusionsmodell für passformbewusste Anprobe
  trainieren kann. Es braucht dafür aber FLUX.1 Kontext und vier Rechenzentrums-GPUs und steuert die Passform nur grob über
  16 Körpergrößen-Prototypen (laut eigener Limitations keine Zentimeter-Maße).
- **Einzelbild-Avatare** wie Forwardrobe oder LHM sind schnell, erfinden aber die Rückseite und prüfen die Körpermaße nicht.

Das eigene Zimmer mit Möbeln und echten Maßen in 3D digitalisieren.

Kleidungsfotos per Bildbearbeitungs-Modell glätten (keine Falten, wie perfekt ausgebreitet). Frühestens nach M9, weil es dieselben
Diffusion-Grundlagen braucht. Nur als zusätzliche Anzeige-Version speichern; Erkennung und Messung laufen weiter auf dem echten Foto,
weil generierte Bilder Logos und Muster verändern können.
