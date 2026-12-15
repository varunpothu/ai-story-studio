"""Real image-to-video pipeline for the fox rhyme. No still-image fallback."""
import argparse
import json
import math
import wave
from pathlib import Path
from ai_story_studio import studio as S
from scripts import remote_studio as R
from scripts.rhyme_video import stamp

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/"projects"
SONG=BASE/"local_cinema_v1"/"nursery_rhyme"
OUT=SONG/"animated"
REMOTE=BASE/"fox_remote_v1"
AUDIO=SONG/"fox_rhyme_with_music.wav"
TIMING=SONG/"lyrics_and_timing.json"
HERO=REMOTE/"reference"/"hero.png"
ACTIONS=[
 ("reference/hero.png","The young fox breathes gently, blinks and turns its head toward the woodland path. Ferns and leaves sway softly in a light breeze. Slow stable dolly, natural animal movement."),
 ("stills/001.png","The fox notices the small golden firefly and takes two careful steps toward it, ears twitching. Firefly arcs gently above the leaf, mist drifts and grass sways. Stable low tracking camera."),
 ("stills/001.png","The fox tilts its head with curiosity and follows the glowing firefly with its eyes. The firefly circles gently near its nose, tiny wings moving; fern fronds sway. Slow lateral camera."),
 ("stills/002.png","The fox walks naturally along the mossy log, alternating paws, tail balancing. The firefly leads the way. Leaves sway in the breeze, soft moving shadows, low tracking camera."),
 ("stills/002.png","The fox stops as the firefly rejoins its glowing companions. The fox blinks, relaxes its ears and settles, tail moving gently. Several distant fireflies drift above reeds, subtle wind in foliage. Slow stable camera pullback."),
]
FPS=24

def load():
    if not AUDIO.is_file() or not TIMING.is_file():
        raise SystemExit("Generate the nursery rhyme first.")
    with wave.open(str(AUDIO),"rb") as w: duration=w.getnframes()/w.getframerate()
    data=json.loads(TIMING.read_text(encoding="utf-8"))
    bpm=float(data["bpm"]); lines=data["lines"]
    if not 65<=bpm<=104 or len(lines)!=8 or not 10<=duration<=60:
        raise SystemExit("Unexpected rhyme timeline.")
    # Five two-bar sections, each corresponding to actual musical boundaries.
    ends=[round(i*8*60/bpm*FPS) for i in range(5)]+[math.ceil(duration*FPS)]
    if any(b<=a for a,b in zip(ends,ends[1:])): raise SystemExit("Invalid timeline.")
    shots=[]
    for i,((src,prompt),a,b) in enumerate(zip(ACTIONS,ends,ends[1:]),1):
        shots.append(dict(id=i,source=src,prompt=prompt,start_frame=a,end_frame=b,seconds=(b-a)/FPS))
    return {"bpm":bpm,"duration":duration,"audio_sha":S.digest(AUDIO),"timing_sha":S.digest(TIMING),"shots":shots}

def file(i,ext): return OUT/f"shot_{i:03}.{ext}"
def get_shot(i): return load()["shots"][i-1]
def source_record(shot):
    src=REMOTE/shot["source"]
    if not HERO.is_file() or not src.is_file():
        raise SystemExit(f"Missing approved hero or scene: {src}. No substitute.")
    return {"hero_sha":S.digest(HERO),"source_sha":S.digest(src),"prompt":shot["prompt"]}
def approve_source(i):
    shot=get_shot(i)
    S.atomic_json(file(i,"input.json"),source_record(shot))
def require_source(shot):
    f=file(shot["id"],"input.json")
    if not f.is_file() or json.loads(f.read_text())!=source_record(shot):
        raise SystemExit("Review and approve the exact source image and hero first.")
def generate(i,free):
    shot=get_shot(i); require_source(shot)
    dest=file(i,"mp4")
    if dest.exists(): raise SystemExit("Clip already exists. Review it first; no overwrite or extra request.")
    from gradio_client import handle_file
    from gradio_client.exceptions import AppError
    pilot=json.loads((ROOT/"pilots"/"fox_and_firefly.json").read_text(encoding="utf-8"))
    args=[handle_file(str(REMOTE/shot["source"])),shot["prompt"]+", preserve the exact animal identity and anatomy, "+S.STYLE+", "+pilot["hero_description"],8,S.NEG,5.0,1.0,1.0,4100+i,False]
    client=R.connect("clip",free)
    print("Requesting one animated clip from the public Wan demo",flush=True)
    try: result=client.predict(*args,api_name=R.SPACES["clip"][1])
    except AppError as e: raise SystemExit(f"Remote generation stopped: {e}. No retry or paid fallback.") from None
    meta=R.save_clip(R.output_path(result),dest)
    S.atomic_json(file(i,"source.json"),{"provider":R.SPACES["clip"][0],"input":source_record(shot),"clip_sha":S.digest(dest),**meta})
    print("Review actual fox and environmental movement:",dest)
