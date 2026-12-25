#!/bin/bash
# alles.sh [teil…]  – baut Modelle, Landschaft und Texturen neu und legt sie nach assets/modelle
# Teile: welt arm hand kajak sap ekg planet schlaeger hubschrauber koffer biber kiste hackpad rakete (ohne Angabe: alles)
set -e; cd "$(dirname "$0")"; B=${BLENDER:-blender}; Z=$(realpath ../assets/modelle); R=${ROH:-$PWD/roh}; mkdir -p "$R"
WIN="/mnt/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; [ -z "$BLENDER" ] && ! command -v blender >/dev/null && [ -x "$WIN" ] && B=$WIN
pfad() { case "$B" in *.exe) wslpath -w "$1";; *) echo "$1";; esac; }
bl() { s=$1; shift; "$B" -b --factory-startup -P "$(pfad "$PWD/$s")" -- "$@" 2>&1 | grep -E 'Error|BACKEN|GLB|FERTIG' || true; }
[ $# = 0 ] && set -- welt arm hand kajak sap ekg planet schlaeger hubschrauber koffer biber kiste hackpad rakete
modelle=()
for n in "$@"; do echo "== $n"; case $n in
  welt) for m in bauen platte karte umgebung; do bl welt.py $m "$(pfad "$R")"; done
        for s in 1 2; do export SAAT=$s WSLENV=SAAT; bl welt.py gras "$(pfad "$R")"; done; bl welt.py packen "$(pfad "$R")" "$(pfad "$Z")";;
  arm|hand) bl arm.py backen "$(pfad "$R")" $n; modelle+=($n);;
  *) bl dinge.py backen "$(pfad "$R")" $n; modelle+=($n);;
esac; done
[ ${#modelle[@]} = 0 ] || bash packen.sh "$R" "$Z" "${modelle[@]}"
for n in "${modelle[@]}"; do f=$R/${n}_griff.json; [ ! -f "$f" ] || sed -i "s|^  $n: .*|  $n: $(tr -d '" \n' < "$f"),|" ../js/griffe.js; done      # Fingerstellungen übernehmen
