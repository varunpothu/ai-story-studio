"""Isolated offline-first pilot; preserves all earlier production files."""
import argparse
import json
import math
import os
import shutil
import subprocess
import urllib.request
import wave
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "projects" / "local_cinema_v1"
MODELS = OUT / "models"
PILOT = ROOT / "pilots" / "fox_and_firefly.json"
HF_MODEL = "off-grid-ai/juggernaut-xl-v9-GGUF"
VOICE_BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
MODEL_TAG = "qwen3:4b"

def guard(ram, disk=10):
    import psutil
    available = psutil.virtual_memory().available / 2**30
    print(f"Available RAM: {available:.2f} GiB", flush=True)
    if available < ram or shutil.disk_usage(ROOT).free < disk * 2**30:
        raise SystemExit(f"Safety stop: need {ram} GiB available RAM and {disk} GiB free disk.")

def download(url, path):
    if path.is_file():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    print("Downloading", path.name, flush=True)
    with urllib.request.urlopen(url, timeout=90) as response, tmp.open("wb") as f:
        shutil.copyfileobj(response, f)
    tmp.replace(path)
    return path

def run(*args):
    subprocess.run([str(x) for x in args], check=True)

def plan():
    return json.loads(PILOT.read_text(encoding="utf-8"))

def images(exe, shot):
    guard(8)
    if not exe.is_file():
        raise SystemExit("Download the official Windows CPU build of stable-diffusion.cpp and supply its sd-cli.exe path.")
    from huggingface_hub import HfApi, hf_hub_download
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    files = HfApi().list_repo_files(HF_MODEL, token=False)
    candidates = [x for x in files if x.endswith(".gguf") and "Q4_K" in x]
    if not candidates:
        raise SystemExit("Verified Q4 checkpoint no longer listed; no automatic larger download.")
    filename = sorted(candidates, key=lambda x: ("Q4_K_S" not in x, x))[0]
    model = hf_hub_download(HF_MODEL, filename, local_dir=MODELS / "juggernaut", token=False)
    guard(8)
    p = plan()
    dest = OUT / f"shot_{shot:03}.png"
    if dest.exists():
        print("Existing:", dest)
        return
    temp = dest.with_suffix(".tmp.png")
    prompt = "Photorealistic wildlife cinema, natural anatomy, detailed fur, film lighting. " + p["hero_description"] + ". " + p["shots"][shot-1]["image_prompt"]
    run(exe, "-m", model, "-p", prompt, "-n", "cartoon, illustration, CGI, distorted anatomy, extra limbs, blurry", "-W", "768", "-H", "512", "--steps", "20", "--cfg-scale", "6", "--seed", "177", "-t", "4", "-o", temp)
    from PIL import Image
    with Image.open(temp) as im:
        im.verify()
    temp.replace(dest)
    print("Saved:", dest)

def voice():
    guard(2, 2)
    from kokoro_onnx import Kokoro
    import soundfile as sf
    model = download(VOICE_BASE+"kokoro-v1.0.onnx", MODELS/"kokoro-v1.0.onnx")
    voices = download(VOICE_BASE+"voices-v1.0.bin", MODELS/"voices-v1.0.bin")
    k = Kokoro(str(model), str(voices))
    for shot in plan()["shots"]:
        dest = OUT / f"voice_{shot['id']:03}.wav"
        if dest.exists():
            continue
        samples, rate = k.create(shot["line"], voice="bf_emma", speed=1.0, lang="en-gb")
        temp = dest.with_suffix(".tmp.wav")
        sf.write(temp, samples, rate)
        temp.replace(dest)
        print("Saved:", dest)

