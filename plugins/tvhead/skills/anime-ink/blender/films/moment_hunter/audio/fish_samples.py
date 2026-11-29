# voice auditions: each candidate reads its character's line -> ~/mh_audio/samples/*.mp3 + one numbered reel
import os, json, time, urllib.request, urllib.error, subprocess
env = dict(l.strip().split('=', 1) for l in open(os.path.expanduser('~/tvhead-studio/.env'), encoding='utf-8') if '=' in l and not l.startswith('#'))
KEY = env['FISH_AUDIO_API_KEY'].strip().strip('"')
C = {'kaito': ('Я вспомню. Дыхание пламени. Первая форма!', ['868377a7b08f4c0d9acf8c9f059571aa', '6ada82e315e648b6a30a2e2210844cbf', 'e43aaac9114549edbfbfa1e4b861ed49', '9f414bb4bdc14378854ad9320f9e6f0e']),
     'lumi': ('Чат, смотрите! Это же лучший клип за... стоп, где он?', ['0786b17418a146dfa037e87e5f112953', '09f3f59b50254dc29f419fde998fd474', 'd567e990d9ad433892ed15ecfd70ce54', 'e5d3af1e493a49249de46678162c5c55']),
     'oboro': ('Иди за ним сквозь экран. Только не моргай.', ['bf36604cb53d41e19a8bec710d0af12e', '563736b1eb904cb29572f5eb5d9c46d2', 'eb8f01ad512e4f1d9d3e0b524174ee8b']),
     'demon': ('Никто не вспомнит. Никто.', ['cc1b79b1108f4ed3b8aac118ba6ebd07', '2270bb203a424d1881678ba5e4b82b54', 'b4b3cd5e89cc4fb682301b43e627d5ef'])}
out = os.path.expanduser('~/mh_audio/samples'); os.makedirs(out, exist_ok=True)
lst = []
for ch, (t, vs) in C.items():
    for i, v in enumerate(vs, 1):
        p = f'{out}/{ch}_{i}_{v[:6]}.mp3'
        for _ in range(4):
            req = urllib.request.Request('https://api.fish.audio/v1/tts', method='POST', data=json.dumps(dict(text=t, reference_id=v, format='mp3')).encode('utf-8'),
                                         headers={'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json', 'model': 's2.1-pro-free'})
            try: open(p, 'wb').write(urllib.request.urlopen(req, timeout=180).read()); break
            except urllib.error.HTTPError as e: print(ch, i, e.code, e.read()[:120]); time.sleep(6)
        lst.append(p); print(ch, i, v, flush=True)
