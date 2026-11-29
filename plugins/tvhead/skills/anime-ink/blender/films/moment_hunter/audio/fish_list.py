# list Fish Audio voices (filter by language) using FISH_AUDIO_API_KEY from ~/tvhead/.env
import os, json, urllib.request
env = dict(l.strip().split('=', 1) for l in open(os.path.expanduser('~/tvhead-studio/.env'), encoding='utf-8') if '=' in l and not l.startswith('#'))
KEY = env['FISH_AUDIO_API_KEY'].strip().strip('"')
seen = set()
for q in ['', 'аниме', 'anime', 'парень', 'девушка', 'демон', 'мужской']:
    u = 'https://api.fish.audio/model?page_size=40&language=ru&sort_by=score' + ('&title=' + urllib.parse.quote(q) if q else '')
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'Authorization': 'Bearer ' + KEY}), timeout=60))
    for m in r.get('items', []):
        if m['_id'] in seen: continue
        seen.add(m['_id'])
        print(m['_id'], m.get('task_count'), m.get('like_count'), '|', m['title'][:40], '|', ','.join(m.get('tags', []))[:60], '|', (m.get('description') or '')[:60].replace('\n', ' '))
