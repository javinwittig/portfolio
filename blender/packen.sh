#!/bin/bash
# packen.sh <roh-ordner> <zielordner> [name…]  – Modelle mit gltfpack verkleinern, je eine volle und eine einfache Fassung
R=$(realpath "$1"); Z=$(realpath "$2"); shift 2; P=${GLTFPACK:-npx -y gltfpack}
[ $# = 0 ] && set -- $(cd "$R" && ls *.glb | sed 's/\.glb$//')
cd "$R"; for n in "$@"; do
  $P -i $n.glb -o $n.p.glb -cc -kn -kv -vtf -vp 15 -vn 10 -vc 8 || exit 1
  case $n in arm|hand) k="-si 0.45 -se 0.004";; biber) k="-si 0.3 -se 0.03 -sa";; *) k="-si 0.3 -se 0.008";; esac
  $P -i $n.glb -o $n.k.glb -cc -kn -kv -vtf -vp 14 -vn 8 -vc 8 $k || exit 1
  mv $n.p.glb "$Z/$n.glb"; mv $n.k.glb "$Z/${n}_klein.glb"; for x in a n o; do [ -f ${n}_$x.webp ] && cp ${n}_$x.webp "$Z/"; done
done
