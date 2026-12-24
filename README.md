# Portfolio von Javin Wittig

Eine Werkbank in 3D. Die Maus ist die Lampe, die Buchstaben kippeln, das Planetenmodell lässt sich drehen, und unter dem Tuch liegt etwas Geheimes.

## Lokal starten

    python3 -m http.server 8000

Dann <http://localhost:8000> öffnen. Ein Doppelklick auf `index.html` zeigt nur das Standbild, weil Browser 3D-Dateien nicht direkt von der Festplatte laden.

## Veröffentlichen

Die Seite läuft über GitHub Pages auf <https://javin.dev>. Es gibt keinen Build-Schritt: Jeder Push auf `main` geht nach ein bis zwei Minuten online. Die Datei `CNAME` hält die Domain fest und darf nicht gelöscht werden.

## Was steht wo

| Datei | Inhalt |
| --- | --- |
| `index.html` | Deutsche Texte |
| `js/texte.js` | Englische Texte, Antworten beim Tuch, Werte der zehn Planeten |
| `js/werkstatt.js` | Lampe, Kamera, Buchstaben, Planetenmodell |
| `js/tuch.js` | Stoffsimulation |
| `js/bild.js` | Weiche Schatten, Tiefenunschärfe, Korn |
| `blender/` | 3D-Quellen: Szene, Materialien, Bake-Skripte |

`blender/werkstatt.blend` lässt sich direkt in Blender 5.2 öffnen. `blender/alles.sh` baut Szene und Texturen neu, `blender/alles.sh name geo` nur einzelne Gruppen.

## Nach dem Wettbewerb

Unter dem Tuch ist nichts modelliert, und das Projekt kommt in keiner Datei vor. Zum Enthüllen im Abschnitt `id="geheim"` in `index.html` die Texte ersetzen, ebenso die Einträge mit `g…` in `js/texte.js`.

## Lizenzen

three.js (MIT), Schriften Dela Gothic One und Archivo (SIL Open Font License). Die Lizenztexte liegen neben den Dateien.
