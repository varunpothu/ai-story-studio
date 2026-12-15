"""Local or dedicated-instance production runner; no notebook service."""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from ai_story_studio import studio as S

REPO = Path(__file__).resolve().parents[1]
APPROVALS = ("reference", "stills", "clips", "audio", "upscaled")
ACTIONS = ("doctor", "prepare", "run", "approve", "voices", "preview", "final", "status")

def data_root():
    return Path(os.environ.get("STUDIO_DATA_DIR", str(REPO / "projects"))).expanduser().resolve()

def doctor(root, require_gpu=False):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    print("Python:", sys.version.split()[0])
    print("Data directory:", root)
    print("Free data disk GiB:", round(shutil.disk_usage(root).free / 2**30, 1))
    print("FFmpeg:", shutil.which("ffmpeg") or "missing")
    print("FFprobe:", shutil.which("ffprobe") or "missing")
    try:
        import psutil
        ram = psutil.virtual_memory().total / 2**30
        print("System RAM GiB:", round(ram, 1))
    except ImportError:
        ram = None
        print("Install psutil to check system RAM.")
    try:
        import torch
        available = torch.cuda.is_available()
        print("PyTorch:", torch.__version__)
        if available:
            props = torch.cuda.get_device_properties(0)
            vram = props.total_memory / 2**30
            bf16 = torch.cuda.is_bf16_supported(including_emulation=False)
            print("GPU:", props.name, "| VRAM GiB:", round(vram, 1), "| native BF16:", bf16)
        else:
            vram, bf16 = 0, False
            print("No CUDA GPU available to PyTorch.")
    except (ImportError, RuntimeError, TypeError) as exc:
        vram, bf16 = 0, False
        print("CUDA diagnostic:", type(exc).__name__, str(exc))
    if not vram and shutil.which("nvidia-smi"):
        subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv"], check=False)
    ready = (vram >= 23 and bf16 and ram is not None and ram >= 30
             and shutil.which("ffmpeg") and shutil.which("ffprobe")
             and shutil.disk_usage(root).free >= 20 * 2**30)
    print("Premium Wan hardware preflight:", "PASS (not an inference benchmark)" if ready else "BLOCKED")
    if require_gpu and not ready:
        raise SystemExit("Stopped before model loading. Need compatible CUDA PyTorch, >=23 GiB VRAM, native BF16, about 32 GB RAM, FFmpeg and free disk. Do not bypass the guard.")
    return bool(ready)

def existing(root, slug):
    if not slug or not __import__("re").fullmatch(r"[A-Za-z0-9_-]+", slug):
        raise SystemExit("Provide a simple project ID.")
    p = root / slug
    if not (p / "config.json").is_file() or not (p / "screenplay.json").is_file():
        raise SystemExit("Prepare the project first.")
    S.validate(S.plan(p), S.config(p))
    return p

def prepare(a, root):
    if a.pilot:
        a.topic, a.seconds = "A young red fox helps a lost firefly return home", 10
    p = S.project(root, a.project, a.topic, a.seconds, "wan")
    if a.pilot or a.screenplay:
        path = REPO / "pilots/fox_and_firefly.json" if a.pilot else Path(a.screenplay)
        s = json.loads(path.read_text(encoding="utf-8"))
        S.validate(s, S.config(p))
        dest = p / "screenplay.json"
        if dest.exists() and S.plan(p) != s:
            raise SystemExit("Screenplay differs; choose a new project ID.")
        S.atomic_json(dest, s)
        S.atomic_json(p / "director_model.json", {"model": "embedded-pilot" if a.pilot else "imported-screenplay", "api_calls": 0})
    else:
        S.director(p, os.environ.get("OPENROUTER_API_KEY", ""), a.model)
    print("Review screenplay:", p / "screenplay.json")
    return p

def reviewed(p, stage):
    try:
        S.require_approval(p, stage)
        return True
    except RuntimeError:
        print("REVIEW REQUIRED:", stage, "| directory:", p)
        print("After reviewing real media, run: python -m scripts.run_studio approve --project", p.name, "--asset", stage, "--reviewed")
        return False

def run_pipeline(p):
    # One heavy stage at a time; never silently use CPU or paid GPU.
    doctor(p.parent, require_gpu=True)
    if not (p / "reference/hero.png").exists():
        S.references(p)
    if not reviewed(p, "reference"): return
    S.stills(p)
    if not reviewed(p, "stills"): return
    S.voices(p)
    S.animate(p)
    S.check_clips(p)
    if not reviewed(p, "clips"): return
    S.music(p)
    if not reviewed(p, "audio"): return
    print("Preview:", S.compose(p, stage="clips", size=(1280, 720)))
    S.upscale(p)
    S.check_clips(p, "upscaled")
    if not reviewed(p, "upscaled"): return
    print("FINAL VIDEO:", S.compose(p))

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("--root", type=Path, default=data_root())
    parser.add_argument("--project", default="fox_firefly_v1")
    parser.add_argument("--topic", default="A young red fox helps a lost firefly return home")
    parser.add_argument("--seconds", type=int, default=10)
    parser.add_argument("--model", default="")
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--screenplay")
    parser.add_argument("--asset", choices=APPROVALS)
    parser.add_argument("--reviewed", action="store_true")
    parser.add_argument("--require-gpu", action="store_true")
    a = parser.parse_args(argv)
    root = a.root.expanduser().resolve()
    if a.action == "doctor":
        doctor(root, a.require_gpu)
        return
    if a.action == "prepare":
        prepare(a, root)
        return
    p = existing(root, a.project)
    if a.action == "run":
        run_pipeline(p)
    elif a.action == "approve":
        if not a.asset or not a.reviewed:
            raise SystemExit("Specify --asset and --reviewed only after actually reviewing the assets.")
        if a.asset in ("clips", "upscaled"):
            S.check_clips(p, a.asset)
        S.approve(p, a.asset)
        print("Approved:", a.asset)
    elif a.action == "voices":
        S.voices(p)
        print("Voice tracks:", p / "voices")
    elif a.action == "preview":
        print(S.compose(p, stage="clips", size=(1280, 720)))
    elif a.action == "final":
        print(S.compose(p))
    else:
        print("Project:", p)
        for stage in APPROVALS:
            print(stage, "approved" if (p / ("approved_" + stage + ".json")).exists() else "not approved")
        print("Final:", (p / "output/story_4k.mp4").exists())

if __name__ == "__main__":
    main()