def approve_clip(i):
    shot=get_shot(i); require_source(shot)
    f=file(i,"mp4"); meta=json.loads(file(i,"source.json").read_text())
    if meta["clip_sha"]!=S.digest(f) or meta["input"]!=source_record(shot): raise SystemExit("Clip provenance changed.")
    S.atomic_json(file(i,"review.json"),{"clip_sha":S.digest(f),"source":meta,"reviewed":True})
def checked(shot):
    i=shot["id"]; require_source(shot)
    f=file(i,"mp4"); review=file(i,"review.json")
    if not f.is_file() or not review.is_file(): raise SystemExit(f"Missing reviewed animated clip {i}. No still fallback.")
    r=json.loads(review.read_text())
    if r["clip_sha"]!=S.digest(f) or r["source"]!=json.loads(file(i,"source.json").read_text()) or r["source"]["input"]!=source_record(shot): raise SystemExit(f"Review invalidated for clip {i}.")
    return f
def compose(size,captions):
    p=load()
    clips=[checked(s) for s in p["shots"]]
    w,h=(3840,2160) if size=="4k" else (1280,720)
    report=[]
    for shot,src in zip(p["shots"],clips):
        i=shot["id"]; n=shot["end_frame"]-shot["start_frame"]
        info=S.probe(src)
        v=next(x for x in info["streams"] if x["codec_type"]=="video")
        d=float(v.get("duration") or info["format"]["duration"])
        factor=shot["seconds"]/d
        if not .65<=factor<=1.6: raise SystemExit(f"Clip {i} cannot fit music without excessive retiming; regenerate or revise arrangement.")
        vf=f"setpts={factor:.9f}*PTS,fps={FPS},scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,tpad=stop_mode=clone:stop_duration=0.1,format=yuv420p"
        S.run("ffmpeg","-v","error","-y","-filter_threads","1","-i",src,"-vf",vf,"-frames:v",n,"-an","-c:v","libx264","-threads","2","-preset","fast","-crf","19",file(i,"edit.mp4"))
        report.append({"id":i,"source_resolution":[v["width"],v["height"]],"source_seconds":d,"retiming_factor":factor})
    (OUT/"concat.txt").write_text("".join(f"file 'shot_{i:03}.edit.mp4'\n" for i in range(1,6)),encoding="ascii")
    lines=json.loads(TIMING.read_text())["lines"]
    (OUT/"lyrics.srt").write_text("\n".join(f"{i}\n{stamp(float(l['start']))} --> {stamp(float(l['end']))}\n{l['line']}\n" for i,l in enumerate(lines,1)),encoding="utf-8")
    dest=OUT/f"fox_animated_{size}.mp4"; tmp=dest.with_suffix(".tmp.mp4")
    opts=["-vf","subtitles=lyrics.srt:force_style='FontName=Arial,FontSize=22,Outline=2,MarginV=24'","-c:v","libx264","-threads","2","-preset","fast","-crf","19"] if captions else ["-c:v","copy"]
    S.run("ffmpeg","-v","error","-y","-filter_threads","1","-f","concat","-safe","0","-i","concat.txt","-i",AUDIO,"-map","0:v","-map","1:a",*opts,"-c:a","aac","-b:a","192k","-movflags","+faststart",tmp,cwd=OUT)
    if abs(S.duration(tmp)-p["duration"])>.2: raise SystemExit("Duration mismatch; output not accepted.")
    tmp.replace(dest)
    S.atomic_json(OUT/f"report_{size}.json",{"output":dest.name,"resolution":[w,h],"upscale":"Lanczos display scaling, not native or neural 4K","audio_sha":p["audio_sha"],"timing_sha":p["timing_sha"],"clips":report,"captions":captions})
    print("Animated output:",dest)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["plan","inspect","approve-source","generate","approve-clip","compose"])
    p.add_argument("--shot",type=int,choices=range(1,6),default=1)
    p.add_argument("--reviewed",action="store_true")
    p.add_argument("--allow-public-demo",action="store_true")
    p.add_argument("--free-account",action="store_true")
    p.add_argument("--size",choices=["hd","4k"],default="hd")
    p.add_argument("--captions",action="store_true")
    a=p.parse_args(); OUT.mkdir(parents=True,exist_ok=True)
    if a.action=="inspect": R.connect("clip",a.free_account).view_api(); return
    if a.action=="plan":
        data=load(); S.atomic_json(OUT/"motion_plan.json",data)
        for s in data["shots"]:
            print(f"Shot {s['id']}: {s['seconds']:.2f}s | {s['source']} | {'present' if (REMOTE/s['source']).is_file() else 'MISSING'}")
    elif a.action in ("approve-source","approve-clip"):
        if not a.reviewed: p.error("Confirm actual human review with --reviewed.")
        (approve_source if a.action=="approve-source" else approve_clip)(a.shot)
    elif a.action=="generate":
        if not a.allow_public_demo: p.error("Explicit consent to public demo upload required.")
        generate(a.shot,a.free_account)
    else: compose(a.size,a.captions)

if __name__=="__main__": main()
