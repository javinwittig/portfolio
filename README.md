# Portfolio v2

Persönliche Website von Javin Wittig. Im Nebelmoor liegt eine riesige, halb versunkene Rakete, und es regnet langsam Sachen aus meinem Lebenslauf. Vom unteren Bildschirmrand greift ein Roboterarm ins Bild und folgt der Maus. Ein Klick auf einen Gegenstand, und der Arm fängt ihn auf und zeigt ihn. Seine Fugen glühen, der Regen bleibt so lange in der Luft hängen, daneben steht die Geschichte dazu.

- **Maus bewegen:** der Arm folgt, die Sachen in der Nähe werden aufgewirbelt
- **Klicken:** auffangen und lesen
- **Gedrückt halten:** tragen und werfen
- **M:** Ton an oder aus
- **Esc:** loslassen

Auf dem Handy geht dasselbe mit dem Finger. Ohne 3D lassen sich die Texte über die Liste unten im Bild öffnen. Darunter stehen Praktika und Wettbewerbe.

## Lokal starten

    python3 -m http.server 8000

Dann <http://localhost:8000> öffnen. Ein Doppelklick auf `index.html` reicht nicht, weil Browser 3D-Dateien nicht direkt von der Festplatte laden.

## Veröffentlichen

Die Seite läuft über GitHub Pages auf <https://javin.dev>. Jeder Push auf `main` geht nach ein bis zwei Minuten online. Die Datei `CNAME` hält die Domain fest und darf nicht gelöscht werden.

Cloudflare merkt sich CSS, Skripte und Modelle vier Stunden lang. Nach einer Änderung deshalb in `index.html` alle `?v=2` um eins hochzählen.

## Was steht wo

| Datei | Inhalt |
| --- | --- |
| `index.html` | Menü und Lebenslauf, jeweils in einem Block `de` und `en` |
| `js/texte.js` | Texte zu den Gegenständen, deutsch und englisch |
| `js/welt.js` | Szene, Regen, Kamera, Ablauf beim Greifen |
| `js/moor.js` | Landschaft: Tiefe, Wasser, Spiegelung, Nebel, Gras |
| `js/arm.js` | Gelenke des Arms, Handhaltungen, Glut |
| `js/griffe.js` | Fingerstellungen je Gegenstand, von Blender berechnet |
| `js/bild.js` | Weiche Schatten, Glühen, Tiefenunschärfe, Korn |
| `js/ton.js` | Geräusche, alle im Browser erzeugt |
| `blender/` | 3D-Quellen: Modelle, Materialien, Bake-Skripte |

Es gibt keinen Build-Schritt. Die Seite läuft so, wie sie hier liegt.

## Modelle neu bauen

    blender/alles.sh               # alles
    blender/alles.sh kajak sap     # nur einzelne Teile
    blender/alles.sh welt          # nur die Landschaft

Das Skript braucht Blender 5.2 und Node (für `gltfpack`, das die Modelle verkleinert). Liegt Blender nicht im Pfad, hilft `BLENDER=/pfad/zu/blender blender/alles.sh`.

## Nach dem Wettbewerb

Zum Jugend-forscht-Projekt steht in diesem Repo nur, dass ich mitmache. Zum Enthüllen in `js/texte.js` die beiden Einträge `kiste` und in `index.html` die beiden Absätze unter „Jugend forscht“ ersetzen.

## Lizenzen und Marken

three.js (MIT), meshoptimizer (MIT) und die Schrift Hubot Sans (SIL Open Font License, hier unter dem Namen „Greifer“). Die Lizenztexte liegen neben den Dateien. Das SAP-Logo ist eine Marke der SAP SE, das GitHub-Logo eine Marke von GitHub.
