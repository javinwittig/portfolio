#!/usr/bin/env bash
# Baut Szene, Texturen und Geometrie neu (WSL + Blender unter Windows). Dauert ein paar Minuten.
set -e
cd "$(dirname "$0")"
export B="${BLENDER:-/mnt/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}" D="$(wslpath -w "$PWD")" A="$(wslpath -w "$PWD/../assets/szene")" LOG="${LOG:-$(mktemp -d)}"
[ -f tuch.npz ] || "$B" -b --factory-startup -P "$D\\tuch.py" -- "$D\\tuch.npz" 0.6 90 > "$LOG/tuch.txt" 2>&1
"$B" -b --factory-startup -P "$D\\szene.py" -- "$D\\tuch.npz" "$D\\werkstatt.blend" > "$LOG/szene.txt" 2>&1
"$B" -b "$D\\werkstatt.blend" -P "$D\\backen.py" -- uv x > "$LOG/uv.txt" 2>&1
bk(){ s=$(date +%s); "$B" -b "$D\\werkstatt.blend" -P "$D\\backen.py" -- "$1" "$A" > "$LOG/$1.txt" 2>&1; grep -E 'Error|line |FERTIG' "$LOG/$1.txt" | tr '\n' ' '; echo "$(( $(date +%s)-s ))s"; }; export -f bk
printf '%s\n' ${@:-wand klein name regal modell tisch_l tisch_r tuch matte planeten lampe env geo} | xargs -P 6 -I{} bash -c 'bk {}'