def score(seconds=10):
    """Original procedural score: soft harmonic pads and bell motif, not neural music."""
    dest = OUT / "score.wav"
    if dest.exists():
        return
    rate = 24000
    frames = array("h")
    chords = [(48,55,60,64), (45,52,57,60), (41,48,53,57), (43,50,55,62)]
    notes = [72,76,79,81,79,76,74,72]
    def hz(n):
        return 440 * 2**((n-69)/12)
    for i in range(int(seconds*rate)):
        t = i/rate
        seg = min(3,int(t/(seconds/4)))
        u = t-seg*(seconds/4)
        env = min(1,u/.35,max(0,(seconds/4-u)/.35))
        pad = sum(math.sin(2*math.pi*hz(n)*t)+.13*math.sin(4*math.pi*hz(n)*t) for n in chords[seg])*.035*env
        beat = int(t/.75)
        age = t-beat*.75
        f = hz(notes[beat%len(notes)])
        bell = .09*min(1,age/.025)*math.exp(-5*age)*(math.sin(2*math.pi*f*age)+.25*math.sin(4*math.pi*f*age))
        fade = min(1,t/.35,max(0,(seconds-t)/.7))
        v = int(32767*fade*(pad+bell))
        frames.append(max(-32767,min(32767,v)))
    temp = dest.with_suffix(".tmp.wav")
    with wave.open(str(temp),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(frames.tobytes())
    temp.replace(dest)
    print("Saved original procedural score:", dest)

def director(topic):
    guard(5)
    if not shutil.which("ollama"):
        raise SystemExit("Install Ollama and pull qwen3:4b first.")
    # Local server only, no cloud fallback. Model unloads after response.
    data = json.dumps({"model":MODEL_TAG,"prompt":"Write a short child-friendly cinematic English story with two visual shots, consistent animal description, narration and instrumental score direction. Topic: "+topic,"stream":False,"keep_alive":0,"options":{"num_ctx":2048,"num_predict":700},"think":False}).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate",data=data,headers={"Content-Type":"application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=600) as r:
        result=json.load(r)
    (OUT/"director_draft.txt").write_text(result["response"],encoding="utf-8")
    print("Draft saved; pilot screenplay unchanged.")

def preview():
    guard(2,2)
    for i in (1,2):
        if not (OUT/f"shot_{i:03}.png").is_file() or not (OUT/f"voice_{i:03}.wav").is_file():
            raise SystemExit("Generate and review both stills and voices first.")
    if not (OUT/"score.wav").exists():
        raise SystemExit("Generate and review music first.")
    # Never truncate voice: reject narration longer than shot.
    for i in (1,2):
        with wave.open(str(OUT/f"voice_{i:03}.wav"),"rb") as w:
            if w.getnframes()/w.getframerate()>5:
                raise SystemExit("Narration exceeds five seconds; revise the line before composing.")
    for i in (1,2):
        run("ffmpeg","-v","error","-y","-loop","1","-i",OUT/f"shot_{i:03}.png","-i",OUT/f"voice_{i:03}.wav","-vf","scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1","-af","apad","-t","5","-r","24","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","2",OUT/f"part{i}.mp4")
    listing=OUT/"concat.txt"
    listing.write_text("file 'part1.mp4'\nfile 'part2.mp4'\n",encoding="utf-8")
    run("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",listing,"-i",OUT/"score.wav","-filter_complex","[1:a]volume=0.18[m];[0:a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9[a]","-map","0:v","-map","[a]","-c:v","copy","-c:a","aac",OUT/"illustrated_preview.mp4")
    print("Saved illustrated preview (still images, NOT generated motion):",OUT/"illustrated_preview.mp4")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["check","voice","score","images","director","preview"])
    p.add_argument("--exe",type=Path,default=ROOT/"tools"/"sd-cli.exe")
    p.add_argument("--shot",type=int,choices=[1,2],default=1)
    p.add_argument("--topic",default="A little fox helps a lost firefly")
    a=p.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if a.action=="check":
        guard(2,2)
        print("Audio preflight passed. Image test separately requires 8 GiB.")
    elif a.action=="voice": voice()
    elif a.action=="score": score()
    elif a.action=="images": images(a.exe,a.shot)
    elif a.action=="director": director(a.topic)
    elif a.action=="preview": preview()

if __name__=="__main__":
    main()
