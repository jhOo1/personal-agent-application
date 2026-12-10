set -eu
cd "$(dirname "$0")"
python3 draw.py
for n in QAMC-Fig1 QAMC-Fig2;do
 if test -f "$n.svg";then
 inkscape "$n.svg" --export-type=pdf --export-filename="$n.pdf" &
 w=1140; if test "$n" = "QAMC-Fig2";then w=1770;fi
 inkscape "$n.svg" --export-type=png --export-width=$w --export-filename="$n.png" &
 inkscape "$n.svg" --export-text-to-path --export-plain-svg --export-filename="$n-outlined.svg" &
 fi
done
wait
