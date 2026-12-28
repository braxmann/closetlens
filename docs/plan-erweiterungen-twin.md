# Plan: Größenprüfung, Vinted-Suche und Twin weiterentwickeln

Stand 27. Dezember 2026. **Umgesetzt:** Schritt 2 (Version 0.4) und der Knopf für die Testfälle aus Schritt 1. Alles andere ist ein Vorschlag. Betrifft M9b (Größenprüfung), M9c (Vinted-Suche) und
M9d (Twin) aus dem [Lernpfad](../LERNPFAD.md). Zahlen in eckigen Klammern verweisen auf die [Studien](#quellen) am Ende.

## Das Wichtigste

1. **Zuerst die Größe.** Eine gemeinsame Skala in Zentimetern verbindet Größenprüfung und Twin. Heute vergleicht die Erweiterung nur
   gleiche Schreibweisen: Wer „M“ gespeichert hat, bekommt bei „EU 38“ keine Antwort. *(Seit Version 0.4 behoben.)*
2. **Zwei Maße mit dem Maßband bringen mehr als jedes Foto-Modell.** Mit Brust und Taille trifft der Twin die Oberteilgröße in 86 statt 65 %
   der Fälle (Rechnung unten).
3. **Bild und Passform bleiben getrennt.** Das Anprobebild zeigt, wie ein Teil aussieht. Ob es passt, sagen Zahlen. Modelle, die
   beides können, gibt es in Studien, aber ich habe keines mit veröffentlichten Gewichten gefunden.
4. **Die Vinted-Suche sortiert künftig vor allem, was ich selbst geöffnet habe.** Das ist mit Vinteds Regeln eher vereinbar als eine
   eigene Suche, und Vinted testet inzwischen selbst eine Bildersuche.

## Reihenfolge

| Schritt | Was entsteht | Mein Teil | Aufwand | Braucht den PC |
|---|---|---|---|---|
| 1. Echte Testfälle | Größenfelder von echten Vinted-Seiten als Tests | 30 Artikel öffnen und speichern | klein | nein |
| 2. Eine Skala für alle Größen | M, EU 38, UK 12 und W29 werden vergleichbar, Twin-Maße zählen mit | Brust und Taille messen | mittel | nein |
| 3. Aus Käufen lernen | Marke und Vorliebe verschieben die Empfehlung | „passt / zu klein / zu groß“ anklicken | mittel | nein |
| 4. „An mir zeigen“ | Anprobebild direkt von der Artikelseite | erster Lauf mit meinem Foto | mittel | ja |
| 5. Passform-Karte | der Twin zeigt farbig, wo ein Teil eng oder weit ist | – | mittel | nein |
| 6. Angebote vergleichen | geöffnete Angebote in einer Rangliste | im Alltag benutzen | mittel | nein |
| 7. Fake-Wahrscheinlichkeit eichen | aus der Schätzung wird eine geprüfte Zahl | echte und falsche Teile markieren | klein, dauert Monate | nein |

Schritt 4 kann jederzeit vorgezogen werden, sobald ich am PC bin. Die Zielwerte bei „Fertig, wenn“ sind selbst gesetzt.

## Größenprüfung

### Schritt 1 – Echte Testfälle
**Warum:** Vinted stellt die Größen um. Laut [Hilfeseite](https://www.vinted.com/help/3/1551-clothing-size-improvements-in-listings) wurden Damen- und
Kindergrößen neu zugeordnet. [Dotb](https://dotb.io/guides/vinted-catalog-size-update-jul-2026) beschreibt ab Juli 2026 eine einzelne Angabe wie
„EU 38“ statt „M / 38 / 10“, alte Anzeigen bleiben. [Supervint](https://supervint.com/guides/vinted-size-filter-wrong-sizes) nennt dagegen November 2025
und Bereiche wie „M / UK 12-14“. Was davon in Deutschland gilt, zeigen nur echte Seiten.

**Was:** Ein Knopf „Als Testfall speichern“ legt Größe, Marke, Kategorie und Maße als Datei auf meinem Rechner ab, ohne Angaben zur Person.
Daraus werden Tests.

**Fertig, wenn:** 30 Artikel aus mindestens vier Kategorien vorliegen und das neue Format darin geklärt ist.

### Schritt 2 – Eine Skala für alle Größen
**Warum:** Mit den Regeln von Version 0.3 nachgeprüft:

| Gespeichert | Artikel | Ergebnis in Version 0.3 |
|---|---|---|
| Damen-Oberteil M | M / 38 / 10, M / UK 12-14 | richtig gelesen |
| Damen-Oberteil M | EU 38, FR 40, IT 42, UK 12, US 8 | keine Antwort |
| Herren-Oberteil M | EU 50, UK 40 | keine Antwort |
| Damen-Hose 38 | FR 40, IT 42 | „groß“ und „zu groß“, weil das Land ignoriert wird. **Falsch** |
| Damen-Hose 38 | W29, UK 12 | keine Antwort |

**Was:** Jede Angabe wird in einen Bereich in cm übersetzt (Brust, Taille, Hüfte), je Abteilung und Land. Umrechnungstabellen widersprechen
sich, deshalb ein Bereich und keine einzelne Zahl. Meine Vergleichsteile und die Maße vom Twin liegen auf derselben Skala. Teile mit gleicher
Schreibweise zählen zuerst, weil in ihnen schon steckt, wie weit ich etwas mag. Muss umgerechnet werden, entscheidet die genauere Angabe.
App und Erweiterung tauschen das Profil als Datei aus, damit der PC nicht laufen muss.

**Wie viel die Maße bringen:** Gerechnet an den 487 BodyM-Testpersonen, die der Twin nicht kennt. Größen nach EN 13402-3, Messfehler am
Maßband mit 1,5 cm (Standardabweichung) angenommen.

| Eingabe | Oberteilgröße genau getroffen | Taille höchstens 1 Zoll daneben |
|---|---|---|
| Größe und Gewicht | 65 % | 65 % |
| + Taille gemessen | 69 % | 99 % |
| + Brust gemessen | 86 % | 68 % |
| + beides | 86 % | 99 % |

Das gilt für die Konfektionsgröße nach Norm, nicht für das, was Marken daraus machen. Eine Studie hält Alter, Geschlecht, Größe und
Gewicht bei dehnbarer Sportkleidung für ausreichend [1]. Bei festen Stoffen lohnt sich das Maßband.

**Umgesetzt:** Die Tabellen sind Mittelwerte aus den Größentabellen von 14 Marken, je Tabelle 5 bis 11. Wie gut das trifft, steht im [Lernpfad](../LERNPFAD.md) bei M9b.

**Fertig, wenn:** höchstens 3 der 30 Testfälle ohne Antwort bleiben und keiner eine falsche Umrechnung hat.

### Schritt 3 – Aus Käufen lernen
**Warum:** Große Shops lösen das mit bayesschen Modellen: Person und Artikel bekommen je eine „wahre“ Größe, die Differenz sagt „klein“, „passt“ oder
„groß“ vorher [2][3]. Zalandos SizeFlags kombiniert Rückmeldungen mit Vorwissen von Fachleuten [4]. Das passt gut zu wenigen eigenen Daten.

**Was:** Nach einem Kauf klicke ich „passt“, „zu klein“ oder „zu groß“. Startpunkt sind die heutigen Faustregeln (4 cm pro Größe, 2 cm am Bund).
Jede Rückmeldung verschiebt meine bevorzugte Weite je Kleidungsart und den Versatz der Marke. Die Erweiterung zeigt dann
„passt wahrscheinlich (80 %)“ mit Begründung je Körperstelle. Eine Studie mit 270 Frauen bewertet Jacken genauso nach der Luft je Körperstelle [5].

**Vorab testen:** an den öffentlichen Daten von ModCloth und RentTheRunway mit Passform-Rückmeldungen [6].

**Fertig, wenn:** das Modell dort mit 3 bis 5 bekannten Käufen pro Person besser vorhersagt als die Faustregel.
**Abbruch:** Ist es nicht besser, bleiben die Faustregeln und nur der Markenversatz kommt dazu.

## Anprobe und Twin

### Schritt 4 – „An mir zeigen“
**Was:** Ein Knopf auf der Artikelseite schickt das Foto an die Anprobe auf dem PC. Das Ergebnis erscheint neben der Größenaussage.

**Vorher am PC messen:** Die [Modellseite](https://huggingface.co/fashn-ai/fashn-vton-1.5) nennt rund 8 GB Grafikspeicher und 5 Sekunden auf einer H100.
Die RTX 2070 liegt also genau an der Grenze. Außerdem ist das Zahlenformat bfloat16 erst ab der nächsten Kartengeneration eingebaut. PyTorch bildet es
auf der 2070 nach, was langsam sein kann. Start mit 20 statt 30 Schritten.

**Regeln:** Viele Artikelfotos zeigen andere Menschen. Sie gehen deshalb nur an den eigenen PC, nie in die Cloud, und werden nach dem Bild gelöscht.
Der Server lässt nur die eigene Erweiterung zu (`wardrobe/api/protection.py`).

**Fertig, wenn:** fünf echte Artikel an mir zu sehen sind und Zeit und Speicher notiert sind.
**Abbruch:** Läuft es auf 8 GB nicht oder dauert länger als 5 Minuten, prüfe ich [CatVTON](https://github.com/Zheng-Chong/CatVTON-Page) (laut Projekt unter 8 GB
bei 1024 × 768, Lizenz noch zu klären).

### Schritt 5 – Passform-Karte
**Was:** Der Twin färbt Brust, Taille und Hüfte danach, wie viel Luft das Teil dort hat: „Brust 6 cm Luft, Taille 1 cm zu eng“. Grundlage sind
Maße aus der Beschreibung oder von eigenen Teilen. Das braucht keine Simulation und läuft im Browser.

**Warum:** Es zeigt die Passform ehrlich, was ein Anprobebild nicht kann. Richtwerte für die Luft gibt es: 62 Männer
bevorzugten beim Sakko je nach Körpermaß rund 5 bis 8 cm an der Brust [7].

**Fertig, wenn:** die Karte bei zehn eigenen Teilen mit meinem Gefühl beim Tragen übereinstimmt.

### Was der Twin nicht bekommt
- **Körpermaße aus einem einzelnen Foto.** SAM 3D Body glättet Besonderheiten des Körpers in Richtung Durchschnitt [8]. Apps mit
  mehreren Bildern lagen an der Taille im Mittel 3,4 cm daneben [9], also etwa so weit wie unsere Schätzung aus Größe und Gewicht.
- **Als Kür möglich:** ein Handy-Scan mit vielen Fotos. PolyCam wich im Mittel weniger als 16 mm von einem Profi-Scanner ab [10]
  (geprüft an Schwangeren). Das liefert meine echte Form, das Maßband bleibt für die Maße einfacher.
  Aus einem Foto würde ich nur die Haltung übernehmen und die Form aus den Maßen. Dieser Weg hat sich in einer Studie bewährt [11].

## Vinted-Suche

### Schritt 6 – Angebote vergleichen
**Warum der Kurswechsel:** Die [AGB ab 5. Oktober 2026](https://legal-assets.vinted.com/legal/terms/fr/fr-FR/terms-and-conditions-v13.pdf) verbieten externe Software-Tools
ohne Erlaubnis. Das trifft streng genommen auch die Größenprüfung. Eine Erweiterung, die selbst Seiten öffnet, fällt aber vermutlich stärker auf
und riskiert eher mein Konto. Dazu kommt, dass Vinted laut [Berichten](https://www.check-app.de/2025/09/11/vinted-bildersuche-was-steckt-dahinter-und-warum-viele-sie-noch-nicht-haben/)
eine eigene Bildersuche ausrollt.

**Was:** Ich suche selbst bei Vinted. Die Erweiterung sammelt auf Klick die Angebote der offenen Seite und sortiert sie nach
Ähnlichkeit, Preis, Zustand und Fake-Wahrscheinlichkeit. Die Größe bleibt wie bisher ein Filter und verändert die Rangliste nicht.
Die automatische Suche bleibt als Option, mit den heutigen Grenzen: höchstens acht Seiten pro Klick, Halt bei der Mensch-Prüfung.

**Bildvergleich realistisch sehen:** In einer Studie fand unser Modell (Marqo) mit Katalogfotos in 76 % der Fälle das richtige Teil unter den ersten zehn,
mit Handyfotos nur in 51 % ([The Photo Gap](https://huggingface.co/papers/2611.41388)). Marke, Text und Preis müssen
also weiter mitzählen. Ein Zuschnitt auf das Kleidungsstück holte rund ein Viertel des Abstands zurück. Unsere Suche nimmt bisher das ganze Foto,
deshalb ist ein Rahmen zum Zuschneiden der erste Versuch. [MODA](https://github.com/hopit-ai/Moda)
(MIT) meldet auf dem LookBench 67,6 statt 63,8 % für Marqo. Ein Wechsel lohnt nur, wenn 50 eigene Fotopaare das bestätigen.

**Fertig, wenn:** bei zehn echten Suchen mein Favorit in mindestens acht Fällen unter den ersten fünf steht.

### Schritt 7 – Fake-Wahrscheinlichkeit eichen
**Warum:** Startwert und Faktoren sind von Hand gewählt. 20 % heißt heute nicht, dass 20 von 100 solchen Teilen falsch sind.

**Was:**
- **Neues Anzeichen:** dasselbe Foto bei mehreren Verkäufern, geprüft nur unter den geladenen Angeboten. Geteilte Bilder verrieten in einer Studie mit
  473.000 Fotos Verkäufer von Fälschungen 30 % besser als reine Objekterkennung [12].
- **Fälle mit bekannter Wahrheit:** eigene Käufe und von Vinted geprüfte Teile. Gespeichert werden nur die Anzeichen, keine Personendaten.
- **Eichen statt neu trainieren:** Mit wenigen Fällen werden nur Verschiebung und Steigung der heutigen Schätzung angepasst. Solche einfachen Verfahren schnitten
  in einem großen Vergleich am besten ab [13].

**Fertig, wenn:** mindestens 30 echte und 30 falsche Fälle vorliegen und der Brier-Score besser ist als mit dem festen Startwert. Bis dahin steht „nicht geeicht“ daneben.
Vielleicht kommen nie genug Fälle zusammen, dann bleibt es dabei.

**Kein Sprachmodell als Prüfer.** Neuere Arbeiten werben damit, testen aber zum Beispiel nur an 115 erfundenen Angeboten [14].

## Andere GitHub-Projekte

| Projekt | Was es kann | Was wir damit machen |
|---|---|---|
| [GarmentIQ](https://github.com/lygitdata/GarmentIQ) (MIT) | findet Messpunkte auf Kleidungsfotos | Experiment: eigene Teile neben einem A4-Blatt fotografieren statt messen. Andere Systeme lagen unter festen Aufnahmebedingungen etwa 1,2 cm daneben [15] |
| [body-measurement-to-smpl-beta](https://github.com/tharuneshwar-s/body-measurement-to-smpl-beta) (MIT) | Körper aus Größe und Gewicht im Browser | gleiche Idee, ähnlicher Fehler. Der Datensatz ANSUR II ist eine zweite Prüfung für den Twin |
| [clad-body](https://github.com/datar-psa/clad-body) (Apache-2.0) | misst Körpermodelle nach ISO 8559-1 | nutzen wir in M12 schon |
| [Fast-SAM-3D-Body](https://github.com/yangtiming/Fast-SAM-3D-Body) (MIT, Modell mit eigener Lizenz) | Haltung aus einem Foto | später, nur für die Haltung |
| [vinted-ai-assistant](https://github.com/axelhamil/vinted-ai-assistant) (AGPL-3.0) | Marktpreis und Echtheit per Cloud-KI | nur Ideen, kein Code: Lizenz und Datenschutz passen nicht |
| [vinted-deal-radar](https://github.com/hivetabsLab/vinted-deal-radar) | Preisalarm über Vinteds interne Schnittstelle | nicht nachbauen |
| [fit-vton](https://github.com/NatalieCarlebach1/fit-vton) (MIT) und [FitControler](https://github.com/tiny-smart/FitControler) | Anprobe mit echter Passform | beobachten. Bei beiden fehlen die Gewichte |

**Passform-Anprobe wird interessant, wenn** Gewichte und Lizenz veröffentlicht sind und das Modell auf 8 GB läuft. Der Datensatz
[FIT](https://huggingface.co/papers/2604.08526) mit 1,13 Millionen Beispielen zeigt, wohin es geht. Einen Download habe ich nicht gefunden.

## Bewusst nicht
- Vinted leer scrapen oder mit Vinted-Fotos trainieren, Mensch-Prüfung umgehen.
- Ein Urteil „Fake“ oder „echt“. Es bleibt eine Wahrscheinlichkeit.
- Stoffsimulation für fremde Artikel. Dafür fehlt das Schnittmuster. Sie bleibt bei den eigenen Teilen (M13).

## Meine Entscheidungen
1. **Richtung der Vinted-Suche:** geöffnete Angebote sortieren (Vorschlag) oder die automatische Suche weiter ausbauen, mit mehr Risiko fürs Konto.
2. **Nur für mich oder im Chrome Web Store?** Vorschlag: vorerst nur für mich. Der Store verlangt seit August 2026
   [strengere Angaben zum Umgang mit Daten](https://developer.chrome.com/blog/cws-policy-updates-2026), und Vinteds AGB blieben ein Risiko für alle, die sie installieren.
3. **Reihenfolge:** Größe zuerst (Vorschlag) oder das Anprobebild, sobald ich am PC bin.

## Grenzen dieser Recherche
Die Studien habe ich fast alle nur als Zusammenfassung gelesen, arXiv war von hier nicht erreichbar. Angaben zu GitHub-Projekten sind
deren eigene. Auf Vinted selbst wurde nichts geprüft.

## Quellen
1. [Predicting User's Measurements without Manual Measuring](https://consensus.app/papers/details/w:6efd9d63-5a36-4868-959a-d6c118a8c79a/?utm_source=claude_desktop) (Vleugels et al., 2022)
2. [Bayesian Models for Product Size Recommendations](https://consensus.app/papers/details/w:234e469f-68cf-4def-84db-e542291836ff/?utm_source=claude_desktop) (Sembium et al., 2018)
3. [A hierarchical bayesian model for size recommendation in fashion](https://consensus.app/papers/details/w:bebec68b-57fc-4c6c-a6f2-83eb12625cff/?utm_source=claude_desktop) (Guigourès et al., 2018)
4. [SizeFlags: Reducing Size and Fit Related Returns in Fashion E-Commerce](https://consensus.app/papers/details/w:8590f38c-25ef-43df-b986-1c2fe45a3e0c/?utm_source=claude_desktop) (Nestler et al., 2021)
5. [An Interpretable Multi-Dimensional Fit Evaluation Framework for Online Apparel Size Recommendation](https://consensus.app/papers/details/w:49af3c77-d981-4d91-afb7-c894244530f7/?utm_source=claude_desktop) (Zhang et al., 2026)
6. [Decomposing fit semantics for product size recommendation in metric spaces](https://consensus.app/papers/details/w:c4446daa-8306-445f-bb07-534a8c8ea082/?utm_source=claude_desktop) (Misra et al., 2018)
7. [A quantification of the preferred ease allowance for the men's formal jacket patterns](https://consensus.app/papers/details/w:60e4699f-f339-4e0a-b95c-341260957948/?utm_source=claude_desktop) (Kim et al., 2019)
8. [Investigating Anthropometric Fidelity in SAM 3D Body](https://consensus.app/papers/details/w:44c6c429-b7bb-4b84-9919-c726fb89404b/?utm_source=claude_desktop) (Aiersilan et al., 2026)
9. [Beyond Body Mass Index: Accurate Metabolic Disease-Risk Phenotyping With 3D Smartphone Application](https://consensus.app/papers/details/w:b7ada504-29c5-4e50-a1b8-b83c4f5d092a/?utm_source=claude_desktop) (McCarthy et al., 2024)
10. [Validation of Smartphone-Based Photogrammetric 3D Body Scanning](https://consensus.app/papers/details/w:b5a074ef-ab8e-4645-86d1-a854f8eafa0f/?utm_source=claude_desktop) (Cheng et al., 2026)
11. [Leveraging Anthropometric Measurements to Improve Human Mesh Estimation and Ensure Consistent Body Shapes](https://consensus.app/papers/details/w:d18d8c87-1c1b-4065-b788-5f543e7fb290/?utm_source=claude_desktop) (Ludwig et al., 2025)
12. [Detecting Online Counterfeit-goods Seller using Connection Discovery](https://consensus.app/papers/details/w:1d109812-9f9a-4f36-9b0e-b5794df70e7e/?utm_source=claude_desktop) (Cheung et al., 2019)
13. [Calibrating machine learning approaches for probability estimation: A comprehensive comparison](https://consensus.app/papers/details/w:65719e73-923c-4beb-a8a4-c86d66aaef73/?utm_source=claude_desktop) (Ojeda et al., 2023)
14. [Agentic Purchase: A Trust-Aware Multi-Agent Framework for Autonomous E-Commerce](https://consensus.app/papers/details/w:df8f1341-a5c4-4c19-913c-95fc0a8714e8/?utm_source=claude_desktop) (Gadi et al., 2026)
15. [Learning to measure for preshipment garment sizing](https://consensus.app/papers/details/w:a7491d4d-0216-4e9f-9e58-7e1225bcfd45/?utm_source=claude_desktop) (Serrat et al., 2018)
