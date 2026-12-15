"""CPU client for public GPU demos. One generation per invocation; no paid fallback."""
import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path
from ai_story_studio import studio as S
from scripts.run_studio import data_root, existing

SPACES = {
    "reference": ("black-forest-labs/FLUX.1-schnell", "/infer"),
    "still": ("multimodalart/Qwen-Image-Edit-Fast", "/infer"),
    "clip": ("zerogpu-aoti/wan2-2-fp8da-aoti-faster", "/generate_video"),
    "music": ("timefractal/ACE-Step-Turbo-Music-Gen", "/generate_music"),
}

def connect(stage, free_account=False):
    # No implicit Hugging Face credentials or metered Inference Providers.
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    from gradio_client import Client
    token = os.environ.get("STUDIO_HF_TOKEN") if free_account else None
    if free_account and not token:
        raise RuntimeError("Set STUDIO_HF_TOKEN from a free account with no payment method or credits.")
    space, _ = SPACES[stage]
    return Client(space, token=token, verbose=False)

def output_path(result):
    # Gradio returns a filepath, tuple of outputs, or a VideoData mapping.
    if isinstance(result, (list, tuple)):
        if not result:
            raise RuntimeError("Empty demo result")
        return output_path(result[0])
    if isinstance(result, dict):
        for key in ("video", "path", "audio"):
            if result.get(key):
                return output_path(result[key])
        raise RuntimeError("Unknown file response")
    if isinstance(result, (str, Path)):
        f = Path(result)
        if f.is_file():
            return f
    raise RuntimeError("Demo did not return a downloaded local file")

def save_image(src, dest):
    from PIL import Image, ImageOps
    tmp = dest.with_suffix(".tmp.png")
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        if min(im.size) < 512:
            raise RuntimeError("Image too small; not accepted")
        im.save(tmp)
    tmp.replace(dest)

def save_clip(src, dest):
    v = next((x for x in S.probe(src)["streams"] if x["codec_type"] == "video"), None)
    if not v or S.duration(src) < 4.95:
        raise RuntimeError("Returned clip is missing video or shorter than five seconds; rejected")
    if min(v["width"], v["height"]) < 480:
        raise RuntimeError("Returned clip below demo resolution floor")
    tmp = dest.with_suffix(".tmp.mp4")
    # Preserve source frame rate and resolution. No false 4K or artificial motion.
    S.run("ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-an", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", tmp)
    tmp.replace(dest)
    return {"width": v["width"], "height": v["height"], "source_fps": v.get("avg_frame_rate")}

def save_music(src, dest, seconds):
    if S.duration(src) < seconds:
        raise RuntimeError("Music shorter than story; rejected")
    tmp = dest.with_suffix(".tmp.wav")
    S.run("ffmpeg", "-v", "error", "-y", "-i", src, "-ar", "48000", "-ac", "2", tmp)
    tmp.replace(dest)

def generate(p, stage, shot_id, free_account=False):
    from gradio_client import handle_file
    s = S.plan(p)
    n = len(s["shots"])
    shot = None
    if stage in ("still", "clip"):
        if not 1 <= shot_id <= n:
            raise ValueError("Invalid shot number")
        shot = s["shots"][shot_id-1]
    if stage == "reference":
        dest = p / "reference/hero.png"
        args = [S.STYLE + ", full body single animal reference, " + s["hero_description"], 177, False, 1344, 768, 4]
    elif stage == "still":
        S.require_approval(p, "reference")
        dest = S.file(p, "stills", shot_id, "png")
        args = [handle_file(str(p/"reference/hero.png")), "Preserve the exact fox identity, coat and anatomy. Create a widescreen film shot: "+ S.STYLE + ", " + shot["image_prompt"], 1000+shot_id, False, 1.0, 8, False]
    elif stage == "clip":
        S.require_approval(p, "stills")
        dest = S.file(p, "clips", shot_id, "mp4")
        args = [handle_file(str(S.file(p, "stills", shot_id, "png"))), shot["motion_prompt"] + ", " + S.STYLE + ", " + s["hero_description"], 8, S.NEG, 5.0, 1.0, 1.0, 4000+shot_id, False]
    elif stage == "music":
        dest = p / "music/score.wav"
        seconds = n * 5
        requested = ((seconds + 4) // 5) * 5
        if requested > 60:
            raise RuntimeError("This demo supports at most 60 seconds; no automatic score substitution")
        args = [s["music_prompt"], "", requested, 85, 8]
    else:
        raise ValueError("Unknown generation stage")
    if dest.exists():
        print("Already present; no API call:", dest)
        return
    # No retries, no automatic provider switch, one explicit request only.
    client = connect(stage, free_account)
    from gradio_client.exceptions import AppError
    print("Requesting", stage, "from", SPACES[stage][0], flush=True)
    try:
        result = client.predict(*args, api_name=SPACES[stage][1])
    except AppError as exc:
        raise SystemExit(f"Remote service stopped: {exc}\nExisting files retained. No retry or paid fallback.") from None
    src = output_path(result)
    meta = {"space": SPACES[stage][0], "stage": stage, "shot": shot_id, "preview_only": stage == "clip"}
    if stage in ("reference", "still"):
        save_image(src, dest)
    elif stage == "clip":
        meta.update(save_clip(src, dest))
    else:
        save_music(src, dest, n*5)
    S.atomic_json(dest.with_suffix(".source.json"), meta)
    print("Saved for human review:", dest)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["inspect", *SPACES, "preview"])
    parser.add_argument("--root", type=Path, default=data_root())
    parser.add_argument("--project", default="fox_remote_v1")
    parser.add_argument("--shot", type=int, default=1)
    parser.add_argument("--inspect-stage", choices=SPACES, default="clip")
    parser.add_argument("--allow-public-demo", action="store_true", help="Permit sending original fictional prompts/images to a public third-party demo")
    parser.add_argument("--free-account", action="store_true", help="Use STUDIO_HF_TOKEN only from a verified no-billing free account")
    a = parser.parse_args(argv)
    if a.action == "inspect":
        client = connect(a.inspect_stage, a.free_account)
        client.view_api()
        return
    p = existing(a.root.expanduser().resolve(), a.project)
    if a.action == "preview":
        # Deliberately never call 4K compose for demo-quality source clips.
        S.require_approval(p, "clips")
        S.require_approval(p, "audio")
        out = S.compose(p, stage="clips", size=(1280,720))
        target = out.with_name("remote_demo_preview.mp4")
        out.replace(target)
        report = p/"output/render_report.json"
        data = json.loads(report.read_text())
        data.update(file=target.name, preview_only=True, source="public demo; scaled output, not native HD or neural UHD")
        S.atomic_json(report, data)
        print("PREVIEW ONLY:", target)
        return
    if not a.allow_public_demo:
        parser.error("Confirm non-private fictional assets and public demo use with --allow-public-demo")
    generate(p, a.action, a.shot, a.free_account)

if __name__ == "__main__":
    main()
