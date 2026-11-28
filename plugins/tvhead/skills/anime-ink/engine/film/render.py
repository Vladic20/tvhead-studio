"""render: python film/render.py [--stills f1,f2,...] [--sheet] [--range a b] [--jobs 6] [--out out/legend.mp4]"""
import sys, os, argparse, subprocess, multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, cv2


FILM = os.environ.get('FILM', 'legend')


def _init():
    global legend, to8
    import importlib; legend = importlib.import_module('film.' + FILM)
    from ak.finish import to8


def _one(f):
    return f, to8(legend.frame(f), f)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--stills'); ap.add_argument('--sheet', action='store_true'); ap.add_argument('--range', nargs=2, type=int)
    ap.add_argument('--jobs', type=int, default=6); ap.add_argument('--out', default='out/legend.mp4'); a = ap.parse_args()
    _init(); W, H, T = 1080, 1920, legend.TOTAL
    if a.stills or a.sheet:
        fs = [int(v) for v in a.stills.split(',')] if a.stills else getattr(legend, 'SHEET', None) or [s + d // 2 for s, d in zip(legend.START, legend.DUR)]
        with mp.get_context('spawn').Pool(min(a.jobs, len(fs)), _init) as p: res = dict(p.map(_one, fs))
        ims = [cv2.resize(res[f][..., ::-1], (360, 640), interpolation=cv2.INTER_AREA) for f in fs]
        while len(ims) % 4: ims.append(np.zeros_like(ims[0]))
        sheet = np.vstack([np.hstack(ims[i:i + 4]) for i in range(0, len(ims), 4)]); cv2.imwrite('out/sheet.jpg', sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
        for f in fs: cv2.imwrite('out/still_%04d.jpg' % f, res[f][..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        print('sheet', fs); sys.exit()
    r = a.range or (0, T)
    ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', '24', '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.out], stdin=subprocess.PIPE)
    with mp.get_context('spawn').Pool(a.jobs, _init) as p:
        for f, im in p.imap(_one, range(*r), chunksize=2):
            ff.stdin.write(im.tobytes())
            if f % 48 == 0: print('frame', f, flush=True)
    ff.stdin.close(); ff.wait(); print('done', a.out)
