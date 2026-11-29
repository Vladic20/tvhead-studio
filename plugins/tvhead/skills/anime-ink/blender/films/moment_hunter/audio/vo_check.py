"""re-roll one Fish line until whisper hears the key word:  python vo_check.py 10_kaito подпиш"""
import sys, os, subprocess
from faster_whisper import WhisperModel
name, key = sys.argv[1], sys.argv[2].lower()
p = os.path.expanduser(f'~/mh_audio/vo_fish/{name}.mp3'); m = WhisperModel('small', device='cpu', compute_type='int8')
for i in range(6):
    if os.path.exists(p): os.remove(p)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fish_vo.py'), name], check=True)
    txt = ' '.join(s.text for s in m.transcribe(p, language='ru')[0])
    print(i, txt)
    if key in txt.lower(): print('OK'); break
