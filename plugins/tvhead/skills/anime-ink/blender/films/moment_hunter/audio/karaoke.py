"""Word-synced anime subtitles: faster-whisper word timings of each voice clip -> subs.ass.
Words pop in one by one (scale bounce), the spoken word is gold, max ~3 words per line, inside the safe area.
    python karaoke.py <vo_dir> <cues.json> <out.ass>   (cues: [[file, start_s, tempo, speaker], ...])"""
import sys, json, os
from faster_whisper import WhisperModel
vo, cues, out = sys.argv[1], json.load(open(sys.argv[2], encoding='utf-8')), sys.argv[3]
COL = dict(kaito='&H003AB0FF', lumi='&H00D07AFF', oboro='&H00D0F03A', demon='&H003A3AFF')
m = WhisperModel('small', device='cpu', compute_type='int8')
def t(s): h = int(s // 3600); s -= h * 3600; mm = int(s // 60); s -= mm * 60; return f'{h}:{mm:02d}:{s:05.2f}'
ev = []
for f, st, tempo, who, *txt in cues:
    segs, _ = m.transcribe(os.path.join(vo, f), language='ru', word_timestamps=True)
    words = [(st + w.start / tempo, st + w.end / tempo, w.word.strip()) for s in segs for w in s.words if w.word.strip()]
    ww = []
    for w in [w for w in words if any(ch.isalnum() for ch in w[2])]:
        if ww and w[2][:1] in '-—': ww[-1] = (ww[-1][0], w[1], ww[-1][2] + w[2])
        else: ww.append(w)
    words = ww
    ref = txt[0].split() if txt else []
    if len(ref) == len(words): words = [(a, b, r) for (a, b, _), r in zip(words, ref)]  # script spelling, whisper timing
    else: print('word count mismatch', f, len(ref), len(words))
    groups, g = [], []
    for w in words:
        g.append(w)
        if len(g) >= 3 or w[2][-1:] in '.,!?…': groups.append(g); g = []
    if g: groups.append(g)
    for gi, g in enumerate(groups):
        g0 = g[0][0]; g1 = (groups[gi + 1][0][0] - .02) if gi + 1 < len(groups) else g[-1][1] + .35
        # one event per spoken word: words already said white, current word gold and popped, later words hidden
        for wi, (a, b, w) in enumerate(g):
            a2 = g0 if wi == 0 else a; b2 = g[wi + 1][0] if wi + 1 < len(g) else g1
            txt = []
            for wj, (_, _, x) in enumerate(g):
                if wj < wi: txt.append('{\\c&H00FFFFFF&}' + x)
                elif wj == wi: txt.append('{\\c%s&\\fscx112\\fscy112\\t(0,90,\\fscx100\\fscy100)}%s{\\fscx100\\fscy100}' % (COL[who], x))
                else: txt.append('{\\alpha&HFF&}' + x + '{\\alpha&H00&}')
            ev.append(f'Dialogue: 0,{t(a2)},{t(b2)},Main,,0,0,0,,' + ' '.join(txt))
H = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Arial Black,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,7,3,2,90,90,720,204

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(out, 'w', encoding='utf-8').write(H + '\n'.join(ev) + '\n'); print(len(ev), 'events')
