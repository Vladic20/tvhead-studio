# Fish Audio free TTS (s2.1-pro-free) for moment_hunter lines; key from ~/tvhead-studio/.env
import os, json, time, urllib.request, urllib.error, subprocess
env = dict(l.strip().split('=', 1) for l in open(os.path.expanduser('~/tvhead-studio/.env'), encoding='utf-8') if '=' in l and not l.startswith('#'))
KEY = env['FISH_AUDIO_API_KEY'].strip().strip('"')
K, L, O, D = '868377a7b08f4c0d9acf8c9f059571aa', '0786b17418a146dfa037e87e5f112953', 'bf36604cb53d41e19a8bec710d0af12e', 'cc1b79b1108f4ed3b8aac118ba6ebd07'
LINES = [('01_kaito', K, 'Каждый забытый момент кто-то съедает.'), ('02_lumi', L, 'Чат, смотрите! Это же лучший клип за... стоп, где он?'),
         ('03_kaito', K, 'Забвение. Он снова голоден.'), ('04_oboro', O, 'Иди за ним сквозь экран. Только не моргай.'),
         ('06_demon', D, 'Никто не вспомнит. Никто.'), ('07_kaito', K, 'Я вспомню. Дыхание пламени. Первая форма!'),
         ('09_lumi', L, 'Он... вернулся! Чат, вы видели?!'), ('10_kaito', K, 'Моменты живут, пока их помнят. Подпишись, чтобы не забыть.')]
out = os.path.expanduser('~/mh_audio/vo_fish'); os.makedirs(out, exist_ok=True)
for n, v, t in LINES:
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
