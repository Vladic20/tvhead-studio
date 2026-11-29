g(){ for i in 1 2 3 4; do timeout 60 python3 -m edge_tts -v "$1" --rate="$2" --pitch="$3" -t "$4" --write-media "$5" >/dev/null 2>&1; [ -s "$5" ] && break; sleep 3; done; printf "%s %s\n" "$5" "$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$5" 2>/dev/null)"; }
M=en-US-AndrewMultilingualNeural; F=en-US-AvaMultilingualNeural; B=en-US-BrianMultilingualNeural
g $M -5% -6Hz "Каждый забытый момент кто-то съедает." 01_kaito.mp3
g $F +10% +8Hz "Чат, смотрите! Это же лучший клип за... стоп, где он?" 02_lumi.mp3
g $M -8% -8Hz "Забвение. Он снова голоден." 03_kaito.mp3
g $B -12% -14Hz "Иди за ним сквозь экран. Только не моргай." 04_oboro.mp3
g $B -20% -25Hz "Никто не вспомнит. Никто." 06_demon.mp3
g $M +0% -4Hz "Я вспомню. Дыхание пламени. Первая форма!" 07_kaito.mp3
g $F +8% +10Hz "Он... вернулся! Чат, вы видели?!" 09_lumi.mp3
g $M -5% -6Hz "Моменты живут, пока их помнят. Подпишись, чтобы не забыть." 10_kaito.mp3
