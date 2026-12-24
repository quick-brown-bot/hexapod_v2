#!/usr/bin/env bash
# Render the film: frames (3 shots at a time; finished frames are kept), sound, edit. Usage: ./film.sh [width] [spp]
set -euo pipefail
cd "$(dirname "$0")"
W=${1:-1920} SPP=${2:-100} OUT=cache/film
mkdir -p $OUT
export W SPP
printf '%s\n' s6 s1 s3 s5 s4 s2 | xargs -P3 -I{} bash -c 'uv run -q film.py {} $W $SPP --keep > cache/{}.log 2>&1 || { tail -n 3 cache/{}.log; exit 1; }; tail -n 1 cache/{}.log'
uv run -q soundtrack.py
H=$(ffprobe -v error -show_entries stream=height -of csv=p=0 $OUT/s1/0000.png)
FONT=$(fc-match -f '%{file}' 'Lato:light')
IN=() F= C=
i=0
for s in s1 s2 s3 s4 s5 s6; do
  IN+=(-framerate 24 -i "$OUT/$s/%04d.png"); X=
  [ $s = s1 ] && X=",fade=in:0:36"
  [ $s = s6 ] && X=",fade=out:144:36"
  F+="[$i:v]format=gbrp$X,format=yuv444p,setsar=1[v$i];"; C+="[v$i]"; i=$((i+1))
done
TXT="drawtext=fontfile=$FONT:fontcolor=0xe8d9c0:x=(w-tw)/2"
F+="color=black:s=${W}x$H:r=24:d=1,format=yuv444p,setsar=1[a];color=black:s=${W}x$H:r=24:d=4.2,format=yuv444p,setsar=1,$TXT:text='K I E Ł E K':fontsize=h/13:y=(h-th)/2,fade=in:6:24,fade=out:76:24[z];"
F+="[a]${C}[z]concat=n=8:v=1[v]"
ffmpeg -v error -y "${IN[@]}" -i $OUT/sound.wav -filter_complex "$F" -map '[v]' -map 6:a -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 224k -movflags +faststart kielek.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,duration -show_entries format=size -of default=nw=1 kielek.mp4
