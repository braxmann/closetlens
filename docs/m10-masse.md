# M10 · Vom Maßband zum T-Shirt

Das Referenzmuster verwendet das mitgelieferte T-Shirt und den Körper `mean_all`. Die JSON-Datei enthält acht Schnittteile und 16 Nahtverbindungen. Für den zweiten Lauf bleibt das Design gleich. Die persönlichen Werte kommen lokal unter `data/m10/meine-masse.yaml` in den Abschnitt `body`. Die 25 Schlüssel entsprechen der Vorlage `f_smpl_average_A40.yaml`. Strecken und Umfänge werden in Zentimetern eingetragen, die letzten drei Winkel in Grad. [Maßdefinitionen der Autoren](https://github.com/maria-korosteleva/GarmentCode/blob/d449629979028123a5c4dc9e732a2ec19b7fce31/docs/Body%20Measurements%20GarmentCode.pdf)

| Schlüssel | Was du misst |
|---|---|
| `waist` | Taillenumfang etwa auf halber Höhe zwischen Rippen und Hüftknochen. |
| `bust` | Brustumfang waagerecht über die am weitesten vorstehenden Brustpunkte. |
| `underbust` | Umfang waagerecht unmittelbar unter der Brust. |
| `hips` | Hüftumfang waagerecht über die am weitesten vorstehenden Gesäßpunkte. |
| `leg_circ` | Umfang eines Oberschenkels an seiner stärksten Stelle. |
| `wrist` | Handgelenkumfang an der schmalsten Stelle am Handansatz. |
| `waist_back_width` | Hinterer Anteil des Taillenumfangs. Von der linken seitlichen Körpermitte über den Rücken bis zur rechten messen. |
| `back_width` | Gleicher Weg über den Rücken auf Höhe des Brustumfangs. |
| `hip_back_width` | Gleicher Weg über das Gesäß auf Höhe des Hüftumfangs. |
| `neck_w` | Breite des Halsansatzes von hinten zwischen den seitlichen Ansatzpunkten. |
| `waist_line` | Vom Nackenansatz am Rücken entlang bis zur Taille. |
| `waist_over_bust_line` | Am seitlichen Halsansatz beginnen und das Band vorn über den Brustpunkt bis zur Taille führen. |
| `bust_line` | Auf diesem vorderen Messweg von Schulterhöhe bis zum Brustpunkt. |
| `arm_length` | Von der Schulter entlang des Arms bis zum Handgelenk. |
| `height` | Senkrecht vom Boden bis zum Scheitel. |
| `head_l` | Gerade Strecke vom Nackenansatz bis zum Scheitel. |
| `shoulder_w` | Abstand zwischen den äußeren Enden der beiden Schlüsselbeine. |
| `armscye_depth` | Am Rücken von der Schulter bis auf Höhe der Achselunterkante. |
| `bust_points` | Abstand zwischen linkem und rechtem Brustpunkt. |
| `hips_line` | Senkrechter Höhenunterschied zwischen Taillen- und Hüftumfangslinie. |
| `bum_points` | Abstand zwischen den beiden am weitesten vorstehenden Gesäßpunkten. |
| `crotch_hip_diff` | Senkrechter Höhenunterschied zwischen Hüftumfangslinie und tiefstem Schrittpunkt. |
| `hip_inclination` | Seitlichen Verlauf von der Taille zur Hüfte von vorn betrachten. Winkel zur Senkrechten bestimmen. |
| `shoulder_incl` | Von vorn den Winkel der Linie vom Halsansatz zum äußeren Schlüsselbeinende gegen die Waagerechte bestimmen. |
| `arm_pose_angle` | Armstellung des Zielkörpers angeben. Der Winkel beschreibt die beidseits gleiche Pose für die Ärmelausrichtung. |

Das PDF beschreibt zusätzlich `vert_bust_line`, den senkrechten Abstand vom Nackenansatz zur Brustumfangslinie. Die SMPL-Beispieldatei lässt diesen optionalen Schlüssel aus.

## Referenzlauf auf dem Mac

Getestet mit Python 3.12, pygarment 2.0.2 und dem Original-Repository auf Stand `d449629`. Das PyPI-Paket installiert die Abhängigkeiten. Das Beispiel lädt die Python-Module und Designvorlagen aus dem Checkout. Auf diesem Mac findet CairoSVG die Homebrew-Bibliothek über den unten gesetzten Suchpfad. [GarmentCode-Beispiel](https://github.com/maria-korosteleva/GarmentCode/blob/d449629979028123a5c4dc9e732a2ec19b7fce31/test_garmentcode.py)

Einrichtung auf einem frischen Checkout, aus dem ClosetLens-Projektordner:

```bash
python3.12 -m venv data/m10-venv
data/m10-venv/bin/python -m pip install pygarment==2.0.2
git clone https://github.com/maria-korosteleva/GarmentCode.git data/m10/GarmentCode
git -C data/m10/GarmentCode checkout d449629979028123a5c4dc9e732a2ec19b7fce31
cp data/m10/GarmentCode/system.template.json data/m10/GarmentCode/system.json
```

Der Referenzlauf ist aus dem Upstream-Ordner wiederholbar. SVG, PNG, Druck-PDF und Nahtdefinitionen liegen anschließend unter `Logs/t-shirt__*`.

```bash
cd data/m10/GarmentCode
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib ../../m10-venv/bin/python test_garmentcode.py
```

## Drei Fragen zum Paper vor dem eigenen Schnitt

1. Welche Information braucht eine Naht zusätzlich zu den zweidimensionalen Umrissen zweier Schnittteile?
2. Du möchtest bei gleichen Körpermaßen längere Ärmel. Welchen Parametersatz würdest du ändern, und welcher bleibt gleich?
3. Du vergrößerst bei gleichem T-Shirt-Design den Brustumfang. Welche Schnittkanten würdest du bei beiden Ausgaben vergleichen, um die Anpassung zu prüfen?

[GarmentCode-Paper und Abbildungen](https://igl.ethz.ch/projects/garmentcode/)
