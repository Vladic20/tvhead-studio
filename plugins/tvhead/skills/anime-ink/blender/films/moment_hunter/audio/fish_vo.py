import sys
# Fish Audio free TTS (s2.1-pro-free) for moment_hunter lines; key from ~/tvhead-studio/.env
import os, json, time, urllib.request, urllib.error, subprocess
env = dict(l.strip().split('=', 1) for l in open(os.path.expanduser('~/tvhead-studio/.env'), encoding='utf-8') if '=' in l and not l.startswith('#'))
KEY = env['FISH_AUDIO_API_KEY'].strip().strip('"')
K, L, O, D = '6ada82e315e648b6a30a2e2210844cbf', '09f3f59b50254dc29f419fde998fd474', 'bf36604cb53d41e19a8bec710d0af12e', '2270bb203a424d1881678ba5e4b82b54'
LINES = [('01_kaito', K, 'Каждый забытый момент кто-то съедает.'), ('02_lumi', L, 'Чат, смотрите! Это же лучший клип за... стоп, где он?'),
         ('03_kaito', K, 'Забвение. Он снова голоден.'), ('04_oboro', O, 'Иди за ним сквозь экран. Только не моргай.'),
         ('06_demon', D, 'Никто не вспомнит. Никто.'), ('07_kaito', K, 'Я вспомню. Дыхание пламени. Первая форма!'),
         ('09_lumi', L, 'Он... вернулся! Чат, вы видели?!'), ('10_kaito', K, 'Моменты живут, пока их помнят. Подпишись, чтобы не забыть.')]
out = os.path.expanduser('~/mh_audio/vo_fish'); os.makedirs(out, exist_ok=True)
for n, v, t in LINES:
    if len(sys.argv) > 1 and n not in sys.argv[1:]: continue
    p = f'{out}/{n}.mp3'
    for i in range(4):
        req = urllib.request.Request('https://api.fish.audio/v1/tts', method='POST', data=json.dumps(dict(text=t, reference_id=v, format='mp3')).encode('utf-8'),
                                     headers={'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json', 'model': 's2.1-pro-free'})
        try:
            open(p, 'wb').write(urllib.request.urlopen(req, timeout=180).read()); break
        except urllib.error.HTTPError as e:
            print(n, e.code, e.read()[:150]); time.sleep(6)
    d = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip()
    print(n, d, flush=True)
