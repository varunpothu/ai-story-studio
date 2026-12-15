"""Render a beat-timed local rhyme preview; no network or model downloads."""
import argparse
import json
import math
import shutil
import subprocess
import wave
from pathlib import Path

FPS = 24
ROOT = Path(__file__).resolve().parents[1]

def run(*args, cwd=None):
    subprocess.run([str(x) for x in args], cwd=cwd, check=True)

def stamp(s):
    ms = max(0, round(s*1000))
    h, ms = divmod(ms,3600000)
    m, ms = divmod(ms,60000)
    sec, ms = divmod(ms,1000)
    return f'{h:02}:{m:02}:{sec:02},{ms:03}'

def render(root):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        raise SystemExit('Install FFmpeg and ffprobe first.')
    base=root/'projects'
    song=base/'local_cinema_v1'/'nursery_rhyme'
    audio=song/'fox_rhyme_with_music.wav'
    timing=song/'lyrics_and_timing.json'
    if not audio.is_file() or not timing.is_file():
        raise SystemExit('Run Start-NurseryRhyme.ps1 first.')
    with wave.open(str(audio),'rb') as w:
        duration=w.getnframes()/w.getframerate()
    meta=json.loads(timing.read_text(encoding='utf-8'))
    bpm=float(meta['bpm']); lines=meta['lines']
    if not 65<=bpm<=104 or len(lines)!=8 or not 10<=duration<=60:
        raise SystemExit('Unexpected rhyme timing; regenerate the nursery rhyme.')
    remote=base/'fox_remote_v1'
    ref=remote/'reference'/'hero.png'
    first=remote/'stills'/'001.png'
    second=remote/'stills'/'002.png'
    if not ref.is_file() or not first.is_file():
        raise SystemExit('Missing existing fox reference or first scene.')
    fallback=not second.is_file()
    if fallback: second=first
    out=song/'video'; out.mkdir(parents=True,exist_ok=True)
    frames=math.ceil(duration*FPS)
    boundaries=[0,round(4*60/bpm*FPS),round(20*60/bpm*FPS),round(36*60/bpm*FPS),frames]
    if any(b<=a for a,b in zip(boundaries,boundaries[1:])):
        raise SystemExit('Invalid scene timeline.')
    sources=[ref,first,second,ref]
    for i,(src,a,b) in enumerate(zip(sources,boundaries,boundaries[1:])):
        n=b-a
        zoom=f"1.02+0.10*on/{max(n-1,1)}" if i%2==0 else f"1.12-0.10*on/{max(n-1,1)}"
        vf=f"scale=1600:900:force_original_aspect_ratio=increase,crop=1600:900,zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={n}:s=1280x720:fps={FPS},setsar=1,format=yuv420p"
        print(f'Rendering section {i+1}/4',flush=True)
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-filter_threads','1','-i',src,'-vf',vf,'-frames:v',n,'-an','-c:v','libx264','-threads','2','-preset','fast','-crf','19',out/f'part{i}.mp4')
    (out/'concat.txt').write_text(''.join(f"file 'part{i}.mp4'\n" for i in range(4)),encoding='ascii')
    (out/'lyrics.srt').write_text('\n'.join(f"{i}\n{stamp(float(line['start']))} --> {stamp(float(line['end']))}\n{line['line']}\n" for i,line in enumerate(lines,1)),encoding='utf-8')
    temp=out/'fox_rhyme_preview.tmp.mp4'
    run('ffmpeg','-hide_banner','-loglevel','error','-y','-filter_threads','1','-f','concat','-safe','0','-i','concat.txt','-i',audio,'-vf',"subtitles=lyrics.srt:force_style='FontName=Arial,FontSize=22,Outline=2,MarginV=24'",'-map','0:v','-map','1:a','-c:v','libx264','-threads','2','-preset','fast','-crf','19','-c:a','aac','-b:a','192k','-movflags','+faststart',temp,cwd=out)
    dest=out/'fox_rhyme_preview.mp4'; temp.replace(dest)
    (out/'render_report.json').write_text(json.dumps({'type':'illustrated preview; camera zoom only, no generated character motion','resolution':'1280x720','fps':FPS,'audio_seconds':duration,'bpm':bpm,'missing_scene_2_reused_scene_1':fallback,'sources':[str(x) for x in sources]},indent=2),encoding='utf-8')
    print('Saved:',dest,flush=True)
    if fallback: print('Scene 2 missing: reused scene 1; this is a visual timing test.',flush=True)
    return dest

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--root',type=Path,default=ROOT)
    render(p.parse_args().root.resolve())
