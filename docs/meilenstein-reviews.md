# Meilenstein-Reviews vom 18. Dezember 2026

Der Mac dient als Client für den vorhandenen Schrank. Beim App-Start bleiben Erkennung, Bildsuche und Anprobe-Worker ausgeschaltet. Attributsuche, Outfitvorschläge und Trageprotokoll funktionieren mit SQLite. Die Modellprogramme sind separate Einstiegspunkte für einen entsprechend ausgestatteten Rechner.

| M | Implementierung und Review | Ausstehende Abnahme |
|---|---|---|
| M1–M6 | Bereits implementierter Schrank mit Bilderkennung, Korrekturen und Suche. Der Review des Bestands hat die Migration alter Datenbanken und den Schutz manueller Korrekturen im Worker ergänzt. Fünf bestehende Teile samt Vorschaubildern waren abrufbar. Fehlende Embeddings holt der Worker beim Start nach, auf dem Mac `scripts.app.embed_garments`. | Die früher zurückgestellte Qualitätsmessung auf Handyfotos bleibt offen. |
| M7 | Vorhandenen dynamischen int8-Export der Marqo-Probe auf allen 783 Validierungsbildern geprüft. 95,4 MB, Kategorie 0,977, Farbe 0,826, Formalität 0,920. Die entsprechende Kurve und Tabelle sind aktualisiert. | Statisches Marqo-int8 und der vollständige Vergleich mit dem feingetunten Checkpoint auf dem PC. |
| M8 | **Abgeschlossen.** Drei saisonal sortierte Kombinationen im realen Schrank. Je Kalendertag und Teil ist genau ein Trageeintrag möglich. Die Statistik führt ungetragene Teile zuerst auf. Der Seitentest prüft Winterreihenfolge und doppelte Eingaben. | — |
| M9 | Outfitformular, lokaler Foto-Upload, persistente Warteschlange, Statusseite und Ergebnisroute implementiert. Lokale FASHN-Umgebung eingerichtet. Der Mac-Lauf auf MPS stieß auf eine nicht unterstützte float64-Operation. Der CPU-Lauf wurde vor dem ersten Ergebnis beendet. **Erster vollständiger Lauf am 27. Dezember** mit den Demo-Bildern von FASHN auf einer Linux-CPU: 12 Schritte, 1.898 s, 7,3 GB Arbeitsspeicher, Ergebnis per Sichtprüfung gut, nur der Gürtel der Person fehlt. Am selben Tag auf der RTX 2070 des PCs mit echtem Worker: 20 Schritte, 57 s, höchstens 7,2 GB belegt. | Vollständiger Lauf und Sichtprüfung mit einem freigegebenen Personenfoto. |
| M10 | Dasselbe Shirt-Design mit zwei Referenzkörpern exportiert. Die Eckpunkte des linken Vorderteils spannen bei mean_all 27,4 × 50,0 cm auf, beim SMPL-Referenzkörper 23,6 × 45,7 cm. Beide Muster haben acht Panels. Messanleitung und private YAML-Vorlage liegen vor. | Persönlicher Vergleich mit echten Maßbandwerten. |
| M11 | Warp-Fork auf dem Mac kompiliert. **T-Shirt am 23. Dezember auf beiden Referenzkörpern simuliert (Mac-CPU).** mean_all: 411 Schritte, 264 s, 536 MB Spitzenspeicher. SMPL-Referenzkörper: 414 Schritte, 279 s, 575 MB. Beide Läufe erreichen das Gleichgewicht, die Zähler melden keine Durchdringung mit dem Körper oder sich selbst. Sichtprüfung im Viewer von vorn und schräg hinten. Beide Läufe liefen gleichzeitig. | Zeit und VRAM auf der GPU des PCs. |
| M12 | Anny 0.3.1 und clad-body 0.6.1 auf die Maße der SMPL-Referenz-YAML angepasst. Bei den zurückgehaltenen Maßen lag die Unterbrust um 2,7 cm höher, der Oberschenkel um 10,1 cm niedriger. Das ist für eine persönliche Passform zu ungenau. Der SMPL-X-Einstieg verwendet eigene, näherungsweise horizontale Messebenen. | SMPL-X-Lauf mit lokalen lizenzierten Gewichten, harmonisierte Messpunkte, eigene Wiederholungsmessungen, Silhouetten und Modellvergleich. |
| M13 | Offline-Viewer mit Auswahl für Oberteil, Unterteil und Kleid, am 23. Dezember in Chrome mit den M11-Drapes geprüft, separaten GLB-Routen und Exporter für freigegebene Drapes. Farbe aus dem freigestellten Foto. Der optionale Serverbefehl `scripts.body3d.design_from_photo` fragt das lokale VLM nach Ausschnitt und Ärmeln und übernimmt vorhandene Umfangs- und Längenmessungen. Ohne registrierte Modelle zeigt die Seite den Datenstand. Die WebGL-Ansicht wird erst per Klick geladen. | Vermessene Kleidungsstücke und geprüfte GLBs auf demselben Körper. Der Foto-zu-Design-Schritt braucht noch einen End-to-End-Test am eigenen Schrank. |
| M14 | Lokale Vorbereitung eines Videos für das ExAvatar-Custom-Format. Fünf Bilder je Sekunde, fortlaufende Frame-IDs und ein separat gehaltener Testabschnitt. | Persönliche Aufnahme, freigegebene SMPL-X-/FLAME-Assets, validierte feste Körperform und ein budgetierter GPU-Trainingslauf. |
| M15 | Werkzeug zum Prüfen zweier drapierter Meshes auf Dreiecksüberschneidungen. Ein ausbleibender Kontakt beweist allein weder korrekte Lage noch Passform. | ContourCraft-CG mit passenden Jacken- und Shirt-Meshes auf Linux/CUDA, Sichtkontrolle und Speichermessung. |
| M16 | Trainings- und Vorhersagecode für Shirt- und Ärmellängen aus Frontsilhouetten. Öffentlicher GarmentCodeData-Batch und offizieller Split liegen lokal vor. Das Training sieht getrennte Designs, der Test vergleicht den Fehler mit dem Trainingsmedian. Erster Lauf am 23. Dezember mit 162 Trainings- und 12 Testshirts, ohne asymmetrische Designs. Mittlerer Fehler: Shirtlänge 0,059 (Trainingsmedian 0,265), Ärmellänge 0,144 (0,255). | Mehr Testshirts, denn 12 sind zu wenige für eine belastbare Aussage. Prüfung an echten freigestellten Shirts. |

