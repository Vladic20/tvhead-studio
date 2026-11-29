# Mix voice + SFX + music for moment_hunter (expects ~/tvhead-audio from audio/fetch_audio.sh and ~/mh_audio/vo_fish from fish_vo.py) -> mix.wav, -14 LUFS
import subprocess, glob, os
A = os.path.expanduser('~/tvhead-audio/'); V = os.path.expanduser(os.environ.get('MH_VO', '~/mh_audio/vo_fish/')); DUR = 41.5
def f(p): return glob.glob(A + p)[0]
ins, chains, buses = [], [], {'vo': [], 'sfx': []}; NI = [0]
def add(path, t, vol=1., fx='', bus='sfx', loop=False, dur=None):
    i = NI[0]; NI[0] += 1; ins.extend((['-stream_loop', '-1'] if loop else []) + ['-i', path])
    tr = f'atrim=0:{dur},' if dur else ''
    chains.append(f'[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,{tr}{fx}{"," if fx else ""}volume={vol},adelay={int(t*1000)}:all=1[a{i}]')
    buses[bus].append(f'[a{i}]')
# voice
add(V + '01_kaito.mp3', .3, 1.6, bus='vo'); add(V + '02_lumi.mp3', 3.15, 1.5, bus='vo'); add(V + '03_kaito.mp3', 8.2, 1.6, bus='vo')
add(V + '04_oboro.mp3', 10.95, 1.7, 'atempo=1.1,highpass=f=280,lowpass=f=3600,aecho=0.6:0.4:18:0.25', bus='vo')
add(V + '06_demon.mp3', 20.3, 2.0, 'aresample=48000,asetrate=43200,aresample=48000,atempo=1.1,aecho=0.8:0.6:60|120:0.35|0.2', bus='vo')
add(V + '07_kaito.mp3', 24.1, 1.7, bus='vo'); add(V + '09_lumi.mp3', 33.0, 1.5, bus='vo')
add(V + '10_kaito.mp3', 36.8, 1.6, bus='vo')
# beds
add(f('sfx/rain/*0522*'), 1.8, .35, 'afade=t=out:st=1.0:d=0.3', loop=True, dur=1.3)
add(f('sfx/rain/*0522*'), 19.0, .35, 'afade=t=in:d=0.3,afade=t=out:st=21.5:d=1', loop=True, dur=22.5)
add(f('sfx/city/*0233*'), 19.0, .25, 'afade=t=in:d=0.5,afade=t=out:st=21.5:d=1', loop=True, dur=22.5)
add(f('sfx/fire/*0387*'), 25.4, .5, 'afade=t=in:d=0.5,afade=t=out:st=4.5:d=0.6', dur=5.1)
# hits
for t, p, v in [(5.0, 'glitch/*0007*', .5), (5.4, 'glitch/*0057*', .45), (11.4, 'riser/*0183*', .7), (12.0, 'whoosh/*0064*', .8),
                (13.0, 'glitch/*0056*', .5), (14.3, 'whoosh/*0064*', .9), (15.55, 'sword/*0016*', 1.), (15.7, 'sword/*0013*', .9),
                (15.7, 'impact/*0009*', .9), (16.75, 'sword/*0105*', 1.), (17.9, 'sword/*0066*', .9), (18.3, 'sword/*0067*', .9),
                (19.05, 'impact/*0002*', 1.), (20.0, 'riser/*0045*', .8), (22.0, 'glitch/*0079*', .55), (25.4, 'riser/*0062*', .7),
                (27.0, 'whoosh/*0064*', .9), (30.5, 'impact/*0009*', 1.), (30.5, 'sword/*0013*', 1.), (31.0, 'explosion/*0379*', 1.),
                (33.0, 'glitch/*0058*', .4), (33.1, 'riser/*0178*', .5)]:
    add(f('sfx/' + p), t, v)
add(f('sfx/sword/*0046*'), 28.4, 1., 'asetrate=24000,aresample=48000')   # slow-motion swing (half speed)
# music: Cyber March from 16 s (loud section lands on the fight at 12 s); silence before the final impact
mi = NI[0]; ins += ['-ss', '16', '-i', f('music/electronic_cyber/*0046__cybermarch_0.mp3')]
vol = "if(lt(t,12),0.5,if(lt(t,30),0.75,if(lt(t,30.5),0.02,if(lt(t,33),1.0,0.55))))"
chains.append(f'[{mi}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{DUR},volume=\'{vol}\':eval=frame,afade=t=in:d=0.4,afade=t=out:st={DUR-3}:d=3[mus]')
n = len(buses['vo']); chains.append(''.join(buses['vo']) + f'amix=inputs={n}:normalize=0,apad=whole_dur={DUR},asplit[vo][vosc]')
chains.append('[mus][vosc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[musd]')
n = len(buses['sfx']); chains.append(''.join(buses['sfx']) + f'amix=inputs={n}:normalize=0[sfx]')
chains.append(f'[vo][musd][sfx]amix=inputs=3:normalize=0,atrim=0:{DUR},loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]')
cmd = ['ffmpeg', '-y', '-v', 'error'] + ins + ['-filter_complex', ';'.join(chains), '-map', '[out]', '-ac', '2', '-ar', '48000', 'mix.wav']
subprocess.run(cmd, check=True)