## Einstiegspunkte für einen späteren Serverlauf

Die Befehle sind unabhängig vom Start der Web-App. Persönliche Aufnahmen und Modellgewichte gehören unter `data/`.

| Aufgabe | Programm und Eingaben |
|---|---|
| 2D-Anprobe | `scripts.app.render_try_on` arbeitet ein von der App vorbereitetes Verzeichnis mit Personenfoto und Kleidungsreferenzen ab. Der Worker erwartet Python unter `data/m9/venv` und die Gewichte unter `data/m9/weights`. Einrichtung und Modelldownload erfolgen in der separaten FASHN-Umgebung. [FASHN](https://github.com/fashn-AI/fashn-vton-1.5) |
| Schnitt und Drape | `scripts.body3d.make_pattern --body … --design … --output …`, danach `scripts.body3d.drape_pattern …_specification.json --body mean_all --output …`. Original-GarmentCode und sein Warp-Fork müssen im jeweiligen Python-Pfad liegen, der Fork vor dem installierten Warp (Befehl unten). Die Simulation verwendet `system.json`, Körpermeshes und Texturen aus dem Original-Checkout. [GarmentCode](https://github.com/maria-korosteleva/GarmentCode) |
| Körpervergleich | `scripts.body3d.fit_anny masse.yaml --output …` und `scripts.body3d.fit_smplx masse.yaml --models … --output …`. Jede Variante schreibt ihr Referenzmesh und einen Messbericht. [Anny](https://github.com/naver/anny) · [clad-body](https://github.com/datar-psa/clad-body) |
| Viewer | `scripts.app.publish_mesh --body …obj --drape …glb --id … --cutout …png` registriert ein Teil für `/fitting`. Der Viewer erwartet Meter, die Y-Achse nach oben und einen gemeinsamen Ursprung. |
| Avatar | `scripts.body3d.prepare_avatar_frames aufnahme.mp4 neuer-subjektordner` benötigt FFmpeg. Vor dem Fitting die Bildauswahl auf vollständige Sichtbarkeit prüfen. [ExAvatar-Custom-Format](https://github.com/mks0601/ExAvatar_RELEASE/tree/main/fitting) |
| Zwei Lagen | `scripts.body3d.check_layers shirt.glb jacke.glb` verwendet trimesh und python-fcl. Beide Meshes müssen im selben Koordinatensystem vorliegen. [ContourCraft-CG](https://github.com/biansy000/ContourCraft-CG) |
| Foto zu Parametern | `scripts.body3d.pattern_regression train batch.parquet splits.json modell.joblib` und `scripts.body3d.pattern_regression predict modell.joblib cutout.png`. Für das Training werden pyarrow, PyYAML mit LibYAML, trimesh, NumPy, Pillow und scikit-learn benötigt. [GarmentCodeData](https://igl.ethz.ch/projects/GarmentCodeData/) · [Parquet-Aufbereitung](https://huggingface.co/datasets/chibifire/datasource-garmentcodedata-v2-parquet) |

### Drape auf dem Mac

Aus dem Projektordner. Der Lauf dauert auf der CPU rund fünf Minuten.

```bash
PYTHONPATH=$PWD/data/m11/warp:$PWD/data/m10/GarmentCode DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib \
  data/m10-venv/bin/python -m scripts.body3d.drape_pattern data/m10/reference/t-shirt/t-shirt_specification.json \
  --body mean_all --output data/m11/neutral-drape
```
